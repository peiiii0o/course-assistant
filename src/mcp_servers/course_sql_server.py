"""
course-sql：System 2 的第一個 MCP Server（唯讀、只查 courses.db）

為什麼要這個 Server？System 1 的向量檢索不懂「學分 ≥ 3」「星期五晚上」「沒有期末考」這種
結構化條件，會找不全或編造。這些問題交給 SQL 精準回答，並回報「總共幾門」，讓 Verifier
agent 可以核對清單有沒有漏。

規則：沒有符合的資料就回傳 {"count": 0, "note": "查無資料"}，不猜測、不推薦替代課程。

工具
    filter_courses     依學分、必選修、系所、老師、星期、晚上、語言、分類等條件篩選
    list_sections      列出同名課的所有班級（解決同名課學分不同的問題）
    get_course         用課號取得完整資訊（時間、評量項目、分類）
    check_assessment   依官方「學習評量」清單，找出有／沒有某項評量（例如期末考）的課
    match_terms        從一句話裡找出資料庫中真實存在的課名、老師、系所（給 Router 照抄參數用）

啟動（stdio）：
    pip install fastmcp
    python src/mcp_servers/course_sql_server.py
通常不需要手動啟動，由 Client（src/mcp_hub.py）自動啟動。

Resource
    courses://catalog  所有課名與教師名單（Verifier 用來偵測回答中「不在工具結果裡」的課名）
    courses://stats    資料庫筆數與學年期
資料庫路徑預設為專案根目錄的 courses.db，可用環境變數 COURSES_DB 覆蓋。
"""

import os
import re
import sqlite3
from pathlib import Path
from typing import Literal, Optional

from fastmcp import FastMCP

DB_PATH = Path(os.environ.get("COURSES_DB", Path(__file__).resolve().parents[2] / "courses.db"))
NO_DATA = "查無資料"
MAX_LIMIT = 100

mcp = FastMCP("course-sql")


def _conn():
    """唯讀連線：就算被要求，也無法修改資料庫。"""
    conn = sqlite3.connect(f"{DB_PATH.resolve().as_uri()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


_SUMMARY_SQL = """
SELECT c.jonCouSn AS id, TRIM(c.couCNa) AS name, c.tchCNa AS teacher, c.credit,
       c.reqSelCNa AS type, f.dept_class AS dept, f.tea_lang AS language, f.day_type AS division,
       (SELECT group_concat(TRIM(s.couWek) || ':' || s.section, ' ')
          FROM schedules s WHERE s.jonCouSn = c.jonCouSn) AS schedule
FROM courses c
LEFT JOIN outline_fields f ON f.jonCouSn = c.jonCouSn
"""


def _rows(conn, where, params, limit):
    sql = _SUMMARY_SQL + (f" WHERE {where}" if where else "") + " ORDER BY name, c.jonCouSn LIMIT ?"
    return [dict(r) for r in conn.execute(sql, [*params, limit])]


def _count(conn, where, params):
    sql = ("SELECT COUNT(*) FROM courses c LEFT JOIN outline_fields f ON f.jonCouSn = c.jonCouSn"
           + (f" WHERE {where}" if where else ""))
    return conn.execute(sql, params).fetchone()[0]


def _result(conn, where, params, limit):
    limit = max(1, min(int(limit), MAX_LIMIT))
    total = _count(conn, where, params)
    courses = _rows(conn, where, params, limit)
    out = {"count": total, "returned": len(courses), "truncated": total > len(courses), "courses": courses}
    if total == 0:
        out["note"] = NO_DATA
    return out


PERIOD_SECTIONS = {"早上": ["D1", "D2", "D3", "D4"], "下午": ["D5", "D6", "D7", "D8"], "晚上": ["E"]}


def _slot_cond(alias, days, period):
    """某個上課時段的條件：星期在 days 之中（有給的話）且節次落在 period（有給的話）。"""
    parts, params = [], []
    if days:
        parts.append(f"TRIM({alias}.couWek) IN ({','.join('?' * len(days))})")
        params += [str(d) for d in days]
    if period:
        secs = PERIOD_SECTIONS[period]
        parts.append("(" + " OR ".join(f"{alias}.section LIKE ?" for _ in secs) + ")")
        params += [f"%{x}%" for x in secs]
    return " AND ".join(parts), params


@mcp.tool()
def filter_courses(
    name_contains: Optional[str] = None,
    teacher: Optional[str] = None,
    dept: Optional[str] = None,
    credit_min: Optional[float] = None,
    credit_max: Optional[float] = None,
    req_type: Optional[Literal["必修", "選修", "通識", "輔系"]] = None,
    weekday: Optional[int] = None,
    evening: Optional[bool] = None,
    weekdays: Optional[list[int]] = None,
    period: Optional[Literal["早上", "下午", "晚上"]] = None,
    exclude_weekdays: Optional[list[int]] = None,
    exclude_period: Optional[Literal["早上", "下午", "晚上"]] = None,
    language: Optional[str] = None,
    classify: Optional[str] = None,
    programming: Optional[bool] = None,
    lacks_assessment: Optional[list[str]] = None,
    limit: int = 30,
) -> dict:
    """依結構化條件篩選課程。所有條件都是選填，會以 AND 組合。

    回傳 count＝符合條件的「總門數」（不受 limit 影響），可用來核對清單是否完整；
    沒有符合時 count=0 且 note="查無資料"。

    Args:
        name_contains: 課名包含的字，例如「程式設計概論」。
        teacher: 老師姓名（包含比對）。
        dept: 開課班級／系所（包含比對），例如「資工」「企管二」。
        credit_min: 最低學分（含）。
        credit_max: 最高學分（含）。「1 學分的課」＝ credit_min=1, credit_max=1。
        req_type: 必修／選修／通識／輔系。
        weekday: 星期，1=週一 … 6=週六。
        evening: True 表示有晚間節次（節次含 E）；False 表示沒有。
        weekdays: 在「其中任一天」有課，例如「星期一或星期二」＝[1, 2]。
        period: 有「早上（D1–D4）／下午（D5–D8）／晚上（E 節）」的課；和 weekday(s) 一起用時是同一個時段，
            例如「星期五晚上」＝ weekday=5, period=晚上。
        exclude_weekdays: 排除「這些天有課」的課，例如「不要星期三的課」＝[3]。
        exclude_period: 排除「這個時段有課」的課；和 exclude_weekdays 一起用時只排除那幾天的那個時段，
            例如「不想星期五晚上上課」＝ exclude_weekdays=[5], exclude_period=晚上（星期五白天的課仍可）。
        language: 授課語言，例如「全英文」「中英文」「中文」。
        classify: 官方分類，例如「程式設計類」「遠距教學類」「全英-專業學科類」。
        programming: 是否為官方「程式設計類」課程；False＝非程式課。
        lacks_assessment: 官方「學習評量」清單裡「都沒有」這些項目的課，例如「通識、沒有期中考也沒有期末考」
            ＝ req_type=通識, lacks_assessment=["期中考", "期末考"]。只比較有評量清單的課；沒列出不代表一定不考。
        limit: 最多回傳幾門（1–100），預設 30。
    """
    where, params = [], []
    if name_contains:
        where.append("c.couCNa LIKE ?"); params.append(f"%{name_contains}%")
    if teacher:
        where.append("c.tchCNa LIKE ?"); params.append(f"%{teacher}%")
    if dept:
        where.append("f.dept_class LIKE ?"); params.append(f"%{dept}%")
    if credit_min is not None:
        where.append("c.credit >= ?"); params.append(credit_min)
    if credit_max is not None:
        where.append("c.credit <= ?"); params.append(credit_max)
    if req_type:
        where.append("c.reqSelCNa = ?"); params.append(req_type)
    if language:
        where.append("f.tea_lang = ?"); params.append(language)
    if classify:
        where.append("c.jonCouSn IN (SELECT jonCouSn FROM classifies WHERE couClassifyCna = ?)")
        params.append(classify)
    if programming is not None:
        where.append("c.is_programming = ?"); params.append(1 if programming else 0)
    days = sorted({int(d) for d in (weekdays or [])} | ({int(weekday)} if weekday is not None else set()))
    if evening is True and not period:
        period = "晚上"
    if evening is False and not exclude_period and not exclude_weekdays:
        exclude_period = "晚上"
    # 要「有」的時段：同一個時段同時滿足星期與早上／下午／晚上，所以放在同一個 EXISTS 裡
    cond, cparams = _slot_cond("s", days, period)
    if cond:
        where.append(f"EXISTS (SELECT 1 FROM schedules s WHERE s.jonCouSn = c.jonCouSn AND {cond})")
        params.extend(cparams)
    # 要「排除」的時段：沒有任何一個時段落在那幾天／那個時段
    xdays = sorted({int(d) for d in (exclude_weekdays or [])})
    cond, cparams = _slot_cond("s2", xdays, exclude_period)
    if cond:
        where.append(f"NOT EXISTS (SELECT 1 FROM schedules s2 WHERE s2.jonCouSn = c.jonCouSn AND {cond})")
        params.extend(cparams)
    basis = None
    if lacks_assessment:
        with _conn() as conn:
            for kw in lacks_assessment:
                if not conn.execute("SELECT 1 FROM methods WHERE mName = '學習評量' AND method_name LIKE ? LIMIT 1",
                                    [f"%{kw}%"]).fetchone():
                    # 清單裡根本沒有這個項目名稱（例如「期末報告」）：「沒有」會變成全部的課，不能這樣判斷
                    return {"count": 0, "returned": 0, "truncated": False, "courses": [], "note": NO_DATA,
                            "basis": f"官方『學習評量』清單沒有「{kw}」這個項目，無法判斷哪些課沒有"}
        where.append("c.jonCouSn IN (SELECT jonCouSn FROM methods WHERE mName = '學習評量')")
        for kw in lacks_assessment:
            where.append("c.jonCouSn NOT IN (SELECT jonCouSn FROM methods WHERE mName = '學習評量' "
                         "AND method_name LIKE ?)")
            params.append(f"%{kw}%")
        basis = "官方『學習評量』清單；清單沒列出不代表一定沒有該項評量"
    with _conn() as conn:
        out = _result(conn, " AND ".join(where), params, limit)
    if basis:
        out["basis"] = basis
    return out


@mcp.tool()
def list_sections(name: str) -> dict:
    """列出同名課程的所有班級，並統計各種學分的班數。

    同名課常有多個班級、不同老師與學分（例如「程式設計概論」有 9 個班，2 學分與 3 學分並存），
    回答「這門課幾學分」之前應先呼叫這個工具。先精確比對課名，查不到再用包含比對。

    Args:
        name: 課名，例如「程式設計概論」。
    """
    with _conn() as conn:
        where, params = "TRIM(c.couCNa) = ?", [name.strip()]
        if _count(conn, where, params) == 0:
            where, params = "c.couCNa LIKE ?", [f"%{name.strip()}%"]
        out = _result(conn, where, params, MAX_LIMIT)
        credits = {}
        for c in out["courses"]:
            key = f"{c['credit']:g}"
            credits[key] = credits.get(key, 0) + 1
        out["credits"] = credits
        out["sections"] = out.pop("courses")
        return out


@mcp.tool()
def get_course(course_id: int) -> dict:
    """用課號取得單一課程的完整資訊：基本資料、上課時間與教室、評量項目與比例、分類。

    課號就是其他工具回傳的 id。追問（例如「那它星期幾上課？」）時，請用上一輪的課號呼叫，
    不要重新用文字搜尋。

    Args:
        course_id: 課號（jonCouSn）。
    """
    with _conn() as conn:
        rows = _rows(conn, "c.jonCouSn = ?", [course_id], 1)
        if not rows:
            return {"found": False, "note": NO_DATA}
        course = rows[0]
        course["schedules"] = [
            {"weekday": r["couWek"].strip(), "section": r["section"], "room": r["romNO"]}
            for r in conn.execute("SELECT couWek, section, romNO FROM schedules WHERE jonCouSn = ?", [course_id])
        ]
        course["assessment"] = [
            {"item": r["method_name"], "percent": r["percent"]}
            for r in conn.execute(
                "SELECT method_name, percent FROM methods WHERE jonCouSn = ? AND mName = '學習評量'", [course_id])
        ]
        course["teaching_methods"] = [
            r["method_name"] for r in conn.execute(
                "SELECT method_name FROM methods WHERE jonCouSn = ? AND mName = '教學方法'", [course_id])
        ]
        course["classifications"] = [
            r["couClassifyCna"] for r in conn.execute(
                "SELECT couClassifyCna FROM classifies WHERE jonCouSn = ?", [course_id])
        ]
        obj = conn.execute("SELECT objective FROM outline_fields WHERE jonCouSn = ?", [course_id]).fetchone()
        course["objective"] = (obj["objective"] or "")[:300] if obj else ""
        course["found"] = True
        return course


def _slots(course):
    """把上課時間拆成 {(星期, 節次)}，用來判斷衝堂。"""
    out = set()
    for sch in course.get("schedules") or []:
        day = str(sch.get("weekday") or "").strip()
        for sec in (sch.get("section") or "").split(","):
            if day and sec.strip():
                out.add((day, sec.strip()))
    return out


@mcp.tool()
def compare_courses(items: list[dict]) -> dict:
    """比較兩門以上的課，並檢查上課時間有沒有衝堂。

    每個 item 可以給 id（課號），或 name（課名）加上可選的 teacher（老師）、dept（開課班級）。
    課名對到好幾個班、又沒有指定老師或班級時，不猜：放進 ambiguous，列出可選的班級，請學生指定。

    Args:
        items: 例如 [{"id": 749446}, {"name": "Python程式設計實務"}, {"name": "程式設計概論", "teacher": "許經典"}]
    """
    resolved, ambiguous, not_found = [], [], []
    with _conn() as conn:
        for it in items[:5]:
            if it.get("id"):
                where, params = "c.jonCouSn = ?", [int(it["id"])]
                label = str(it["id"])
            else:
                where, params, label = [], [], []
                if it.get("name"):
                    where.append("TRIM(c.couCNa) LIKE ?"); params.append(f"%{it['name'].strip()}%"); label.append(it["name"])
                if it.get("teacher"):
                    where.append("c.tchCNa = ?"); params.append(it["teacher"].strip()); label.append(it["teacher"])
                if it.get("dept"):
                    where.append("f.dept_class LIKE ?"); params.append(f"%{it['dept'].strip()}%"); label.append(it["dept"])
                if not where:
                    continue
                where, label = " AND ".join(where), " ".join(label)
            total = _count(conn, where, params)
            if total == 0:
                not_found.append(label)
            elif total > 1:
                ambiguous.append({"ref": label, "count": total, "options": _rows(conn, where, params, 10)})
            else:
                cid = _rows(conn, where, params, 1)[0]["id"]
                if all(c["id"] != cid for c in resolved):
                    resolved.append(get_course(cid))
    conflicts = []
    for i in range(len(resolved)):
        for j in range(i + 1, len(resolved)):
            both = _slots(resolved[i]) & _slots(resolved[j])
            if both:
                days = {}
                for d, sec in sorted(both):
                    days.setdefault(d, []).append(sec)
                conflicts.append({"a": resolved[i]["id"], "b": resolved[j]["id"],
                                  "slots": [{"weekday": d, "sections": secs} for d, secs in days.items()]})
    out = {"count": len(resolved), "courses": resolved, "conflicts": conflicts,
           "has_conflict": bool(conflicts), "ambiguous": ambiguous, "not_found": not_found}
    if not resolved and not ambiguous:
        out["note"] = NO_DATA
    out["basis"] = "依資料庫中的上課星期與節次比對；同一星期有相同節次就算衝堂（不考慮單雙週）"
    return out


@mcp.tool()
def check_assessment(
    keyword: str = "期末考",
    mode: Literal["lacks", "has"] = "lacks",
    limit: int = 30,
) -> dict:
    """依官方結構化的「學習評量」清單，找出「有」或「沒有」某項評量的課程。

    例如 keyword="期末考", mode="lacks"：評量清單裡沒有列出期末考的課。
    注意：這是依評量清單判斷，「沒列出」不代表老師一定不會考，回答時請照實說明依據。

    Args:
        keyword: 評量項目關鍵字，例如「期末考」「期中考」「期末報告」「口頭報告」。
        mode: "lacks"＝清單裡沒有；"has"＝清單裡有。
        limit: 最多回傳幾門（1–100）。
    """
    has_sql = ("c.jonCouSn IN (SELECT jonCouSn FROM methods WHERE mName = '學習評量' AND method_name LIKE ?)")
    # 只比較「有評量清單」的課，避免把沒資料的課誤判成沒有期末考
    listed = "c.jonCouSn IN (SELECT jonCouSn FROM methods WHERE mName = '學習評量')"
    with _conn() as conn:
        items = [r[0] for r in conn.execute(
            "SELECT DISTINCT method_name FROM methods WHERE mName = '學習評量' AND method_name LIKE ?",
            [f"%{keyword}%"])]
        if not items:
            # 官方清單沒有這個項目名稱（例如「期末報告」，清單用的是「書面報告」）：
            # 若照清單查，「有」會變成 0 門、「沒有」會變成全部的課，兩種都是錯的。
            if mode == "has":
                text_sql = "c.jonCouSn IN (SELECT jonCouSn FROM outlines WHERE text LIKE ?)"
                out = _result(conn, text_sql, [f"%{keyword}%"], limit)
                out["basis"] = (f"官方『學習評量』清單沒有「{keyword}」這個項目；"
                                f"以上是課程大綱內文有提到「{keyword}」的課")
                out["matched_in"] = "outline_text"
            else:
                out = {"count": 0, "returned": 0, "truncated": False, "courses": [], "note": NO_DATA,
                       "basis": f"官方『學習評量』清單沒有「{keyword}」這個項目，無法判斷哪些課沒有"}
            out["keyword"], out["mode"] = keyword, mode
            out["courses_with_assessment_list"] = _count(conn, listed, [])
            return out
        where = f"{listed} AND " + (has_sql if mode == "has" else "NOT " + has_sql)
        out = _result(conn, where, [f"%{keyword}%"], limit)
        out["keyword"], out["mode"] = keyword, mode
        out["courses_with_assessment_list"] = _count(conn, listed, [])
        out["basis"] = "官方『學習評量』清單；清單沒列出不代表一定沒有該項評量"
        return out


_LANG_PHRASE = re.compile(r"全英(?:文|語)?|(?:英文|英語)(?:授課|教學)")
@mcp.tool()
def outline_contains(course_ids: list[int], phrases: list[str]) -> dict:
    """檢查課程大綱全文（目標、內容、每週進度…）裡有沒有出現某些詞，給 Verifier 核對「這門課會教 X」這類說法。

    比對不分大小寫、忽略空白。回傳 found：{詞: [有出現的課號]}；沒出現的詞對應空陣列。

    Args:
        course_ids: 要檢查的課號（最多 30 個）。
        phrases: 要找的詞（最多 20 個）。
    """
    ids = [int(i) for i in course_ids][:30]
    words = [p for p in phrases if p and p.strip()][:20]
    if not ids or not words:
        return {"found": {w: [] for w in words}, "checked_ids": ids}
    with _conn() as conn:
        rows = conn.execute(f"SELECT c.jonCouSn, TRIM(c.couCNa), o.text FROM courses c "
                            f"LEFT JOIN outlines o ON o.jonCouSn = c.jonCouSn "
                            f"WHERE c.jonCouSn IN ({','.join('?' * len(ids))})", ids).fetchall()
    texts = {r[0]: re.sub(r"\s+", "", f"{r[1]} {r[2] or ''}").lower() for r in rows}
    found = {w: [i for i, t in texts.items() if re.sub(r"\s+", "", w).lower() in t] for w in words}
    return {"found": found, "checked_ids": sorted(texts),
            "no_outline": [r[0] for r in rows if not r[2]]}


_DEPT_SUFFIX = re.compile(r"(學士後系|學程系|學程|系)?[一二三四五六七八九甲乙丙丁戊A-Za-z0-9]*$")


def _longest_only(names):
    """只保留最長的比對結果：同時比對到「程式設計」和「程式設計概論」時只留後者。"""
    names = sorted(set(names), key=len, reverse=True)
    return [n for i, n in enumerate(names) if not any(n in m for m in names[:i])]


@mcp.tool()
def match_terms(text: str) -> dict:
    """從一句話中找出資料庫裡「真實存在」的課名、老師姓名與系所名稱。

    Router 填工具參數前先呼叫它，參數就能直接照抄正確名稱，避免模型把中文名稱寫錯或編造。

    Args:
        text: 使用者的問題原文。
    """
    ctext = _LANG_PHRASE.sub(" ", text)       # 「全英文授課」的「英文」是授課語言，不是「英文」這門課
    with _conn() as conn:
        courses = [r[0] for r in conn.execute(
            "SELECT DISTINCT TRIM(couCNa) FROM courses WHERE length(TRIM(couCNa)) >= 2 AND instr(?, TRIM(couCNa)) > 0",
            [ctext])]
        teachers = [r[0] for r in conn.execute(
            "SELECT DISTINCT tchCNa FROM courses WHERE length(tchCNa) >= 2 AND instr(?, tchCNa) > 0", [text])]
        depts = set()
        dtext = _LANG_PHRASE.sub("", text)    # 「全英文授課」的「英文」是授課語言，不是英文系
        for (d,) in conn.execute("SELECT DISTINCT dept_class FROM outline_fields WHERE dept_class IS NOT NULL"):
            full, stem = d.strip(), _DEPT_SUFFIX.sub("", d.strip())
            if len(full) >= 3 and full in dtext:
                depts.add(full)               # 完整班級，例如「資工一乙」
            elif len(stem) >= 2 and stem in dtext:
                depts.add(stem)               # 系所簡稱，例如「資工」
    return {"courses": _longest_only(courses), "teachers": _longest_only(teachers), "depts": _longest_only(depts)}


@mcp.resource("courses://catalog", mime_type="application/json")
def catalog() -> dict:
    """所有課名、教師與開課班級名單。Verifier 用它辨認回答中提到的課名／老師是否出現在工具結果裡。"""
    with _conn() as conn:
        names = sorted({r[0] for r in conn.execute("SELECT DISTINCT TRIM(couCNa) FROM courses") if r[0]})
        teachers = sorted({r[0] for r in conn.execute("SELECT DISTINCT TRIM(tchCNa) FROM courses") if r[0]})
        depts = sorted({r[0] for r in conn.execute("SELECT DISTINCT TRIM(dept_class) FROM outline_fields") if r[0]})
    return {"course_names": names, "teachers": teachers, "dept_classes": depts}


@mcp.resource("courses://stats", mime_type="application/json")
def stats() -> dict:
    """資料庫概況：課程數、有大綱的課程數、學年期。"""
    with _conn() as conn:
        n = conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0]
        outlines = conn.execute("SELECT COUNT(*) FROM outlines WHERE text IS NOT NULL AND text != ''").fetchone()[0]
        terms = [f"{r[0]}-{r[1]}" for r in conn.execute("SELECT DISTINCT hy, ht FROM courses")]
    return {"courses": n, "outlines": outlines, "terms": terms}


if __name__ == "__main__":
    mcp.run(transport="stdio", show_banner=False)

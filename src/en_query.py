"""
en_query.py：把英文問題轉成系統看得懂的中文條件（不用 LLM，離線也能用）。

系統的規則、資料庫和 Verifier 都是中文；英文問題先在這裡換成中文關鍵字，再走原本的流程：
    - 課名：資料庫裡官方的英文課名（courses.couENa）→ 中文課名
    - 系所：大綱原始資料裡的英文系名（dptGrdEng）→ 中文系所簡稱，另加常見縮寫（CSIE、MIS…）
    - 條件：學分、必選修、星期、晚上、全英文授課、期中／期末考、跟程式無關、衝堂…
沒有對應的英文字會保留原樣（搜尋時仍可比對大綱裡的英文內容）。
"""

import os
import json
import re
import sqlite3
from functools import lru_cache
from pathlib import Path

import terms

DB_PATH = Path(os.environ.get("COURSES_DB", Path(__file__).resolve().parents[1] / "courses.db"))
CJK = re.compile(r"[一-鿿]")
DEPT_SUFFIX = re.compile(r"(學士後系|學程系|學程|系)?[一二三四五六七八九甲乙丙丁戊A-Za-z0-9]*$")

ABBR = {"csie": "資工", "computer science": "資工", "cs department": "資工", "mis": "資管",
        "im department": "資管", "ee": "電機", "business administration": "企管", "ba department": "企管",
        "english department": "英文", "economics department": "經濟", "accounting department": "會計",
        "statistics department": "統資", "finance department": "金融", "psychology department": "心理"}

# (英文樣式, 中文)；依序套用，長的寫在前面
PHRASES = [
    (r"\bhow many credits?\b", "幾學分"),
    (r"\b(?:at least|minimum of|no less than)\s*(\d+)\s*credits?\b", r"\1 學分以上"),
    (r"\b(\d+)\s*(?:\+|or more|and above|or above|plus)\s*credits?\b", r"\1 學分以上"),
    (r"\b(\d+)\s*credits?\s*(?:or more|and above|or above|\+)", r"\1 學分以上"),
    (r"\b(?:at most|up to|no more than|maximum of)\s*(\d+)\s*credits?\b", r"\1 學分以下"),
    (r"\b(\d+)\s*credits?\s*(?:or less|or fewer|and below|or below)", r"\1 學分以下"),
    (r"\b(\d+)[- ]credits?\b", r"\1 學分"),
    (r"\bno (?:final exams?|finals?)\b|\bwithout (?:a )?final exams?\b", "沒有期末考"),
    (r"\bno midterms?(?: exams?)?\b|\bwithout (?:a )?midterms?\b", "沒有期中考"),
    (r"\bno exams?\b|\bwithout exams?\b|\bno tests?\b", "不用考試"),
    (r"\b(?:has|have|with|got) (?:a )?final exams?\b", "有期末考"),
    (r"\b(?:has|have|with|got) (?:a )?midterms?(?: exams?)?\b", "有期中考"),
    (r"\b(?:has|have|with) (?:a )?final (?:reports?|projects?|papers?)\b", "有期末報告"),
    (r"\bfinal (?:reports?|projects?|papers?)\b", "期末報告"),
    (r"\bfinal exams?\b|\bfinals?\b", "期末考"),
    (r"\bmidterms?(?: exams?)?\b", "期中考"),
    (r"\b(?:not related to|unrelated to|nothing to do with|without|no|non-?)\s*(?:coding|programming)\b",
     "跟程式無關"),
    (r"\b(?:english[- ]taught|taught in english|in english|emi|english[- ]medium)\b", "全英文授課"),
    (r"\b(?:online|distance|remote)(?: learning| courses?| classes?)?\b", "遠距教學"),
    (r"\bgeneral education\b|\bgen[- ]?eds?\b", "通識"),
    (r"\belectives?\b|\boptional\b", "選修"),
    (r"\b(?:required|compulsory|mandatory)\b", "必修"),
    (r"\b(?:clash(?:es)?|conflicts?|overlaps?)\b", "衝堂"),
    (r"\bcompare\b|\bcomparison\b|\bdifference between\b", "比較"),
    (r"\bwho teaches\b|\bwho is the (?:teacher|instructor|professor) (?:of|for)\b|\bteacher of\b", "是誰教的"),
    (r"\b(?:which|what) days?\b|\bwhen does\b|\bwhen is\b|\bwhat time\b", "星期幾上課"),
    (r"\b(?:which|what) (?:class)?room\b|\bwhere is\b|\bwhere does\b", "在哪間教室上課"),
    (r"\bhow is (?:it|this course) graded\b|\bgrading\b|\bassessment\b", "評分方式是什麼"),
    (r"\b(?:evenings?|nights?)\b", "晚上"),
    (r"\bmondays?\b|\bmon\b", "星期一"), (r"\btuesdays?\b|\btue\b", "星期二"),
    (r"\bwednesdays?\b|\bwed\b", "星期三"), (r"\bthursdays?\b|\bthu\b", "星期四"),
    (r"\bfridays?\b|\bfri\b", "星期五"), (r"\bsaturdays?\b|\bsat\b", "星期六"),
    (r"\bsundays?\b|\bsun\b", "星期日"),
    (r"\b(?:it|that course|this course|that one|this one)\b", "它"),
    (r"\bthese two\b|\bthe two courses\b|\bthem\b", "這兩門"),
]
TOPICS = {"data analysis": "資料分析", "data science": "資料科學", "artificial intelligence": "人工智慧",
          "machine learning": "機器學習", "blockchain": "區塊鏈", "programming": "程式設計",
          "marketing": "行銷", "accounting": "會計", "statistics": "統計", "web development": "網頁",
          "quantum computing": "量子計算", "korean": "韓文", "japanese": "日文", "art history": "藝術史",
          "astronomy": "天文", "cooking": "烹飪", "basketball": "籃球", "management": "管理",
          "psychology": "心理", "economics": "經濟", "finance": "金融", "algorithms?": "演算法",
          "c language": "C 語言"}


STOP = ["is", "are", "was", "there", "a", "an", "the", "any", "some", "which", "what", "do", "does", "did",
        "have", "has", "with", "on", "in", "at", "for", "of", "to", "i", "me", "my", "want", "would", "like",
        "learn", "show", "list", "give", "find", "tell", "please", "can", "you", "that", "this", "meet",
        "meets", "taught", "offered", "available", "about", "by", "from", "all", "s"]


def is_english(text):
    letters = re.findall(r"[A-Za-z]", text)
    return not CJK.search(text) and len(letters) >= 3


def _dept_rows(conn):
    """英文系名：優先讀 names_en（整理後的資料表），舊資料庫沒有時才讀原始 JSON。"""
    if conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'names_en'").fetchone():
        return conn.execute("SELECT n.dept_en, f.dept_class FROM names_en n "
                            "JOIN outline_fields f ON f.jonCouSn = n.jonCouSn").fetchall()
    rows = []
    if conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'outline_raw'").fetchone():
        for (js,) in conn.execute("SELECT json FROM outline_raw WHERE endpoint = 'CourseDetailsData'"):
            r = (json.loads(js) or {}).get("result") or {}
            rows.append((r.get("dptGrdEng"), r.get("dptGrdCN")))
    return rows


def _name_variants(en):
    """英文姓名的各種寫法：「SHEU, JING-TEAN」→ jing-tean sheu、jing tean sheu、jingtean sheu、sheu jing-tean…
    回傳 (所有全名寫法, 姓)。"""
    en = (en or "").strip()
    if not en or not re.search(r"[A-Za-z]", en):
        return [], None
    if "," in en:                                  # 「SHEU, JING-TEAN」：逗號前是姓
        surname, given = [x.strip() for x in en.split(",", 1)]
    else:
        parts = en.split()
        if len(parts) != 2:
            return [], None
        hy = [("-" in p) for p in parts]
        if hy == [True, False]:                    # 「Hsuan-Yu Tseng」：有連字號的是名
            given, surname = parts
        elif hy == [False, True]:                  # 「Kuo Ming-Yun」
            surname, given = parts
        else:                                      # 分不出姓名順序：兩種順序都收全名，不收單獨的姓
            a, b = parts[0].lower(), parts[1].lower()
            return sorted({f"{a} {b}", f"{b} {a}"}, key=len, reverse=True), None
    surname, given = surname.lower(), given.lower()
    forms = {given, given.replace("-", " "), given.replace("-", "").replace(" ", "")}
    out = set()
    for g in forms:
        if g:
            out |= {f"{g} {surname}", f"{surname} {g}", f"{surname}, {g}"}
    return sorted(out, key=len, reverse=True), surname


def _teachers():
    return _teachers_for(str(terms.db_path(DB_PATH)))


@lru_cache(maxsize=4)
def _teachers_for(db):
    """(英文姓名寫法 → 中文姓名) 與 (姓 → 中文姓名，只有姓唯一時才收)。每個學期的資料庫各快取一份。"""
    full, by_surname = {}, {}
    try:
        conn = sqlite3.connect(f"{Path(db).resolve().as_uri()}?mode=ro", uri=True)
        try:
            rows = []
            if conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'names_en'").fetchone():
                rows = conn.execute("SELECT DISTINCT c.tchCNa, n.teacher_en FROM names_en n "
                                    "JOIN courses c ON c.jonCouSn = n.jonCouSn").fetchall()
            elif conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'outline_raw'").fetchone():
                for (js,) in conn.execute("SELECT json FROM outline_raw WHERE endpoint = 'CourseDetailsData'"):
                    r = (json.loads(js) or {}).get("result") or {}
                    rows.append((r.get("tchCNa"), r.get("tchENa")))
        finally:
            conn.close()
    except sqlite3.Error:
        return {}, {}
    for zh, en in rows:
        if not zh:
            continue
        variants, surname = _name_variants(en)
        for v in variants:
            full.setdefault(v, zh)
        if surname:
            by_surname.setdefault(surname, set()).add(zh.strip())
    unique = {s: next(iter(z)) for s, z in by_surname.items() if len(z) == 1 and len(s) >= 2}
    return full, unique


TITLE = r"(?:professor|prof\.?|dr\.?|teacher|instructor|lecturer|mr\.?|ms\.?|mrs\.?)"


def sub_teachers(text):
    """把英文老師姓名換成中文：全名任何寫法都可以；只寫姓時要加稱謂（Professor Sheu），而且姓必須唯一。"""
    full, unique = _teachers()
    for en in sorted(full, key=len, reverse=True):
        pat = re.compile(r"(?<![A-Za-z])" + re.escape(en).replace(r"\ ", r"[\s-]+") + r"(?:['’]s)?(?![A-Za-z])", re.I)
        text = pat.sub(f" {full[en]} ", text)
    def by_title(m):
        zh = unique.get(m.group(2).lower())
        return f" {zh} " if zh else m.group(0)
    return re.sub(r"(?<![A-Za-z])(" + TITLE + r")\s+([A-Za-z][A-Za-z-]+)(?:'s)?(?![A-Za-z])", by_title, text, flags=re.I)


def _names():
    return _names_for(str(terms.db_path(DB_PATH)))


@lru_cache(maxsize=4)
def _names_for(db):
    """(英文名稱 → 中文) 對照：官方英文課名、英文系名。"""
    courses, depts = {}, {}
    try:
        conn = sqlite3.connect(f"{Path(db).resolve().as_uri()}?mode=ro", uri=True)
        try:
            for zh, en in conn.execute("SELECT TRIM(couCNa), TRIM(couENa) FROM courses"):
                if zh and en and len(en) >= 4:
                    courses.setdefault(en.lower(), zh)
            for dept_en, dept_cn in _dept_rows(conn):
                en = re.sub(r"\s*[\(\[].*$", "", dept_en or "")
                en = re.sub(r"\s+(Year|Grade|Class|Program|Master|PhD|Doctoral|Graduate|Section)\b.*$", "",
                            en, flags=re.I).strip()
                stem = DEPT_SUFFIX.sub("", (dept_cn or "").strip())
                if len(en) >= 6 and len(stem) >= 2 and "bachelor" not in en.lower():
                    depts.setdefault(en.lower(), stem)
        finally:
            conn.close()
    except sqlite3.Error:
        pass
    return courses, depts


def _sub_names(text, table):
    """長的名稱先換，避免「Programming」吃掉「Introduction to Programming」。"""
    for en in sorted(table, key=len, reverse=True):
        pat = re.compile(r"(?<![A-Za-z])" + re.escape(en) + r"(?![A-Za-z])", re.I)
        if pat.search(text):
            text = pat.sub(f" {table[en]} ", text)
    return text


def to_zh(question):
    """英文問題 → 含中文關鍵字的問題。回傳 (轉換後的問題, 是否有轉換)。"""
    courses, depts = _names()
    q = question.strip()
    q = sub_teachers(q)
    q = _sub_names(q, courses)
    if CJK.search(question):                 # 中英混合：只換課名
        return q, q != question.strip()
    q = re.sub(r"\b(?:the )?(" + "|".join(re.escape(d) for d in sorted(depts, key=len, reverse=True))
               + r")(?: department)?\b", lambda m: f" {depts[m.group(1).lower()]}系 ", q, flags=re.I) if depts else q
    for en in sorted(ABBR, key=len, reverse=True):
        q = re.sub(r"(?<![A-Za-z])" + re.escape(en) + r"(?![A-Za-z])", f" {ABBR[en]}系 ", q, flags=re.I)
    q = re.sub(r"(?<![A-Za-z])(?:computer )?programming\s*\(?(iii|ii|i)\)?(?![A-Za-z])",
               lambda m: " 程式設計(" + {'i': '一', 'ii': '二', 'iii': '三'}[m.group(1).lower()] + ") ", q, flags=re.I)
    for pat, zh in PHRASES:
        q = re.sub(pat, f" {zh} " if "\\1" not in zh else zh, q, flags=re.I)
    for en in sorted(TOPICS, key=len, reverse=True):
        q = re.sub(r"(?<![A-Za-z])" + en + r"(?![A-Za-z])", f" {TOPICS[en]} ", q, flags=re.I)
    q = re.sub(r"\b(?:courses?|classes?)\b", "課", q, flags=re.I)
    q = re.sub(r"\b(?:and|vs\.?|versus)\b", "和", q, flags=re.I)
    # 「資工系 1B」→「資工一乙」
    q = re.sub(r"([\u4e00-\u9fff]{2,4})系\s*([1-4])\s*([A-Da-d])(?![A-Za-z])",
               lambda m: m.group(1) + "一二三四"[int(m.group(2)) - 1] + "甲乙丙丁"["abcd".index(m.group(3).lower())], q)
    if CJK.search(q):                        # 已經換出中文條件：去掉剩下的英文虛字，避免干擾搜尋
        q = re.sub(r"(?<![A-Za-z])(?:" + "|".join(STOP) + r")(?![A-Za-z])", " ", q, flags=re.I)
        q = re.sub(r"\s*[?？]\s*$", "？", q)
    q = re.sub(r"\s+", " ", q).strip()
    return q, q != question.strip()

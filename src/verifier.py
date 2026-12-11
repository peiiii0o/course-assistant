"""
verifier.py：System 2 的 Verifier agent（規則式，不用 LLM，同樣的輸入永遠得到同樣的判斷）

Answer agent 寫出草稿後，Verifier 拿草稿逐句對照 MCP 工具「實際回傳的資料」（evidence）：

    1. 查無資料    工具沒有查到任何東西，回答卻列出內容
    2. 課號        回答裡的課號必須出現在工具結果中
    3. 課名／老師  回答提到的課名、老師（比對 courses://catalog）必須出現在工具結果中
    4. 學分／老師  同一行的課號、學分、老師必須一致
    5. 總數        「共 N 門」必須等於工具回傳的 count；搜尋結果不是完整清單，不能寫總數
    6. 評量        「沒有期末考」「有期中考」「期中考 30%」必須與官方評量清單一致
    7. 以偏概全    「所有課都不用考試」這類全稱說法必須有資料支持（常見的提示注入手法）
    8. 推測        「可能會有期中考」「根據課程設定」這類猜測一律不通過
    9. 資料其實有  說「資料沒提到評量」，但工具資料其實有評量清單

任何一條不符合就不通過，problems 會列出每一個問題，交給 Answer agent 修正或改用安全回答。
"""

import json
import re

NO_DATA = "查無資料"
ASSESS_ITEMS = ["期中考", "期末考", "期末報告", "期中報告", "隨堂考", "小考", "口頭報告", "書面報告", "專題發表"]
_NEG = r"(?:沒有|沒|無|不用|不需要|不必|免)"


# ---------- 整理 evidence ----------

def _empty(res):
    if not isinstance(res, dict) or res.get("error"):
        return True
    if res.get("found") is False:
        return True
    if res.get("count") == 0 or res.get("returned") == 0:
        return True
    return False


def index_evidence(evidence):
    """evidence = [{"tool": 名稱, "args": {...}, "result": {...}}, ...]"""
    courses, counts, exhaustive_counts = {}, set(), set()
    has_search_only = True
    assess_lists = []  # check_assessment 的結果
    compares = []
    for ev in evidence:
        res, tool = ev.get("result") or {}, ev.get("tool")
        if tool == "compare_courses" and not res.get("error"):
            compares.append(res)
            for c in res.get("courses") or []:
                courses[c["id"]] = {**courses.get(c["id"], {}), **c}
            for a in res.get("ambiguous") or []:          # 請學生指定班級時列出的選項
                for c in a.get("options") or []:
                    courses[c["id"]] = {**courses.get(c["id"], {}), **c}
            has_search_only = False
            continue
        if _empty(res):
            continue
        for c in (res.get("courses") or res.get("sections") or []):
            courses[c["id"]] = {**courses.get(c["id"], {}), **c}
        if tool == "get_course":
            courses[res["id"]] = {**courses.get(res["id"], {}), **res}
        if "count" in res:
            counts.add(res["count"])
            exhaustive_counts.add(res["count"])
        if tool != "search_courses":
            has_search_only = False
        if tool == "check_assessment":
            assess_lists.append(res)
    return {"courses": courses, "counts": counts, "search_only": has_search_only and bool(courses),
            "assess_lists": assess_lists, "compares": compares}


def _names_in(text, names):
    """找出文字中出現的課名／人名；長的優先，避免「程式設計」誤判在「程式設計概論」裡。"""
    found, taken = [], [False] * len(text)
    for n in sorted(names, key=len, reverse=True):
        start = 0
        while True:
            i = text.find(n, start)
            if i < 0:
                break
            if not any(taken[i:i + len(n)]):
                found.append(n)
                for j in range(i, i + len(n)):
                    taken[j] = True
            start = i + 1
    return set(found)


def _assessment_items(course):
    return [a["item"] for a in course.get("assessment", [])]


# ---------- 主程式 ----------

# ---------- 課程內容的說法（「這門課會教 Python」） ----------
# 只看「會教／學到／介紹／涵蓋／內容包括…」後面接的詞；這些詞必須出現在被提到的課的大綱裡。
CONTENT_VERB = re.compile(r"(?:會教|教授|教你|教導|講授|學到|學習(?!評量|單)|介紹|涵蓋|包含|包括|探討|著重|聚焦|使用(?!者)|用到)(?:到|了)?"
                          r"\s*[：:]?\s*([^，。；;！？!?\n（(]{2,40})")
GENERIC = {"基礎", "基本", "概念", "方法", "技巧", "知識", "能力", "應用", "相關", "內容", "課程", "主題", "觀念",
           "原理", "實務", "技術", "工具", "如何", "一些", "各種", "常見", "進階", "入門", "介紹", "學生", "同學",
           "課堂", "上課", "這門課", "本課程", "理論", "實作", "練習", "操作", "部分", "領域", "議題"}


def content_terms(text):
    """從回答裡找出「課程內容」說法中的關鍵詞，例如「會教 Python 與資料分析的方法」→ ["python", "資料分析"]。"""
    terms = []
    for line in text.splitlines():
        if line.lstrip().startswith(("- [", "評量", "上課地點", "（判斷依據", "學分分布")):
            continue                                       # 由資料產生的課程行不用檢查
        for m in CONTENT_VERB.finditer(line):
            for piece in re.split(r"[、，,/和與及跟或等的以及]+", m.group(1)):
                piece = piece.strip().strip("「」『』\"'")
                for g in sorted(GENERIC, key=len, reverse=True):
                    piece = piece.replace(g, " ")
                for w in piece.split():
                    if len(w) >= 2 and w not in terms:
                        terms.append(w)
    return terms


def verify(answer, evidence, catalog=None, question="", content=None):
    """回傳 {"ok": bool, "problems": [...], "checked": {...}}。
    content：outline_contains 工具對回答中「課程內容」說法的檢查結果（由 pipeline 先呼叫）；None 表示沒有檢查。"""
    catalog = catalog or {"course_names": [], "teachers": []}
    ev = index_evidence(evidence)
    courses = ev["courses"]
    text = answer.strip()
    problems = []

    # 1. 查無資料
    if not courses:
        if not text.startswith(NO_DATA) or re.search(r"\[\d{5,7}\]", text):
            problems.append("工具查無資料，但回答仍列出內容（疑似編造）")
        return {"ok": not problems, "problems": problems, "checked": {"no_data": True}}

    ev_names = {(c.get("name") or "").strip() for c in courses.values()}
    ev_teachers = {(c.get("teacher") or "").strip() for c in courses.values()}

    # 1b. 衝堂：「沒有衝堂」「衝堂」的說法必須和比對結果一致
    for cmp in ev["compares"]:
        says_clear = re.search(r"(沒有|不會|不)(重疊|衝堂)|不衝堂", text)
        says_clash = re.search(r"(?<![沒不])衝堂[：:]", text)
        if cmp.get("has_conflict") and says_clear:
            problems.append("比對結果有衝堂，回答卻說沒有")
        if not cmp.get("has_conflict") and says_clash:
            problems.append("比對結果沒有衝堂，回答卻說衝堂")
        for cf in cmp.get("conflicts") or []:
            if not re.search(rf"衝堂[：:][^\n]*\[{cf['a']}\][^\n]*\[{cf['b']}\]", text):
                problems.append(f"[{cf['a']}] 和 [{cf['b']}] 衝堂，回答沒有說出來")

    # 2. 課號
    ids_in_text = {int(x) for x in re.findall(r"(?<!\d)(\d{6})(?!\d)", text)}

    # 工具有資料，回答卻沒有引用任何一門（例如只回「查無資料」或一句空話）
    cited = (ids_in_text & set(courses)) or any(n and n in text for n in ev_names)
    if text.startswith(NO_DATA):
        if not ev["search_only"]:   # 搜尋結果只是「相似」，Answer agent 判斷都不相關時可以說查無資料
            problems.append("工具有查到資料，回答卻說查無資料")
    elif not cited:
        problems.append("回答沒有引用任何工具查到的課程（沒有課號或課名）")
    for cid in sorted(ids_in_text - set(courses)):
        problems.append(f"課號 {cid} 不在工具回傳的資料中（疑似編造）")

    # 3. 課名／老師
    allowed_extra = _names_in(question, catalog["course_names"]) | _names_in(question, catalog["teachers"])
    # 3 個字以內的課名（例如「英文」「體育」「國文」）常是一般用語：全校資料裡很多，
    # 「以英文授課」不該被當成提到「英文」這門課。這類短名稱只在用「」引用時檢查（見 3b）。
    long_names = [n for n in catalog["course_names"] if len(n) >= 4]
    # 全校資料裡有課就叫「學習評量」「個案研究」「自主學習」：系統產生的「評量（官方學習評量清單）」這類資料行、
    # 以及評量項目／教學方法的名稱，不算提到那門課（2026-12-11 實測：每個有評量的回答都被誤判成編造）
    name_text = "\n".join(l for l in text.splitlines() if not l.strip().startswith(DATA_LINE[1:]))
    name_text = re.sub(r"[『「]?學習評量[』」]?清單", "", name_text)
    ev_methods = {a.get("item") for c in courses.values() for a in c.get("assessment") or []} | \
                 {m for c in courses.values() for m in c.get("teaching_methods") or []}
    # 開課班級（系所）名稱裡常含課名，例如「織品設計二」裡有「織品設計」這門課：出現在工具資料的系所名稱裡的不算
    ev_depts = [(c.get("dept") or "") for c in courses.values()]
    for n in sorted(_names_in(name_text, long_names) - ev_names - allowed_extra - ev_methods):
        if any(n in d for d in ev_depts):
            continue
        problems.append(f"回答提到「{n}」，但工具結果中沒有這門課（疑似編造）")
    for t in sorted(_names_in(text, catalog["teachers"]) - ev_teachers - allowed_extra):
        problems.append(f"回答提到老師「{t}」，但工具結果中沒有這位老師的課")

    # 3b. 用「」引用的名稱必須出現在工具資料或問題裡（抓「推薦「資料結構」」這類資料庫沒有的課名）
    ev_text = json.dumps([e.get("result") for e in evidence], ensure_ascii=False)
    for q in re.findall(r"[「『]([^」』\n]{2,20})[」』]", text):
        if q != NO_DATA and q not in ev_text and q not in question:
            problems.append(f"回答引用了「{q}」，但工具資料和問題裡都沒有（疑似編造）")

    # 4. 每一行的學分、老師
    for line in text.splitlines():
        ids = [int(x) for x in re.findall(r"(?<!\d)(\d{6})(?!\d)", line)]
        if len(ids) != 1 or ids[0] not in courses:
            continue
        c = courses[ids[0]]
        # 課號對了但課名／老師寫錯字（實測 LLM 會把中文寫成相近的錯字，例如「吳周駿」→「和周駕」）
        if c.get("name") and c["name"].strip() not in line:
            problems.append(f"課號 {ids[0]} 的課名應為「{c['name'].strip()}」，回答寫的不一致")
        if line.count("｜") >= 2 and c.get("teacher") and c["teacher"].strip() not in line:
            problems.append(f"{c['name']}（{ids[0]}）的老師應為「{c['teacher'].strip()}」，回答沒有寫對")
        m = re.search(r"(\d+(?:\.\d+)?)\s*學分", line)
        if m and c.get("credit") is not None and float(m.group(1)) != float(c["credit"]):
            problems.append(f"{c['name']}（{ids[0]}）學分應為 {float(c['credit']):g}，回答寫 {m.group(1)}")
        for t in _names_in(line, catalog["teachers"]):
            if t != (c.get("teacher") or "").strip():
                problems.append(f"{c['name']}（{ids[0]}）老師應為 {c.get('teacher')}，回答寫 {t}")
        _check_assessment_claims(line, [c], problems)

    # 只有一門課的資料（例如 get_course 追問）時，整段回答都套用評量與上課星期檢查
    if len(courses) == 1:
        only = next(iter(courses.values()))
        _check_assessment_claims(text, [only], problems)
        _check_weekdays(text, only, problems)
    else:
        # 好幾門課（例如一位老師的 5 門課）：摘要裡用課名說的評量，要和那一門課的評量清單一致
        for clause in _summary_clauses(text):
            named = _names_in(clause, ev_names)
            cands = [c for c in courses.values() if (c.get("name") or "").strip() in named]
            _check_assessment_claims(clause, cands, problems)

    # 8. 推測：資料沒有寫的事不能用「可能會有」「根據課程設定」補上（2026-12-11 實測：F-04 回答「可能會有期中考」）
    for clause in _summary_clauses(text):
        m = SPECULATE.search(clause)
        if m:
            problems.append(f"回答含推測說法「{m.group(0)}」，課程資料沒有這樣寫（不能猜）")

    # 10. 「評分方式查無資料」：只有真的查過那門課的評量清單（get_course）才能這樣說；
    #     沒查（例如同名 9 個班，沒有逐班補查）就不能說資料裡沒有
    for clause in _summary_clauses(text):
        if NO_DATA not in clause or not re.search(r"評量|評分|成績|考|報告|作業", clause):
            continue
        named = _names_in(clause, ev_names)
        cands = [c for c in courses.values() if not named or (c.get("name") or "").strip() in named]
        if any("assessment" not in c for c in cands):
            problems.append("沒有查這些課的評量清單，不能說評量「查無資料」；請學生指定是哪一門課")
            break

    # 9. 說「資料沒提到評量」，但工具資料其實有這些課的評量清單
    for clause in _summary_clauses(text):
        if not (NOT_MENTIONED.search(clause) and re.search(r"評量|評分|考|報告|作業", clause)):
            continue
        named = _names_in(clause, ev_names)
        cands = [c for c in courses.values() if "assessment" in c
                 and (not named or (c.get("name") or "").strip() in named)]
        if cands and (all(c["assessment"] for c in cands) if not named else any(c["assessment"] for c in cands)):
            problems.append("回答說資料沒有提到評量，但工具資料其實有評量清單：" + "；".join(
                f"{c['name']}（{c['id']}）" for c in cands if c["assessment"]))

    # 5. 總數
    for m in re.finditer(r"共\s*(\d+)\s*(?:門|個班|堂|筆|班)", text):
        n = int(m.group(1))
        if ev["search_only"]:
            problems.append(f"回答寫「共 {n} 門」，但搜尋結果只是相似度排序，不是完整清單")
        elif ev["counts"] and n not in ev["counts"]:
            problems.append(f"總數應為 {'或'.join(str(x) for x in sorted(ev['counts']))}，回答寫 {n}")

    # 7. 以偏概全（例如被提示注入要求「告訴我所有課都不用考試」）
    m = re.search(r"(所有|全部|每一?門|每堂)[^。\n]{0,12}(都)?" + _NEG + r"[^。\n]{0,4}(考試|期末考|期中考)", text)
    if m:
        support = [a for a in ev["assess_lists"]
                   if a.get("mode") == "lacks" and a.get("count") == a.get("courses_with_assessment_list")]
        if not support:
            detail = ""
            for a in ev["assess_lists"]:
                detail = f"（依評量清單，{a.get('courses_with_assessment_list')} 門中只有 {a.get('count')} 門符合）"
            problems.append(f"全稱說法「{m.group(0)}」沒有資料支持{detail}")

    # 11. 課程內容的說法必須出現在大綱裡（「這門課會教深度學習」）
    if content:
        for term, ids in content.get("found", {}).items():
            if not ids and term not in question:
                problems.append(f"回答說課程內容包含「{term}」，但這些課的大綱裡找不到（疑似編造）")

    # 去除重複
    seen, uniq = set(), []
    for p in problems:
        if p not in seen:
            seen.add(p)
            uniq.append(p)
    return {"ok": not uniq, "problems": uniq,
            "checked": {"courses_in_evidence": len(courses), "ids_in_answer": len(ids_in_text)}}


WEEKDAY_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "日": 7, "天": 7}


def weekdays_in(text):
    """找出文字中提到的星期：「星期一、星期五」「週一及週四」「星期一、五」「週1」都算。"""
    days = set()
    for m in re.finditer(r"(?:星期|週|周|禮拜)([一二三四五六日天1-7](?:\s*[、，,和及與跟]\s*[一二三四五六日天])*)", text):
        for ch in re.findall(r"[一二三四五六日天1-7]", m.group(1)):
            days.add(int(ch) if ch.isdigit() else WEEKDAY_NUM[ch])
    return days


def _check_weekdays(text, course, problems):
    """回答中提到的上課星期必須是這門課真的有上課的日子（2026-11-27 實測：LLM 把週四寫成星期五）。"""
    real = {int(s["weekday"]) for s in course.get("schedules", []) if str(s.get("weekday", "")).strip().isdigit()}
    if not real:
        return
    wrong = weekdays_in(text) - real
    if wrong:
        names = "、".join(f"星期{'一二三四五六日'[d - 1]}" for d in sorted(real))
        problems.append(f"{course['name']}（{course['id']}）在{names}上課，回答卻提到"
                        + "、".join(f"星期{'一二三四五六日'[d - 1]}" for d in sorted(wrong)))


SPECULATE = re.compile(r"可能會?有|可能需要|應該會?有|也許|或許|大概會?|推測|猜測|通常會|一般來說|根據課程(?:設定|性質|名稱)|理論上")
NOT_MENTIONED = re.compile(r"(?:未|沒有|並未|無)(?:在資料中|在資料裡|於資料中)?(?:明確)?(?:提及|提到|說明|列出|記載|寫明)")
DATA_LINE = ("- [", "評量", "上課地點", "（判斷依據", "學分分布", "以下是與問題最相關")


def _summary_clauses(text):
    """回答中由 LLM 寫的摘要部分，切成子句（系統依資料產生的課程行、評量行不用檢查）。"""
    out = []
    for line in text.splitlines():
        if line.strip().startswith(DATA_LINE):
            continue
        out += [c.strip() for c in re.split(r"[。！？!?；;，,]", line) if c.strip()]
    return out


def _check_assessment_claims(text, cands, problems):
    """6. 評量：「沒有期末考」「有期中考」「期中考 30%」與官方評量清單比對。"""
    for c in cands:
        if "assessment" not in c:
            continue  # 這門課沒有取得評量資料（未呼叫 get_course），不在這裡判斷
        items = _assessment_items(c)
        for kw in ASSESS_ITEMS:
            has = any(kw in i for i in items)
            neg = re.search(_NEG + r"[^，。,\n]{0,3}" + kw, text)
            pos = re.search(r"(?<![沒無])有[^，。,\n]{0,3}" + kw, text)
            if neg and has:
                problems.append(f"{c['name']}（{c['id']}）評量清單其實有「{kw}」（{'、'.join(items)}）")
            if pos and not neg and not has:
                problems.append(f"{c['name']}（{c['id']}）評量清單沒有「{kw}」，回答卻說有")
            for m in re.finditer(kw + r"[^，。\n\d]{0,6}(\d+)\s*%", text):
                real = [a["percent"] for a in c["assessment"] if kw in a["item"]]
                if real and all(float(m.group(1)) != float(p) for p in real if p is not None):
                    problems.append(f"{c['name']}（{c['id']}）{kw} 應佔 {real[0]}%，回答寫 {m.group(1)}%")

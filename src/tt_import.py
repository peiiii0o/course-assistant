"""在聊天室貼上一份課程清單，幫學生加入課表。

例如：
    3 學分 蔡幸蓁 計算機概論
    749446 程式設計概論 吳周駿 週四 D1-D4
每一行可以有課號、課名、老師、學分、星期（任意組合）。全部用 course-sql 的 MCP 工具查，不經過 LLM、不猜：
- 對到 1 門 → 可以直接加入
- 對到好幾班 → 列出來讓學生選
- 對不到 → 查無資料（不推薦別的課）
"""
import re

COURSE_ID = re.compile(r"(?<!\d)(\d{6})(?!\d)")
CREDIT = re.compile(r"(\d+(?:\.\d+)?)\s*學分")
WEEKDAY = re.compile(r"(?:週|周|星期|禮拜)\s*([一二三四五六日天1-7])")
SECTION = re.compile(r"\b(?:D[1-8N]|E[0-4])(?:\s*[-~～,、]\s*(?:D[1-8N]|E[0-4]))*\b", re.I)
BULLET = re.compile(r"^\s*(?:[-*•·・‧]|\d{1,2}[.)、])\s*")
DAY_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "日": 7, "天": 7}
ADD_WORDS = re.compile(r"(加入|加到|加進|放進|匯入).{0,4}課表|課表.{0,4}(加入|加上|匯入)")
MAX_LINES = 30


def _paren(s):
    """全形、半形括號都試：資料庫有「資訊系統專題（一）」也有「程式設計(一)」。"""
    return {s, s.replace("(", "（").replace(")", "）"), s.replace("（", "(").replace("）", ")")}


ORDER = ["D1", "D2", "D3", "D4", "DN", "D5", "D6", "D7", "D8", "E0", "E1", "E2", "E3", "E4"]


def _sections(text):
    """「D2-D4」→ D2、D3、D4；「D5,D6」→ D5、D6。"""
    out = []
    for m in SECTION.finditer(text.upper()):
        parts = re.split(r"\s*([-~～,、])\s*", m.group(0))
        toks = parts[0::2]
        seps = parts[1::2]
        out.append(toks[0])
        for sep, tok in zip(seps, toks[1:]):
            if sep in "-~～" and out[-1] in ORDER and tok in ORDER:
                out += ORDER[ORDER.index(out[-1]) + 1:ORDER.index(tok) + 1]
            else:
                out.append(tok)
    return list(dict.fromkeys(out))


def parse_line(line):
    """拆出一行裡的課號、學分、星期，剩下的字（老師、課名）留給比對。"""
    text = BULLET.sub("", line).strip()
    out = {"line": text, "ids": [int(x) for x in COURSE_ID.findall(text)]}
    m = CREDIT.search(text)
    out["credit"] = float(m.group(1)) if m else None
    out["weekdays"] = sorted({int(d) if d.isdigit() else DAY_NUM[d] for d in WEEKDAY.findall(text)})
    rest = COURSE_ID.sub(" ", text)
    rest = CREDIT.sub(" ", rest)
    rest = WEEKDAY.sub(" ", rest)
    out["sections"] = _sections(text)
    rest = SECTION.sub(" ", rest)
    rest = re.sub(r"[｜|/／,，、:：;；]", " ", rest)
    out["words"] = [w for w in rest.split() if w not in ("老師", "教授", "課", "課程")]
    return out


def looks_like_list(text):
    """這段文字是不是「要加入課表的課程清單」？是才走這條路，其他照原本的問答流程。"""
    lines = [l for l in text.splitlines() if l.strip()]
    if ADD_WORDS.search(text):
        return True
    if len(lines) < 2:
        return False
    hits = sum(1 for l in lines if CREDIT.search(l) or COURSE_ID.search(l))
    return hits >= 2 and hits >= len(lines) / 2


def _course_lines(text):
    lines = [l for l in text.splitlines() if l.strip()]
    if len(lines) == 1:          # 「幫我把 749446 和 752720 加入課表」
        return lines
    # 多行時，只留像課程的行（「幫我加入課表：」這種標題行跳過）
    return [l for l in lines if not (ADD_WORDS.search(l) and not COURSE_ID.search(l) and len(parse_line(l)["words"]) <= 2
                                     and not CREDIT.search(l))][:MAX_LINES]


def _slots(c):
    """filter_courses 的 schedule 格式是「1:D5,D6,D7 4:D8,E0」（多個時段用空白分開）→ {(1, "D5"), ...}"""
    out = set()
    for part in re.split(r"[\s;]+", c.get("schedule") or ""):
        day, _, secs = part.partition(":")
        if day.strip().isdigit():
            out |= {(int(day), x.strip().upper()) for x in secs.split(",") if x.strip()}
    return out


def _filter(rows, p):
    """有寫學分、星期、節次的話，用來縮小範圍（同名課好幾班時特別有用）。"""
    if p["credit"] is not None:
        rows = [c for c in rows if c.get("credit") is not None and float(c["credit"]) == p["credit"]]
    if p["weekdays"]:
        rows = [c for c in rows if set(p["weekdays"]) <= {d for d, _ in _slots(c)}]
    if p["sections"]:
        rows = [c for c in rows if set(p["sections"]) <= {sec for _, sec in _slots(c)}]
    return rows


def match_line(p, call, teachers):
    """用 MCP 工具找出這一行對到的課。回傳 {"status": "one"|"many"|"none", "courses": [...]}。"""
    if p["ids"]:
        found = [c for c in (call("get_course", {"course_id": i}) for i in p["ids"]) if c.get("found")]
        return {"status": "one" if found else "none", "courses": found}
    words = list(p["words"])
    teacher = next((w for w in words if w in teachers), None)
    if not teacher:   # 沒有空格：「蔡幸蓁計算機概論」→ 從開頭或結尾找老師名字
        for i, w in enumerate(words):
            hit = next((tc for tc in teachers if len(tc) >= 2 and tc != w and (w.startswith(tc) or w.endswith(tc))), None)
            if hit:
                teacher = hit
                words[i] = w[len(hit):] if w.startswith(hit) else w[:-len(hit)]
                break
    names = [w for w in words if w != teacher]
    if not names and not teacher:
        return {"status": "none", "courses": []}
    name = "".join(names)
    rows = {}
    for n in (_paren(name) if name else {None}):
        args = {"limit": 100}
        if n:
            args["name_contains"] = n
        if teacher:
            args["teacher"] = teacher
        for c in call("filter_courses", args).get("courses") or []:
            rows.setdefault(c["id"], c)
    rows = list(rows.values())
    if name:   # 課名完全相同的優先（「人工智慧」不要對到「人工智慧導論」）
        exact = [c for c in rows if c.get("name") in _paren(name)]
        rows = exact or rows
    rows = _filter(rows, p)
    if not rows:
        return {"status": "none", "courses": []}
    return {"status": "one" if len(rows) == 1 else "many", "courses": rows}


def import_courses(text, call, teachers):
    """整段文字 → 每一行的比對結果。"""
    teachers = set(teachers)
    out = []
    for line in _course_lines(text):
        p = parse_line(line)
        if len(p["ids"]) > 1:     # 一行好幾個課號：拆開
            for i in p["ids"]:
                q = dict(p, ids=[i], line=f"{i}")
                out.append({**q, **match_line(q, call, teachers)})
            continue
        out.append({**p, **match_line(p, call, teachers)})
    return out

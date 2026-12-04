"""
System 2 介面：輔大課程大綱查詢（MCP + Multi-Agent 驗證）
執行（專案根目錄）：
    streamlit run src/app.py

沒有設定 CF_ACCOUNT_ID / CF_API_TOKEN 時以「離線規則模式」執行（現場網路斷線時的備案）。
右上角可切換中文／English（介面文字與回答；問題仍需用中文輸入），文字與對照表在 i18n.py。
"""

import html
import re
import sys
from pathlib import Path

import streamlit as st

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
sys.path.insert(0, str(SRC))

from mcp_hub import MCPHub          # noqa: E402
from pipeline import Assistant      # noqa: E402
import verifier                     # noqa: E402
import i18n                         # noqa: E402
from i18n import t                  # noqa: E402

# 語言：網址 ?lang=en 可直接開英文版；之後用右上角的切換鈕
if "lang" not in st.session_state:
    st.session_state.lang = "en" if st.query_params.get("lang") == "en" else "zh"
LANG = st.session_state.lang

st.set_page_config(page_title=t(LANG, "page_title"), layout="wide")

# ---------- 樣式：學校查詢系統的樣子，不是聊天機器人 ----------
NAVY = "#1d3557"
st.markdown(f"""
<style>
html, body, [class*="css"], .stMarkdown, input, button {{
  font-family: "Noto Sans TC", "Microsoft JhengHei", "PingFang TC", sans-serif;
}}
[data-testid="stAppDeployButton"] {{ display: none; }}
.block-container {{ padding-top: 3.4rem; padding-bottom: 6rem; max-width: 980px; }}
.topbar {{
  background: {NAVY}; color: #fff; padding: 14px 22px; border-radius: 4px;
  display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 18px;
}}
.topbar .t {{ font-size: 1.25rem; font-weight: 600; letter-spacing: .04em; }}
.topbar .s {{ font-size: .85rem; opacity: .8; }}
.q {{ font-size: .85rem; color: #6b7280; margin: 0 0 2px; }}
.qtext {{ font-size: 1.15rem; font-weight: 600; color: #111827; margin: 0 0 10px; }}
.count {{ font-size: 1rem; color: #111827; margin: 4px 0 8px; }}
.ok {{ color: #166534; font-size: .85rem; }}
.fix {{ color: #92400e; font-size: .85rem; }}
.bad {{ color: #991b1b; font-size: .85rem; }}
.muted {{ color: #6b7280; font-size: .85rem; }}
.notice {{ border-left: 3px solid #b45309; background: #fffbeb; padding: 6px 12px;
          font-size: .88rem; color: #78350f; margin: 6px 0 10px; }}
.course-h {{ font-size: 1.2rem; font-weight: 600; margin: 4px 0 2px; }}
.course-m {{ color: #374151; font-size: .92rem; margin-bottom: 12px; }}
.tag {{ display: inline-block; border: 1px solid #d1d5db; border-radius: 3px;
       padding: 1px 8px; margin: 0 6px 6px 0; font-size: .82rem; color: #374151; }}
table.ct {{ width: 100%; border-collapse: collapse; font-size: .9rem; margin: 4px 0 10px; }}
table.ct th {{ background: #f1f4f8; color: {NAVY}; font-weight: 600; text-align: left;
              padding: 7px 10px; border-bottom: 2px solid {NAVY}; white-space: nowrap; }}
table.ct td {{ padding: 6px 10px; border-bottom: 1px solid #e5e7eb; vertical-align: top; }}
table.ct tr:hover td {{ background: #f9fafb; }}
table.ct .r {{ text-align: right; }}
table.ct td.nw {{ white-space: nowrap; }}
[data-testid="stBottomBlockContainer"] {{ max-width: 980px; }}
table.ct tr.hl td {{ background: #fef3c7; font-weight: 600; }}
[data-testid="stStatusWidget"] {{ visibility: hidden; }}
.me {{ display: flex; justify-content: flex-end; margin: 18px 0 8px; }}
.me .bubble {{ background: {NAVY}; color: #fff; padding: 9px 15px; border-radius: 14px 14px 2px 14px;
              max-width: 70%; font-size: .97rem; line-height: 1.5; }}
div[class*="st-key-bot-"] {{ background: #f6f7f9; border: 1px solid #e5e7eb;
              border-radius: 14px 14px 14px 2px; padding: 14px 18px; max-width: 100%; }}
div[class*="st-key-bot-"] table.ct {{ background: #fff; }}
.hello {{ background: #f6f7f9; border: 1px solid #e5e7eb; border-radius: 14px 14px 14px 2px;
         padding: 14px 18px; max-width: 92%; margin: 8px 0 14px; color: #374151; line-height: 1.6; }}
div[data-testid="stForm"] {{ border: 1px solid #d1d5db; border-radius: 4px; padding: 14px 16px 6px; }}
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def get_hub():
    return MCPHub()


@st.cache_resource
def get_system1():
    """System 1（naive RAG）只用來做對照；缺索引或憑證時回傳 None。"""
    try:
        sys.path.insert(0, str(ROOT))
        import rag_core
        return rag_core, rag_core.Retriever(db_path=str(ROOT / "courses.db"))
    except Exception:
        return None


hub = get_hub()
if "bot" not in st.session_state:
    st.session_state.bot = Assistant(hub=hub)
    st.session_state.history = []
bot = st.session_state.bot
stats = hub.read_resource("courses://stats")

ID_LINE = re.compile(r"^\s*-\s*\[(\d+)\]")
ID_ANY = re.compile(r"\[(\d+)\]")


def fmt_credit(c):
    try:
        return f"{float(c):g}"
    except (TypeError, ValueError):
        return c or "—"


class Raw(str):
    """表格裡已經是 HTML 的儲存格（不再跳脫）。"""


def _cell(v):
    if isinstance(v, Raw):
        return str(v)
    return html.escape(str(v if v is not None else "—"))


def html_table(rows, cols, right=(), wrap=(), mark=lambda r: False):
    """自己畫表格（不用 st.dataframe：有些 Windows 的應用程式控制會擋 pandas 的 DLL）。"""
    head = "".join(f'<th class="{"r" if c in right else ""}">{html.escape(c)}</th>' for c in cols)
    body = "".join(('<tr class="hl">' if mark(r) else "<tr>") + "".join(
        f'<td class="{"r" if c in right else ""} {"" if c in wrap else "nw"}">{_cell(r.get(c))}</td>'
        for c in cols) + "</tr>" for r in rows)
    st.markdown(f'<table class="ct"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>',
                unsafe_allow_html=True)


def split_answer(answer):
    """把回答拆成：說明文字、課程清單上的課號（依出現順序）。課程那幾行改用表格呈現。"""
    summary, ids, in_course = [], [], False
    for line in answer.splitlines():
        m = ID_LINE.match(line)
        if m:
            ids.append(int(m.group(1)))
            in_course = True
        elif in_course and line.startswith(("  ", "\t")):
            continue  # 課程那一行底下的縮排細節（評量、地點）
        else:
            in_course = False
            summary.append(line)
    if not ids:  # 回答沒有條列格式時，仍抓出文中提到的課號
        ids = [int(x) for x in ID_ANY.findall(answer)]
    return "\n".join(summary).strip(), list(dict.fromkeys(ids))


# ---------- 頁首 ----------
_, lang_col = st.columns([5, 1])
if "lang_pick" in st.session_state and st.session_state.lang_pick is None:  # 再點一次已選的選項會取消選取
    st.session_state.lang_pick = "English" if LANG == "en" else "中文"
with lang_col:
    picked = st.segmented_control("Language", ["中文", "English"], key="lang_pick",
                                  default="English" if LANG == "en" else "中文",
                                  label_visibility="collapsed")
    new_lang = "en" if picked == "English" else "zh" if picked == "中文" else LANG
    if new_lang != LANG:
        st.session_state.lang = new_lang
        st.rerun()
st.markdown(f"""
<div class="topbar">
  <span class="t">{t(LANG, "title")}</span>
  <span class="s">{t(LANG, "stats", terms=", ".join(stats["terms"]), n=stats["courses"])}</span>
</div>""", unsafe_allow_html=True)

# ---------- 展示模式：網址加 ?demo=1 才出現側邊欄（系統資訊、Demo 題組、System 1 對照） ----------
# 學生看到的只有聊天畫面；擺攤時用 http://localhost:8501/?demo=1 開。
DEMO = st.query_params.get("demo") == "1"
show_trace, compare, s1 = True, False, None
if DEMO:
    with st.sidebar:
        st.subheader(t(LANG, "sys_info"))
        idx = hub.call("index_status", {})
        st.markdown(t(LANG, "sys_mode", mode=bot.mode) + "  \n" + t(LANG, "sys_data", n=stats["courses"]) + "  \n"
                    + t(LANG, "sys_index", v=idx["vector_indexed"], k=idx["keyword_indexed"])
                    + ("" if idx["vector_available"] else t(LANG, "sys_no_vec")))
        st.caption("MCP Servers：" + "、".join(sorted({v['server'] for v in hub.tools.values()})))
        with st.expander(t(LANG, "sync")):
            sync = hub.call("sync_status", {})
            if sync.get("error"):
                st.caption(t(LANG, "sync_err", e=sync["error"]))
            else:
                st.caption(t(LANG, "sync_status", db=sync["db_updated"],
                             idx=sync["index_updated"] or t(LANG, "sync_none"))
                           + (t(LANG, "sync_rebuild") if sync["index_needs_rebuild"] else ""))
                cid = st.text_input(t(LANG, "sync_id"), placeholder=t(LANG, "sync_ph"), key="sync_id")
                if st.button(t(LANG, "sync_check"), disabled=not cid.strip().isdigit(), use_container_width=True):
                    with st.spinner(t(LANG, "sync_wait")):
                        st.session_state.sync_result = hub.call("check_outline_updates", {"course_id": int(cid)})
                res = st.session_state.get("sync_result")
                if res:
                    if res.get("error") or not res.get("found", True):
                        st.warning(res.get("error") or t(LANG, "sync_nodata"))
                    elif res.get("changed") is False:
                        st.success(t(LANG, "sync_same", name=res["name"]))
                    elif res.get("changed"):
                        st.warning(t(LANG, "sync_changed", name=res["name"]))
                        st.caption(t(LANG, "sync_before") + "、".join(res["assessment_before"]))
                        st.caption(t(LANG, "sync_now") + "、".join(res["assessment_now"]))
                        if st.button(t(LANG, "sync_write"), type="primary", use_container_width=True):
                            st.session_state.sync_result = hub.call(
                                "refresh_course", {"course_id": res["id"], "confirm": True})
                            st.rerun()
                    elif res.get("written"):
                        st.success(t(LANG, "sync_written", name=res["name"]) + "、".join(res["assessment_now"]))
                        st.caption(res.get("hint") or "")
        show_trace = st.toggle(t(LANG, "show_trace"), value=True)
        s1 = get_system1()
        compare = st.toggle(t(LANG, "compare"), value=False, disabled=s1 is None,
                            help=None if s1 else t(LANG, "compare_help"))
        st.divider()
        st.markdown(f"**{t(LANG, 'demo_title')}**")
        for zh_label, en_label, qs in i18n.DEMOS:
            label = en_label if LANG == "en" else zh_label
            shown_qs = [en if LANG == "en" else zh for zh, en in qs]
            if st.button(label, key=f"demo-{zh_label}", use_container_width=True, help=" → ".join(shown_qs)):
                if len(qs) > 1:            # 追問示範：先清掉上下文，再依序問
                    st.session_state.history = []
                    bot.reset()
                st.session_state.pending = [{"q": zh, "en": en} for zh, en in qs]
        if st.button(t(LANG, "clear"), type="secondary", use_container_width=True):
            st.session_state.history = []
            bot.reset()


# ---------- 結果 ----------
def status_line(tr):
    fixed = len(tr["attempts"]) > 1 or any(s["step"] == "fallback" for s in tr["steps"])
    if not tr["verified"]:
        return f'<span class="bad">{t(LANG, "bad")}</span>'
    if fixed:
        return f'<span class="fix">{t(LANG, "fixed")}</span>'
    return f'<span class="ok">{t(LANG, "ok")}</span>'


def _asked(item, question):
    """評量項目是否就是問題問的那一項（例如問「期中考」就標出「期中考」那一列）。"""
    core = re.sub(r"[（(].*", "", item).strip()
    return len(core) >= 2 and core in question


def name_cell(c):
    """英文模式：官方英文課名，下面小字附中文課名（學生在學校系統看到的是中文）。"""
    if LANG == "en":
        return Raw(f'{html.escape(i18n.course_name(c, "en"))}'
                   f'<br><span class="muted">{html.escape(c.get("name") or "")}</span>')
    return c.get("name")


def render_detail(c, question=""):
    """只有一門課、而且有完整資料時：顯示課程詳細資訊。"""
    zh_sub = (f' <span class="muted">{html.escape(c.get("name") or "")}</span>' if LANG == "en" else "")
    meta = " · ".join(x for x in [
        c.get("teacher") or "", t(LANG, "credits_unit", c=fmt_credit(c.get("credit"))),
        i18n.course_type(c.get("type", ""), LANG), c.get("dept") or "",
        i18n.course_lang(c.get("language", ""), LANG)] if x)
    st.markdown(f'<div class="course-h">{html.escape(i18n.course_name(c, LANG))}'
                f' <span class="muted">{c["id"]}</span></div>'
                + (f'<div class="muted">{zh_sub}</div>' if zh_sub else "")
                + f'<div class="course-m">{html.escape(meta)}</div>', unsafe_allow_html=True)
    left, right = st.columns([3, 2])
    item, pct = t(LANG, "item"), t(LANG, "pct")
    with left:
        st.markdown(f"**{t(LANG, 'assess')}**")
        if c.get("assessment"):
            html_table([{item: i18n.assess_item(a["item"], LANG), pct: f"{a['percent']:g}%", "_zh": a["item"]}
                        for a in c["assessment"]],
                       [item, pct], right=(pct,), wrap=(item,),
                       mark=lambda r: _asked(r["_zh"], question))
        else:
            st.markdown(f'<span class="muted">{t(LANG, "not_listed")}</span>', unsafe_allow_html=True)
    with right:
        st.markdown(f"**{t(LANG, 'when_where')}**")
        for s in c.get("schedules") or []:
            st.markdown(f"{i18n.weekday(s['weekday'], LANG)} {s['section']}　{s.get('room') or ''}")
        if not c.get("schedules"):
            st.markdown(i18n.fmt_schedule(c.get("schedule"), LANG))
        if c.get("teaching_methods"):
            st.markdown(f"**{t(LANG, 'methods')}**")
            st.markdown("".join(f'<span class="tag">{html.escape(i18n.method(m, LANG))}</span>'
                                for m in c["teaching_methods"]), unsafe_allow_html=True)


def render_result(tr, courses):
    summary, ids = split_answer(tr["answer"])
    if tr["injection"] and summary.startswith("（"):
        first, _, summary = summary.partition("\n")
        notice = i18n.INJECTION_NOTE["en"] if LANG == "en" else first.strip("（）")
        st.markdown(f'<div class="notice">{html.escape(notice)}</div>', unsafe_allow_html=True)
    shown = [courses[i] for i in ids if i in courses]
    if LANG == "en" and tr["verified"]:
        summary = i18n.en_summary(tr, shown)

    if summary:
        st.markdown(f'<div class="count">{html.escape(summary).replace(chr(10), "<br>")}</div>',
                    unsafe_allow_html=True)
    if len(shown) == 1 and shown[0].get("found"):
        render_detail(shown[0], tr["question"])
    elif shown:
        cols = t(LANG, "cols")
        html_table([dict(zip(cols, [
            c["id"], name_cell(c), c.get("teacher"), fmt_credit(c.get("credit")),
            i18n.course_type(c.get("type"), LANG), c.get("dept"), i18n.fmt_schedule(c.get("schedule"), LANG),
        ])) for c in shown], cols, right=(cols[3],), wrap=(cols[1],))
    if tr.get("llm_error"):
        st.markdown(f'<div class="notice">{html.escape(t(LANG, "llm_down", err=i18n.llm_error(str(tr["llm_error"]), LANG)))}</div>',
                    unsafe_allow_html=True)
    st.markdown(f'{status_line(tr)} <span class="muted">· {t(LANG, "seconds", s=tr["latency_s"])}</span>',
                unsafe_allow_html=True)


def render_trace(tr):
    """查核紀錄。Router 的判斷理由與 Verifier 找到的問題是系統原始紀錄，維持原文。"""
    names = t(LANG, "steps")
    colon = "：" if LANG == "zh" else ": "
    with st.expander(t(LANG, "check_log")):
        n = 0
        for s in tr["steps"]:
            if s["step"] not in names:
                continue
            n += 1
            head = (f"{n}. {names[s['step']]}（{i18n.STEP_AGENT[s['step']]}）" if LANG == "zh"
                    else f"{n}. {names[s['step']]} ({i18n.STEP_AGENT[s['step']]})")
            if s["step"] == "tool":
                args = ", ".join(f"{k}={v}" for k, v in s["args"].items())
                extra = i18n.note(s.get("note"), LANG)
                st.markdown(f"{head}{colon}`{s['server']}` → `{s['tool']}({args})` → "
                            f"{i18n.tool_summary(s['summary'], LANG)}"
                            + ((f"（{extra}）" if LANG == "zh" else f" ({extra})") if extra else ""))
            elif s["step"] == "router":
                by = t(LANG, "by").get(s["by"], s["by"])
                st.markdown(head + t(LANG, "router_by", by=by, reason=i18n.router_reason(s["reason"], LANG))
                            + (f"  \n{s['note']}" if s.get("note") else ""))
            elif s["step"] == "answer":
                st.markdown(f"{head}{colon}{t(LANG, 'draft_n', n=s['attempt'])}")
            elif s["step"] == "verifier":
                if s["ok"]:
                    st.markdown(f"{head}{colon}{t(LANG, 'draft_ok', n=s['attempt'])}")
                else:
                    st.markdown(f"{head}{colon}{t(LANG, 'draft_bad', n=s['attempt'])}")
                    for p in s["problems"]:
                        st.markdown(f"    - {p}")
            else:
                st.markdown(f"{head}{colon}{i18n.note(s['note'], LANG)}")
        blocked = [a for a in tr["attempts"] if not a["verdict"]["ok"]]
        if blocked:
            st.markdown(f"**{t(LANG, 'blocked')}**")
            for a in blocked:
                st.code(a["draft"], language=None)


def bubble(text):
    st.markdown(f'<div class="me"><div class="bubble">{html.escape(text)}</div></div>',
                unsafe_allow_html=True)


def shown_question(turn):
    """示範問題在英文模式顯示英文；自己打的問題照原樣顯示。"""
    return turn.get("q_en") if LANG == "en" and turn.get("q_en") else turn["trace"]["question"]


def render_turn(turn, i, show_question=True):
    tr = turn["trace"]
    courses = verifier.index_evidence(tr.get("evidence") or [])["courses"]
    if show_question:
        bubble(shown_question(turn))
    with st.container(key=f"bot-{i}"):
        if turn.get("system1"):
            a, b = st.columns(2)
            with a:
                st.markdown("**System 2**")
                render_result(tr, courses)
            with b:
                st.markdown(f"**{t(LANG, 's1_title')}**")
                st.markdown(turn["system1"].replace("\n", "  \n"))
                st.markdown(f'<span class="bad">{t(LANG, "s1_unchecked")}</span>', unsafe_allow_html=True)
        else:
            render_result(tr, courses)
        if show_trace:
            render_trace(tr)


# ---------- 對話 ----------
if st.session_state.history and not DEMO:
    if st.columns([6, 1])[1].button(t(LANG, "clear"), type="tertiary", use_container_width=True):
        st.session_state.history = []
        bot.reset()
        st.rerun()

for i, turn in enumerate(st.session_state.history):
    render_turn(turn, i)

if not st.session_state.history and not st.session_state.get("pending"):
    st.markdown(f'<div class="hello">{t(LANG, "hello")}</div>', unsafe_allow_html=True)
    for col, (zh_label, en_label, q) in zip(st.columns(len(i18n.QUICK)), i18n.QUICK):
        if col.button(en_label if LANG == "en" else zh_label, key=f"quick-{zh_label}", use_container_width=True):
            st.session_state.pending = [{"q": q, "en": en_label}]
            st.rerun()

typed = st.chat_input(t(LANG, "placeholder"))
queue = [{"q": typed}] if typed and typed.strip() else st.session_state.pop("pending", [])
for item in queue:
    question = item["q"]
    i = len(st.session_state.history)
    bubble(item["en"] if LANG == "en" and item.get("en") else question)
    with st.spinner(t(LANG, "thinking")):
        try:
            trace = bot.ask(question)
        except Exception as e:
            msg = str(e)
            if "429" in msg or "neurons" in msg:
                msg = t(LANG, "quota")
            st.error(t(LANG, "failed", msg=msg))
            st.stop()
        turn = {"trace": trace, "q_en": item.get("en")}
        if compare and s1:
            try:
                reply, _ = s1[0].answer(s1[1], question)
                turn["system1"] = reply
            except Exception as e:
                turn["system1"] = t(LANG, "s1_failed", e=e)
    st.session_state.history.append(turn)
    render_turn(turn, i, show_question=False)

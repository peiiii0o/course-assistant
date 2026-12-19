"""
System 2 介面：輔大課程大綱查詢（MCP + Multi-Agent 驗證）
執行（專案根目錄）：
    streamlit run src/app.py

沒有設定 CF_ACCOUNT_ID / CF_API_TOKEN 時以「離線規則模式」執行（現場網路斷線時的備案）。
右上角可切換中文／English（介面文字與回答；英文問題由 en_query.py 轉成中文條件），文字與對照表在 i18n.py。
"""

import html
import json
import re
import sys
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
sys.path.insert(0, str(SRC))

from mcp_hub import MCPHub          # noqa: E402
from pipeline import Assistant      # noqa: E402
import verifier                     # noqa: E402
import tt_import                    # noqa: E402
import i18n                         # noqa: E402
import terms                        # noqa: E402
import auth                         # noqa: E402

# Streamlit 只會重新執行 app.py，不一定重新載入 i18n.py：git pull 之後介面文字可能還是舊的（KeyError: 'tt_col'）。
# i18n.py 改過就重新載入一次。
import importlib                    # noqa: E402
_i18n_mtime = Path(i18n.__file__).stat().st_mtime
if getattr(i18n, "_loaded_mtime", None) != _i18n_mtime:
    i18n = importlib.reload(i18n)
i18n._loaded_mtime = _i18n_mtime
t = i18n.t

# 語言：網址 ?lang=en 可直接開英文版；之後用右上角的切換鈕
if "lang" not in st.session_state:
    st.session_state.lang = "en" if st.query_params.get("lang") == "en" else "zh"
LANG = st.session_state.lang

st.set_page_config(page_title=t(LANG, "page_title"), layout="wide")

# ---------- 樣式：學校查詢系統的樣子，不是聊天機器人 ----------
NAVY = "#1b2a4a"
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;500;700&display=swap');
html, body, [class*="css"], .stMarkdown, input, textarea, button {{
  font-family: "Noto Sans TC", "PingFang TC", "Microsoft JhengHei", sans-serif;
}}
.stApp {{ background: #f4f5f8; }}
[data-testid="stAppDeployButton"], [data-testid="stMainMenu"] {{ display: none; }}
/* Streamlit 內建頁首是透明的，但會擋住捲動後固定在上方的導覽列（點「我的課表」沒反應）→ 只讓它的按鈕能點 */
header[data-testid="stHeader"], header[data-testid="stHeader"] * {{ pointer-events: none; background: transparent; }}
header[data-testid="stHeader"] button, header[data-testid="stHeader"] a {{ pointer-events: auto; }}
.st-key-lang_pick {{ margin-left: auto; }}
div[data-testid="stLayoutWrapper"]:has(> .st-key-topnav) {{ position: sticky; top: 0; z-index: 990;
  background: #f4f5f8; padding: 6px 0 4px; border-bottom: 1px solid #e3e6ec; }}
.st-key-topnav [data-testid="stHorizontalBlock"] {{ align-items: center; }}
div[class*="st-key-crow-"] {{ border-bottom: 1px solid #eef0f4; padding: 2px 0; }}
div[class*="st-key-crow-"]:hover {{ background: #f7f9fc; }}
div[class*="st-key-crow-"] p {{ margin: 0; font-size: .9rem; overflow-wrap: normal; word-break: normal; }}
div[class*="st-key-crowh-"] p {{ margin: 0; font-size: .82rem; color: #6b7280; font-weight: 600; }}
div[class*="st-key-crows-"] {{ background: #fff; border: 1px solid #e3e6ec; border-radius: 12px; padding: 6px 12px;
  margin: 4px 0 12px; }}
div[class*="st-key-tta-"] button {{ padding: 2px 4px; min-height: 0; font-size: .8rem; white-space: nowrap; }}
div[class*="st-key-tta-"] button p {{ white-space: nowrap; font-size: .8rem; }}
[data-testid="stPopover"] button {{ border: none; background: transparent; font-size: 1.2rem; padding: 0 8px; }}
[data-testid="stPopover"] button svg {{ display: none; }}
.menu-link {{ display: block; text-align: center; padding: 6px 0; color: #1b2a4a !important;
  text-decoration: none !important; border: 1px solid #d6dbe4; border-radius: 8px; font-size: .9rem; }}
.menu-link:hover {{ background: #eef2f9; }}
[data-testid="stPopoverBody"] hr {{ margin: 10px 0; }}
a.cid {{ color: inherit; text-decoration: none; border-bottom: 1px dashed #9aa6bd; }}
a.cid:hover {{ color: #24406e; border-bottom-style: solid; }}
a.official {{ font-size: .82rem; text-decoration: none; color: #24406e; border: 1px solid #c9d3e6;
  border-radius: 999px; padding: 2px 10px; margin-left: 8px; font-weight: 500; white-space: nowrap; }}
.coverage {{ font-size: .82rem; color: #6b7280; margin-top: 6px; line-height: 1.6; }}
.cmp-banner {{ border-radius: 10px; padding: 10px 14px; margin: 4px 0 12px; font-weight: 600; font-size: .95rem; }}
.cmp-ok {{ background: #e7f5ee; color: #166534; }}
.cmp-bad {{ background: #fdecec; color: #991b1b; }}
table.ct.cmp td:first-child {{ color: #6b7280; font-weight: 600; white-space: nowrap; width: 1%; }}
table.ct.cmp td:nth-child(2) {{ font-weight: 400; color: #1f2937; }}
table.ct.tt th, table.ct.tt td {{ text-align: center; font-size: .78rem; padding: 6px 4px; }}
table.ct.tt td {{ font-weight: 500 !important; color: #1f2937 !important; min-width: 70px; height: 30px; }}
table.ct.tt tbody th {{ background: #f6f7fa; color: #6b7280; width: 86px; white-space: nowrap; }}
table.ct.tt {{ table-layout: fixed; }}
table.ct.tt thead th:first-child {{ width: 86px; }}
table.ct.tt .tt-time {{ font-size: .68rem; font-weight: 400; color: #8a93a6; }}
table.ct.tt tr.tt-noon td, table.ct.tt tr.tt-noon th {{ border-top: 2px solid #e3e6ec; border-bottom: 2px solid #e3e6ec; }}
table.ct.tt td.tt-clash {{ background: #fbd5d5 !important; color: #991b1b !important; font-weight: 700 !important; }}
.st-key-tt-open button {{ border-radius: 999px; font-size: .85rem; }}
.asked-as {{ text-align: right; font-size: .78rem; color: #6b7280; margin: -4px 0 8px; }}
.menu-about {{ font-size: .82rem; color: #4b5563; line-height: 1.6; max-width: 260px; }}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stStatusWidget"] {{ visibility: hidden; }}
.block-container {{ padding-top: 2.6rem; padding-bottom: 7rem; max-width: 1000px; }}
[data-testid="stBottomBlockContainer"] {{ max-width: 1000px; background: transparent; }}
[data-testid="stBottom"] > div {{ background: linear-gradient(to top, #f4f5f8 70%, rgba(244,245,248,0)); }}

/* 頁首 */
.topbar {{
  background: linear-gradient(120deg, {NAVY} 0%, #24406e 100%); color: #fff;
  padding: 22px 28px; border-radius: 14px; margin-bottom: 22px;
  display: flex; justify-content: space-between; align-items: center; gap: 16px;
  box-shadow: 0 6px 20px rgba(27,42,74,.18);
}}
.topbar .brand {{ display: flex; align-items: center; gap: 14px; }}
.topbar .logo {{ width: 44px; height: 44px; border-radius: 12px; background: rgba(255,255,255,.14);
  display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 1.15rem; }}
.topbar .t {{ font-size: 1.35rem; font-weight: 700; letter-spacing: .03em; line-height: 1.2; }}
.topbar .sub {{ font-size: .86rem; opacity: .78; margin-top: 2px; }}
.topbar .chips {{ display: flex; gap: 8px; flex-wrap: wrap; justify-content: flex-end; }}
.topbar .chip {{ background: rgba(255,255,255,.14); border: 1px solid rgba(255,255,255,.22);
  border-radius: 999px; padding: 4px 12px; font-size: .8rem; white-space: nowrap; }}

/* 歡迎卡 */
.hello {{ background: #fff; border: 1px solid #e3e6ec; border-radius: 16px; padding: 22px 24px;
  margin: 4px 0 14px; color: #374151; line-height: 1.7; box-shadow: 0 2px 10px rgba(17,24,39,.04); }}
.hello h4 {{ margin: 0 0 6px; font-size: 1.1rem; color: {NAVY}; font-weight: 700; }}
.hello .rule {{ display: inline-block; margin-top: 10px; background: #eef6f4; color: #1d6b62;
  border-radius: 8px; padding: 4px 10px; font-size: .85rem; }}
.try {{ font-size: .85rem; color: #6b7280; margin: 6px 0 6px 2px; }}
div[class*="st-key-quick-"] button {{ background: #fff; border: 1px solid #d6dbe4; border-radius: 999px;
  color: {NAVY}; font-size: .9rem; padding: 6px 12px; transition: all .15s; }}
div[class*="st-key-quick-"] button:hover {{ border-color: {NAVY}; background: #eef2f9; color: {NAVY}; }}

/* 對話 */
.me {{ display: flex; justify-content: flex-end; margin: 22px 0 10px; }}
.me .bubble {{ background: {NAVY}; color: #fff; padding: 10px 16px; border-radius: 16px 16px 4px 16px;
  max-width: 72%; font-size: .98rem; line-height: 1.55; box-shadow: 0 3px 10px rgba(27,42,74,.15); }}
div[class*="st-key-bot-"] {{ background: #fff; border: 1px solid #e3e6ec; border-radius: 16px 16px 16px 4px;
  padding: 18px 22px 12px; box-shadow: 0 2px 12px rgba(17,24,39,.05); }}
.count {{ font-size: 1.02rem; color: #111827; margin: 0 0 12px; line-height: 1.65; }}
.count b {{ color: {NAVY}; }}
.nodata {{ display: flex; gap: 12px; align-items: center; background: #f8f9fb; border: 1px dashed #cfd5df;
  border-radius: 12px; padding: 14px 16px; color: #374151; margin-bottom: 10px; }}
.nodata .ic {{ width: 34px; height: 34px; border-radius: 50%; background: #e8ebf1; display: flex;
  align-items: center; justify-content: center; color: #6b7280; font-weight: 700; flex: none; }}
.nodata b {{ display: block; color: #111827; font-size: 1.05rem; }}
.nodata span {{ font-size: .85rem; color: #6b7280; }}

/* 表格 */
.tbl {{ border: 1px solid #e3e6ec; border-radius: 12px; overflow: hidden; margin: 4px 0 12px; }}
table.ct {{ width: 100%; border-collapse: collapse; font-size: .9rem; background: #fff; margin: 0 !important; border: none !important; }}
table.ct th, table.ct td {{ border-left: none !important; border-right: none !important; border-top: none !important; }}
.tbl p, .tbl div {{ margin: 0; }}
table.ct th {{ background: #f1f3f7; color: #4b5563; font-weight: 600; font-size: .8rem; letter-spacing: .03em;
  text-align: left; padding: 9px 12px; border-bottom: 1px solid #e3e6ec; white-space: nowrap; }}
table.ct td {{ padding: 9px 12px; border-bottom: 1px solid #eef0f4; vertical-align: top; color: #1f2937; }}
table.ct tr:last-child td {{ border-bottom: none; }}
table.ct tr:hover td {{ background: #f8fafc; }}
table.ct td:first-child {{ color: #6b7280; font-variant-numeric: tabular-nums; }}
table.ct td:nth-child(2) {{ font-weight: 600; color: {NAVY}; }}
table.ct .r {{ text-align: right; }}
table.ct td.nw {{ white-space: nowrap; }}
table.ct tr.hl td {{ background: #fff7e0; }}

/* 狀態標籤 */
.foot {{ display: flex; align-items: center; gap: 10px; margin: 2px 0 6px; flex-wrap: wrap; }}
.pill {{ display: inline-flex; align-items: center; gap: 6px; border-radius: 999px; padding: 3px 11px;
  font-size: .8rem; font-weight: 600; }}
.ok {{ background: #e7f5ee; color: #166534; }}
.fix {{ background: #fff4e0; color: #92400e; }}
.bad {{ background: #fdecec; color: #991b1b; }}
.muted {{ color: #6b7280; font-size: .82rem; }}
.notice {{ border-left: 3px solid #d97706; background: #fffbeb; padding: 8px 14px; border-radius: 0 8px 8px 0;
  font-size: .88rem; color: #78350f; margin: 0 0 12px; }}

/* 單門課詳細 */
.course-card {{ border: 1px solid #e3e6ec; border-radius: 12px; padding: 16px 18px; margin-bottom: 12px;
  background: linear-gradient(180deg, #f8f9fc, #fff); }}
.course-h {{ font-size: 1.25rem; font-weight: 700; color: {NAVY}; margin: 0 0 6px; }}
.course-h .muted {{ font-weight: 400; margin-left: 6px; }}
.course-m {{ display: flex; flex-wrap: wrap; gap: 6px; }}
.tag {{ display: inline-block; background: #eef1f6; border-radius: 6px; padding: 2px 9px;
  margin: 0 6px 6px 0; font-size: .82rem; color: #374151; }}
.sec {{ font-size: .8rem; font-weight: 600; color: #6b7280; letter-spacing: .05em; margin: 6px 0 8px; }}
.bar-row {{ display: grid; grid-template-columns: 1fr 140px 48px; align-items: center; gap: 10px;
  padding: 6px 0; border-bottom: 1px solid #f0f2f5; font-size: .9rem; }}
.bar-row.hl {{ background: #fff7e0; border-radius: 6px; padding-left: 6px; font-weight: 600; }}
.bar {{ height: 8px; background: #eef0f4; border-radius: 999px; overflow: hidden; }}
.bar i {{ display: block; height: 100%; background: #24406e; border-radius: 999px; }}
.bar-row .pct {{ text-align: right; font-variant-numeric: tabular-nums; color: #374151; }}
.slot {{ display: flex; gap: 10px; align-items: baseline; padding: 5px 0; font-size: .92rem; }}
.slot b {{ color: {NAVY}; min-width: 2.6em; }}

/* 輸入框與其他 */
[data-testid="stChatInput"] {{ border-radius: 14px; box-shadow: 0 4px 16px rgba(17,24,39,.08); }}
[data-testid="stExpander"] details {{ border: none; }}
[data-testid="stExpander"] summary {{ font-size: .85rem; color: #6b7280; }}
div[data-testid="stForm"] {{ border: 1px solid #d1d5db; border-radius: 10px; padding: 14px 16px 6px; }}
.st-key-lang_pick {{ display: flex; justify-content: flex-end; margin-bottom: -6px; }}
.st-key-lang_pick button {{ font-size: .8rem; }}
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def get_hub(term=terms.DEFAULT):
    # 每個學期一組 MCP Server 子程序（資料庫不同）；預設學期跟以前完全一樣
    return MCPHub(env=terms.env(term))


# ---------- 學期：網址 ?term=115-2 可直接開；之後用右上角的切換鈕 ----------
# 對話、課表、快取都是各學期自己的（課號每學期不同），切換時先收起來，切回來再還原。
TERM_KEYS = ["bot", "history", "my_tt", "tt_cache", "show_all_cache", "sync_result", "pending", "tt-cmp-pick"]
TERMS = terms.available()
if "term" not in st.session_state:
    _q = st.query_params.get("term")
    st.session_state.term = _q if _q in TERMS else terms.DEFAULT
if st.session_state.term not in TERMS:            # 資料檔被拿掉了
    st.session_state.term = terms.DEFAULT
TERM = st.session_state.term
terms.use(TERM)


def switch_term(new):
    stash = st.session_state.setdefault("_term_stash", {})
    stash[TERM] = {k: st.session_state.pop(k) for k in TERM_KEYS if k in st.session_state}
    st.session_state.update(stash.pop(new, {}))
    st.session_state.term = new
    if new == terms.DEFAULT:
        st.query_params.pop("term", None)
    else:
        st.query_params["term"] = new


@st.cache_resource
def get_system1():
    """System 1（naive RAG）只用來做對照；缺索引或憑證時回傳 None。"""
    try:
        sys.path.insert(0, str(ROOT))
        import rag_core
        return rag_core, rag_core.Retriever(db_path=str(ROOT / "courses.db"))
    except Exception:
        return None


hub = get_hub(TERM)
if "bot" not in st.session_state:
    st.session_state.bot = Assistant(hub=hub)
    st.session_state.history = []
bot = st.session_state.bot
stats = hub.read_resource("courses://stats")
TT_MAX = 12

# ---------- 帳號（選用）：登入後課表、問答紀錄存到帳號裡（各學期分開）；沒登入一切照舊 ----------
# 「記住我」：登入 token 放在瀏覽器 cookie，開新分頁或重新整理時用它找回帳號（資料庫只存 token 的雜湊）
AUTH_COOKIE = "fju_auth"
if "user" not in st.session_state:
    st.session_state.user = None
    if not st.session_state.get("_logged_out"):
        try:
            st.session_state.user = auth.session_user(st.context.cookies.get(AUTH_COOKIE))
        except Exception as e:                  # 帳號資料庫壞掉也不能讓查課掛掉
            print(f"[auth] 讀取登入狀態失敗：{e}", flush=True)
elif st.session_state.user:
    # 每次重畫都重新確認：帳號被管理者停用、刪除就登出；被設成／取消管理者馬上生效
    try:
        st.session_state.user = auth.refresh(st.session_state.user)
    except Exception as e:
        print(f"[auth] 重新讀取帳號失敗：{e}", flush=True)
USER = st.session_state.user
IS_ADMIN = bool(USER and USER.get("is_admin"))
ACCT_KEYS = ("my_tt", "history")


def account_sync():
    """登入時：這學期第一次 → 把帳號裡的課表、問答紀錄併進來；之後有變動就存回帳號。"""
    u = st.session_state.get("user")
    if not u:
        return
    try:
        loaded = st.session_state.setdefault("_acct_loaded", set())
        if TERM not in loaded:
            loaded.add(TERM)
            st.session_state.my_tt = auth.merge_ids(auth.load(u["id"], TERM, "my_tt", []),
                                                    st.session_state.get("my_tt", []), TT_MAX)
            st.session_state.history = auth.merge_history(auth.load(u["id"], TERM, "history", []),
                                                          st.session_state.get("history", []))
        saved = st.session_state.setdefault("_acct_saved", {})
        for key in ACCT_KEYS:
            val = st.session_state.get(key, [])
            blob = json.dumps(auth.storable(val) if key == "history" else val, ensure_ascii=False)
            if saved.get((u["id"], TERM, key)) != blob:
                auth.save_raw(u["id"], TERM, key, blob)
                saved[(u["id"], TERM, key)] = blob
    except Exception as e:
        print(f"[auth] 同步帳號資料失敗：{e}", flush=True)


account_sync()       # 上一輪的變動（加課、問答）在這裡存；整頁最後也會再存一次


def page_end():
    """整頁最後：存這一輪的變動；登入／登出後寫入或清掉瀏覽器的「記住我」cookie。"""
    account_sync()
    _ck = st.session_state.pop("_cookie_set", None)
    if _ck is not None:
        _age = auth.SESSION_DAYS * 86400 if _ck else 0
        components.html(f"""<script>
        const p = window.parent;
        const sec = p.location.protocol === 'https:' ? '; Secure' : '';
        p.document.cookie = '{AUTH_COOKIE}={_ck}; path=/; max-age={_age}; SameSite=Lax' + sec;
        </script>""", height=0)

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
    st.markdown(f'<div class="tbl"><table class="ct"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>',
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


# ---------- 背景顏色：淺色／深色（Streamlit 內建選單藏起來了，改由 ⋮ 切換） ----------
DARK = st.session_state.get("theme") == "dark"
if DARK:
    st.markdown("""
<style>
.stApp, [data-testid="stBottom"] > div { background: #0f1525 !important; }
[data-testid="stBottom"] > div { background: linear-gradient(to top, #0f1525 70%, rgba(15,21,37,0)) !important; }
.stApp, .stMarkdown, .stMarkdown p, label, .count, .slot span, .bar-row span { color: #e5e7eb !important; }
.hello, div[class*="st-key-bot-"], .course-card, .tbl, table.ct, table.ct td, .nodata,
[data-testid="stPopoverBody"], [data-testid="stExpander"] details { background: #172036 !important; border-color: #2a3654 !important; }
.hello h4, .course-h, .count b, .slot b, table.ct td:nth-child(2) { color: #c7d5f5 !important; }
.hello, .nodata, .nodata span, .muted, .menu-about, .try, .sec, table.ct td:first-child { color: #a3adc2 !important; }
.nodata b, table.ct td { color: #e5e7eb !important; }
table.ct th { background: #1d2842 !important; color: #a3adc2 !important; border-color: #2a3654 !important; }
table.ct td { border-color: #26314b !important; }
table.ct tr:hover td { background: #1b2640 !important; }
table.ct tr.hl td, .bar-row.hl { background: #3a3218 !important; }
.tag, .nodata .ic { background: #24304d !important; color: #d1d9ea !important; }
.bar { background: #26314b !important; } .bar i { background: #7ea3e6 !important; }
.hello .rule { background: #163a36 !important; color: #8fd5c9 !important; }
.ok { background: #15392a !important; color: #7ddba5 !important; }
.fix { background: #3d2e12 !important; color: #f3c37a !important; }
.bad { background: #3d1a1a !important; color: #f3a1a1 !important; }
.notice { background: #2f2610 !important; color: #f3d9a0 !important; }
.cmp-ok { background: #15392a !important; color: #7ddba5 !important; }
.cmp-bad { background: #3d1a1a !important; color: #f3a1a1 !important; }
[data-testid="stChatInput"], [data-testid="stChatInput"] > div, [data-testid="stChatInput"] textarea,
[data-testid="stBottomBlockContainer"], [data-testid="stBottomBlockContainer"] > div {
  background: #172036 !important; color: #e5e7eb !important; border-color: #2f3b5a !important; }
[data-testid="stBottomBlockContainer"] { background: transparent !important; }
[data-testid="stChatInput"] textarea::placeholder { color: #8b95ab !important; }
table.ct.cmp td:nth-child(2) { color: #e5e7eb !important; }
.st-key-lang_pick button p { color: inherit !important; }
.stButton button, div[class*="st-key-quick-"] button, [data-testid="stPopover"] button, .menu-link,
.st-key-lang_pick button {
  background: #172036 !important; color: #d1d9ea !important; border-color: #2f3b5a !important; }
.st-key-lang_pick button[aria-checked="true"] { background: #2f4a80 !important; color: #ffffff !important; }
[data-testid="stExpander"] summary, [data-testid="stExpander"] p, [data-testid="stExpander"] li { color: #c7cfdf !important; }
a { color: #93b4f0 !important; }
div[role="dialog"] { background: #172036 !important; color: #e5e7eb !important; }
div[data-testid="stLayoutWrapper"]:has(> .st-key-topnav) { background: #0f1525 !important; border-color: #2a3654 !important; }
div[class*="st-key-crows-"] { background: #172036 !important; border-color: #2a3654 !important; }
div[class*="st-key-crow-"] { border-color: #26314b !important; }
div[class*="st-key-crow-"]:hover { background: #1b2640 !important; }
table.ct.tt tbody th { background: #1d2842 !important; }
table.ct.tt td { color: #111827 !important; }
[data-baseweb="select"] > div { background: #172036 !important; color: #e5e7eb !important; border-color: #2f3b5a !important; }
</style>""", unsafe_allow_html=True)

# ---------- 頁首 ----------
_topnav = st.container(key="topnav")       # 往下捲動時固定在畫面上方（CSS 見 .st-key-topnav）
if len(TERMS) > 1:
    _, term_col, find_col, tt_col, lang_col, acct_col, menu_col = _topnav.columns([2, 3, 3, 3, 3, 3, 1],
                                                                                   vertical_alignment="center")
    if "term_pick" in st.session_state and st.session_state.term_pick is None:  # 再點一次已選的會取消選取
        st.session_state.term_pick = TERM
    with term_col:
        _picked_term = st.segmented_control(t(LANG, "term_label"), TERMS, key="term_pick", default=TERM,
                                            label_visibility="collapsed")
    if _picked_term and _picked_term != TERM:
        switch_term(_picked_term)
        st.rerun()
else:
    _, find_col, tt_col, lang_col, acct_col, menu_col = _topnav.columns([3, 3, 3, 3, 3, 1],
                                                                        vertical_alignment="center")
if "lang_pick" in st.session_state and st.session_state.lang_pick is None:  # 再點一次已選的選項會取消選取
    st.session_state.lang_pick = "English" if LANG == "en" else "中文"
with lang_col:
    picked = st.segmented_control("Language", ["中文", "English"], key="lang_pick",
                                  default="English" if LANG == "en" else "中文",
                                  label_visibility="collapsed")
    new_lang = "en" if picked == "English" else "zh" if picked == "中文" else LANG
    if new_lang != LANG:
        st.session_state.lang = new_lang
        if new_lang == "en":                 # 網址跟著改：重新整理後還是同一個語言
            st.query_params["lang"] = "en"
        elif "lang" in st.query_params:
            del st.query_params["lang"]
        st.rerun()
# 自己的 ⋮ 選單：Streamlit 內建選單的文字固定是英文，不能跟著切換，所以隱藏它、改用這個
with menu_col.popover("⋮", use_container_width=False):
    if st.button(t(LANG, "clear"), key="menu-clear", use_container_width=True):
        st.session_state.history = []
        st.session_state.bot.reset()
        st.rerun()
    if st.button(t(LANG, "menu_refresh"), key="menu-refresh", use_container_width=True):
        st.rerun()
    if st.button(t(LANG, "theme_light" if DARK else "theme_dark"), key="menu-theme", use_container_width=True):
        st.session_state.theme = "light" if DARK else "dark"
        st.rerun()
    if IS_ADMIN:                               # 展示模式只有管理者看得到、開得了（12/20 nico）
        _demo_on = st.query_params.get("demo") == "1"
        _lang_q = ("&lang=en" if LANG == "en" else "") + (f"&term={TERM}" if TERM != terms.DEFAULT else "")
        st.markdown(f'<a class="menu-link" href="?{"" if _demo_on else "demo=1"}{_lang_q}" target="_self">'
                    f'{t(LANG, "menu_demo_off" if _demo_on else "menu_demo")}</a>', unsafe_allow_html=True)
    st.markdown("---")
    st.markdown(f'<div class="menu-about"><b>{t(LANG, "menu_about_title")}</b><br>{t(LANG, "menu_about", terms=", ".join(stats["terms"]))}</div>',
                unsafe_allow_html=True)
_tt_n = len(st.session_state.get("my_tt", []))
if tt_col.button(t(LANG, "my_tt_n", n=_tt_n) if _tt_n else t(LANG, "my_tt"), key="tt-open",
                 use_container_width=True):
    st.session_state.tt_open = True
if find_col.button(t(LANG, "find_btn"), key="find-open", use_container_width=True, type="primary"):
    st.session_state.find_open = True


def do_logout():
    for tok in (st.session_state.pop("_auth_token", None), st.context.cookies.get(AUTH_COOKIE)):
        try:
            auth.end_session(tok)
        except Exception:
            pass
    # 共用電腦登出後不要留下這個帳號的課表和問答
    for k in ("_term_stash", "_acct_loaded", "_acct_saved", "my_tt", "tt_cache", "show_all_cache", "tt-cmp-pick"):
        st.session_state.pop(k, None)
    st.session_state.history = []
    st.session_state.bot.reset()
    st.session_state.user = None
    st.session_state._logged_out = True
    st.session_state._cookie_set = ""          # 清掉瀏覽器的 cookie
    for q in ("admin", "demo"):
        st.query_params.pop(q, None)
    st.session_state.auth_toast = t(LANG, "auth_logged_out")
    st.rerun()


if USER:
    with acct_col.popover("👤 " + USER["email"].split("@")[0], use_container_width=True):
        st.markdown(f'<div class="menu-about">{html.escape(t(LANG, "auth_logged_as", email=USER["email"]))}'
                    f'<br>{t(LANG, "auth_saved_note")}</div>', unsafe_allow_html=True)
        if IS_ADMIN and st.button(t(LANG, "admin_open"), key="admin-open", use_container_width=True):
            st.query_params["admin"] = "1"
            st.rerun()
        if st.button(t(LANG, "auth_logout"), key="acct-logout", use_container_width=True):
            do_logout()
elif acct_col.button(t(LANG, "acct_btn"), key="acct-open", use_container_width=True):
    st.session_state.acct_open = True
if st.session_state.get("auth_toast"):
    st.toast(st.session_state.pop("auth_toast"))

st.markdown(f"""
<div class="topbar">
  <div class="brand"><div class="logo">輔</div>
    <div><div class="t">{t(LANG, "title")}</div>
    <div class="sub">{t(LANG, "subtitle")}</div></div></div>
  <div class="chips"><span class="chip">{t(LANG, "chip_term", terms=", ".join(stats["terms"]))}</span>
    <span class="chip">{t(LANG, "chip_n", n=stats["courses"])}</span></div>
</div>""", unsafe_allow_html=True)

# ---------- 展示模式：網址加 ?demo=1 才出現側邊欄（系統資訊、Demo 題組、System 1 對照） ----------
# 學生看到的只有聊天畫面；擺攤時用 http://localhost:8501/?demo=1 開。
# 12/20 起只有管理者能開（nico：使用者看不到展示模式）；一般人加 ?demo=1 沒有作用
DEMO = IS_ADMIN and st.query_params.get("demo") == "1"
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
        s1 = get_system1() if TERM == terms.DEFAULT else None   # System 1 只有 115-1 的索引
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
    fixed = len(tr["attempts"]) > 1 or any(s["step"] in ("fallback", "repair") for s in tr["steps"])
    if not tr["verified"]:
        return f'<span class="pill bad">{t(LANG, "bad")}</span>'
    if fixed:
        return f'<span class="pill fix">{t(LANG, "fixed")}</span>'
    return f'<span class="pill ok">{t(LANG, "ok")}</span>'


def _asked(item, question):
    """評量項目是否就是問題問的那一項（例如問「期中考」就標出「期中考」那一列）。"""
    core = re.sub(r"[（(].*", "", item).strip()
    return len(core) >= 2 and core in question


def id_cell(c):
    """課號連到官方課程大綱（學生可以自己點進去確認）。"""
    return Raw(f'<a class="cid" href="{i18n.outline_url(c["id"], LANG)}" target="_blank" '
               f'title="{html.escape(t(LANG, "official"))}">{c["id"]}</a>')


def course_rows(rows):
    cols = t(LANG, "cols")
    return [dict(zip(cols, [
        id_cell(c), name_cell(c), c.get("teacher"), fmt_credit(c.get("credit")),
        i18n.course_type(c.get("type"), LANG), c.get("dept"), i18n.fmt_schedule(c.get("schedule"), LANG),
    ])) for c in rows], cols


def tt_toggle(cid):
    """列表上的加入／移除課表（按鈕的 on_click：先改課表再重畫，右上角的數字會同步更新）。"""
    ids = tt_ids()
    if cid in ids:
        ids.remove(cid)
        st.toast(t(LANG, "removed_tt", name=i18n.course_name(tt_course(cid), LANG)))
    else:
        tt_add(cid)


ROW_W = [0.95, 2.5, 1.0, 0.55, 0.85, 1.25, 1.65, 1.2]


def course_table(rows, key=None):
    """課程列表。給 key 時每一列最後有「＋ 課表」按鈕，可以直接加入或移除；沒給 key 時畫成一般表格。"""
    if key is None:
        data, cols = course_rows(rows)
        html_table(data, cols, right=(cols[3],), wrap=(cols[1],))
        return
    cols = t(LANG, "cols") + [t(LANG, "tt_col")]
    with st.container(key=f"crows-{key}"):
        with st.container(key=f"crowh-{key}"):
            for col, name in zip(st.columns(ROW_W, vertical_alignment="center"), cols):
                col.markdown(html.escape(name))
        mine = tt_ids()
        for c in rows:
            with st.container(key=f"crow-{key}-{c['id']}"):
                cells = st.columns(ROW_W, vertical_alignment="center")
                vals = [str(id_cell(c)), str(name_cell(c)) if LANG == "en" else
                        f"<b>{html.escape(c.get('name') or '')}</b>",
                        html.escape(c.get("teacher") or "—"), fmt_credit(c.get("credit")),
                        html.escape(i18n.course_type(c.get("type"), LANG) or "—"), html.escape(c.get("dept") or "—"),
                        html.escape(i18n.fmt_schedule(c.get("schedule"), LANG))]
                for cell, v in zip(cells, vals):
                    cell.markdown(v, unsafe_allow_html=True)
                inn = c["id"] in mine
                with cells[-1].container(key=f"tta-{key}-{c['id']}"):
                    st.button(t(LANG, "tt_in_short") if inn else t(LANG, "tt_add_short"),
                              key=f"ttb-{key}-{c['id']}", on_click=tt_toggle, args=(c["id"],),
                              type="secondary" if inn else "primary", use_container_width=True,
                              help=t(LANG, "tt_in_help") if inn else t(LANG, "tt_add_help"))


def name_cell(c):
    """英文模式：官方英文課名，下面小字附中文課名（學生在學校系統看到的是中文）。"""
    if LANG == "en":
        return Raw(f'{html.escape(i18n.course_name(c, "en"))}'
                   f'<br><span class="muted">{html.escape(c.get("name") or "")}</span>')
    return c.get("name")


def render_detail(c, question=""):
    """只有一門課、而且有完整資料時：顯示課程詳細資訊。"""
    zh_sub = (f'<div class="muted" style="margin:-2px 0 6px">{html.escape(c.get("name") or "")}</div>'
              if LANG == "en" else "")
    tags = [c.get("teacher"), t(LANG, "credits_unit", c=fmt_credit(c.get("credit"))),
            i18n.course_type(c.get("type", ""), LANG), c.get("dept"), i18n.course_lang(c.get("language", ""), LANG)]
    st.markdown(f'<div class="course-card"><div class="course-h">{html.escape(i18n.course_name(c, LANG))}'
                f'<span class="muted">{c["id"]}</span>'
                f'<a class="official" href="{i18n.outline_url(c["id"], LANG)}" target="_blank">{t(LANG, "official")} ↗</a>'
                f'</div>{zh_sub}<div class="course-m">'
                + "".join(f'<span class="tag">{html.escape(str(x))}</span>' for x in tags if x)
                + '</div></div>', unsafe_allow_html=True)
    left, right = st.columns([3, 2], gap="large")
    with left:
        st.markdown(f'<div class="sec">{t(LANG, "assess")}</div>', unsafe_allow_html=True)
        if c.get("assessment"):
            rows = "".join(
                f'<div class="bar-row{" hl" if _asked(a["item"], question) else ""}">'
                f'<span>{html.escape(i18n.assess_item(a["item"], LANG))}</span>'
                f'<span class="bar"><i style="width:{min(float(a["percent"] or 0), 100):g}%"></i></span>'
                f'<span class="pct">{float(a["percent"] or 0):g}%</span></div>'
                for a in c["assessment"])
            st.markdown(rows, unsafe_allow_html=True)
        else:
            st.markdown(f'<span class="muted">{t(LANG, "not_listed")}</span>', unsafe_allow_html=True)
    with right:
        st.markdown(f'<div class="sec">{t(LANG, "when_where")}</div>', unsafe_allow_html=True)
        slots = [f'<div class="slot"><b>{i18n.weekday(s["weekday"], LANG)}</b>'
                 f'<span>{html.escape(s["section"])}　{html.escape(s.get("room") or "")}</span></div>'
                 for s in c.get("schedules") or []]
        st.markdown("".join(slots) or html.escape(i18n.fmt_schedule(c.get("schedule"), LANG)),
                    unsafe_allow_html=True)
        if c.get("teaching_methods"):
            st.markdown(f'<div class="sec" style="margin-top:14px">{t(LANG, "methods")}</div>',
                        unsafe_allow_html=True)
            st.markdown("".join(f'<span class="tag">{html.escape(i18n.method(m, LANG))}</span>'
                                for m in c["teaching_methods"]), unsafe_allow_html=True)


# ---------- 我的課表（只在介面，不經過問答流程；資料來自 get_course） ----------
PERIODS = ["D1", "D2", "D3", "D4", "DN", "D5", "D6", "D7", "D8", "E0", "E1", "E2", "E3", "E4"]
# 輔大節次時間（2026-12-11 查自系所公告的課表，學校註明「僅供參考，以開課系統為準」）：
# D1–D8：圖資系 115-1 課表；DN、E0：管理學院 114-1 課表；E1–E4：藝文學程 115-1 課表
PERIOD_TIME = {"D1": "08:10–09:00", "D2": "09:10–10:00", "D3": "10:10–11:00", "D4": "11:10–12:00",
               "DN": "12:40–13:30", "D5": "13:40–14:30", "D6": "14:40–15:30", "D7": "15:40–16:30",
               "D8": "16:40–17:30", "E0": "17:40–18:30", "E1": "18:40–19:30", "E2": "19:35–20:20",
               "E3": "20:30–21:20", "E4": "21:25–22:10"}


def tt_ids():
    return st.session_state.setdefault("my_tt", [])


def tt_course(cid):
    cache = st.session_state.setdefault("tt_cache", {})
    if cid not in cache:
        cache[cid] = hub.call("get_course", {"course_id": int(cid)})
    return cache[cid]


def tt_slots(c):
    out = set()
    for sch in c.get("schedules") or []:
        day = str(sch.get("weekday") or "").strip()
        for sec in (sch.get("section") or "").split(","):
            if day.isdigit() and sec.strip():
                out.add((int(day), sec.strip()))
    return out


def tt_add(cid):
    ids = tt_ids()
    if cid in ids:                                # 重複加入：不加第二次，但要告訴學生
        st.toast(t(LANG, "tt_already", name=i18n.course_name(tt_course(cid), LANG)))
        return
    if len(ids) >= TT_MAX:
        st.toast(t(LANG, "tt_full"))
        return
    ids.append(cid)
    st.toast(t(LANG, "added_tt", name=i18n.course_name(tt_course(cid), LANG)))


def add_controls(rows, k):
    """回答下方的「加入課表」：一門課直接按；多門課先選再按。"""
    rows = [c for c in rows if c.get("id")]
    if not rows:
        return
    if len(rows) == 1:
        cid = rows[0]["id"]
        if cid in tt_ids():
            st.button(t(LANG, "in_tt"), key=f"tt-in-{k}", disabled=True)
        elif st.button(t(LANG, "add_tt"), key=f"tt-add-{k}"):
            tt_add(cid)
            st.rerun()
        return
    labels = {c["id"]: f'{c["id"]}  {i18n.course_name(c, LANG)}｜{c.get("teacher") or ""}｜'
                       f'{i18n.fmt_schedule(c.get("schedule"), LANG)}' for c in rows}
    left, right = st.columns([4, 1], vertical_alignment="bottom")
    pick = left.selectbox(t(LANG, "pick_tt"), list(labels), format_func=labels.get, key=f"tt-pick-{k}",
                          label_visibility="collapsed")
    in_tt = pick in tt_ids()
    if right.button(t(LANG, "in_tt") if in_tt else t(LANG, "add_tt"), key=f"tt-add-{k}", disabled=in_tt,
                    use_container_width=True):
        tt_add(pick)
        st.rerun()


def tt_reopen():
    """課表有變動：整頁重畫（右上角的門數才會更新），並把課表視窗再打開，讓學生可以繼續操作。"""
    st.session_state[st.session_state.get("dlg", "tt") + "_open"] = True   # 從哪個視窗按的就重開哪個
    st.rerun()


# 只篩「沒有」：學生想知道哪些課可以避開期中考、期末考、報告（「報告」含書面、口頭、期末報告）
EXAM_FILTERS = [("lacks", "期中考"), ("lacks", "期末考"), ("lacks", "報告"), ("lacks", "作業")]


def assess_has(c, kw):
    """依官方學習評量清單：有這項 → True；清單裡沒有 → False；沒有評量清單 → None（不知道，不猜）。"""
    items = c.get("assessment") or []
    if not items:
        return None
    return any(kw in (a.get("item") or "") for a in items)


def assess_brief(c):
    items = c.get("assessment") or []
    if not items:
        return t(LANG, "not_listed")
    return "、".join(f'{i18n.assess_item(a["item"], LANG)} {float(a["percent"] or 0):g}%' for a in items)


def tt_search(q, exams=()):
    """課表裡的搜尋：課號、課名或老師，加上考試條件（不經過問答流程，直接查 course-sql）。"""
    q = q.strip()
    if q.isdigit():
        r = hub.call("get_course", {"course_id": int(q)})
        rows = [r] if r.get("found") else []
    elif q:
        found = {}
        for args in ({"name_contains": q}, {"teacher": q}):
            for c in hub.call("filter_courses", {**args, "limit": 100}).get("courses") or []:
                found.setdefault(c["id"], c)
        rows = list(found.values())
    elif exams:
        mode, kw = exams[0]
        rows = hub.call("check_assessment", {"keyword": kw, "mode": mode, "limit": 100}).get("courses") or []
    else:
        return []
    if exams:
        out = []
        for c in rows:
            full = tt_course(c["id"])          # 要看評量清單
            if all(assess_has(full, kw) is (mode == "has") for mode, kw in exams):
                out.append(full)
        rows = out
    return rows[:30]


TT_ROW_W = [0.9, 2.2, 0.9, 0.5, 1.4, 2.6, 0.9]


def tt_row(c, key, removing=False):
    """課表視窗裡的一列：課號、課名、老師、學分、時間、評量，最後是加入或移除按鈕。"""
    full = tt_course(c["id"])
    with st.container(key=f"crow-{key}-{c['id']}"):
        cells = st.columns(TT_ROW_W, vertical_alignment="center")
        vals = [str(id_cell(full)), f"<b>{html.escape(i18n.course_name(full, LANG))}</b>",
                html.escape(full.get("teacher") or "—"), fmt_credit(full.get("credit")),
                html.escape(i18n.fmt_schedule(full.get("schedule"), LANG)),
                f'<span class="muted">{html.escape(assess_brief(full))}</span>']
        for cell, v in zip(cells, vals):
            cell.markdown(v, unsafe_allow_html=True)
        with cells[-1].container(key=f"tta-{key}-{c['id']}"):
            if removing:
                if st.button(t(LANG, "tt_remove"), key=f"tt-rm-{c['id']}", use_container_width=True):
                    tt_ids().remove(c["id"])
                    tt_reopen()
            else:
                inn = c["id"] in tt_ids()
                if st.button(t(LANG, "tt_in_short") if inn else t(LANG, "tt_add_short"), key=f"tt-sa-{c['id']}",
                             type="secondary" if inn else "primary", disabled=inn, use_container_width=True):
                    tt_add(c["id"])
                    tt_reopen()


def tt_header(key):
    with st.container(key=f"crowh-{key}"):
        heads = t(LANG, "tt_list_cols")
        for col, name in zip(st.columns(TT_ROW_W, vertical_alignment="center"), heads):
            col.markdown(html.escape(name))


def tt_search_box():
    """不用先問問題，也能直接搜尋（課號、課名、老師、考試條件）並把課加進課表。"""
    q = st.text_input(t(LANG, "tt_search"), placeholder=t(LANG, "tt_search_ph"), key="tt-q")
    labels = t(LANG, "tt_exam_opts")
    picked = st.pills(t(LANG, "tt_exam"), list(range(len(EXAM_FILTERS))), selection_mode="multi",
                      format_func=lambda i: labels[i], key="tt-exam") or []
    exams = [EXAM_FILTERS[i] for i in picked]
    if not q.strip() and not exams:
        return
    many = list(dict.fromkeys(int(x) for x in re.findall(r"(?<!\d)\d{6}(?!\d)", q)))
    if len(many) >= 2:                         # 一次貼好幾個課號：全部加入
        found = [c for c in (hub.call("get_course", {"course_id": i}) for i in many) if c.get("found")]
        missing = [i for i in many if i not in {c["id"] for c in found}]
        new = [c["id"] for c in found if c["id"] not in tt_ids()]
        already = len(found) - len(new)
        st.markdown(f'<div class="muted">{t(LANG, "tt_bulk_found", n=len(found))}'
                    + (t(LANG, "tt_bulk_already", n=already) if already else "")
                    + (t(LANG, "tt_bulk_missing", ids="、".join(map(str, missing))) if missing else "")
                    + "</div>", unsafe_allow_html=True)
        if new and st.button(t(LANG, "tt_bulk_add", n=len(new)), key="tt-bulk-add", type="primary"):
            for i in new:
                tt_add(i)
            tt_reopen()
        return
    with st.spinner(t(LANG, "thinking")):
        rows = tt_search(q, exams)
    if not rows:
        st.markdown(f'<div class="muted">{t(LANG, "tt_search_none")}</div>', unsafe_allow_html=True)
        return
    st.markdown(f'<div class="muted">{t(LANG, "tt_found", n=len(rows))}'
                + (t(LANG, "tt_exam_note") if exams else "") + "</div>", unsafe_allow_html=True)
    with st.container(key="crows-search", height=min(60 + 52 * len(rows), 380)):
        tt_header("search")
        for c in rows:
            tt_row(c, "search")
    st.markdown("---")


CMP_MAX = 5


def show_find():
    """「搜尋課程」視窗：不用問問題，直接用課名、老師、課號和「沒有期中考／期末考／報告」找課，每列可加入課表。"""
    st.session_state.dlg = "find"
    tt_search_box()
    n = len(tt_ids())
    if n:
        st.markdown(f'<div class="muted">{t(LANG, "find_tt_n", n=n)}</div>', unsafe_allow_html=True)


def show_timetable():
    st.session_state.dlg = "tt"
    tt_search_box()
    ids = tt_ids()
    if not ids:                                # 空的也先畫出整張課表，學生知道加進來會長什麼樣子
        st.markdown(f'<div class="muted">{t(LANG, "tt_empty")}</div>', unsafe_allow_html=True)
        head = f'<th class="muted">{t(LANG, "tt_corner")}</th>' + "".join(f"<th>{d}</th>" for d in t(LANG, "tt_days")[:5])
        body = "".join(f'<tr><th>{p}<div class="tt-time">{PERIOD_TIME[p]}</div></th>' + "<td></td>" * 5 + "</tr>"
                       for p in PERIODS)
        st.markdown(f'<div class="tbl"><table class="ct tt"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>',
                    unsafe_allow_html=True)
        return
    cs = [tt_course(i) for i in ids]
    names = {c["id"]: i18n.course_name(c, LANG) for c in cs}
    grid = {}
    for c in cs:
        for slot in tt_slots(c):
            grid.setdefault(slot, []).append(c["id"])
    clashes = {slot: who for slot, who in grid.items() if len(who) > 1}
    # 一般課表的樣子：星期一到五（有週六、日的課才加），節次 D1–E4 全部列出，每一節標時間
    days = list(range(1, 8 if any(d == 7 for d, _ in grid) else 7 if any(d == 6 for d, _ in grid) else 6))
    rows = PERIODS
    palette = ["#dbe7fb", "#dff3ea", "#fdecd8", "#efe2f8", "#fbe0e6", "#e2f1f6", "#f3f0d6", "#e6e8ec"]
    color = {cid: palette[i % len(palette)] for i, cid in enumerate(ids)}
    head = f'<th class="muted">{t(LANG, "tt_corner")}</th>' + "".join(f"<th>{t(LANG, 'tt_days')[d - 1]}</th>" for d in days)
    body = ""
    for p in rows:
        cells = ""
        for d in days:
            who = grid.get((d, p), [])
            if len(who) > 1:
                cells += ('<td class="tt-clash">' + "<br>".join(html.escape(names[w]) for w in who) + "</td>")
            elif who:
                cells += f'<td style="background:{color[who[0]]}">{html.escape(names[who[0]])}</td>'
            else:
                cells += "<td></td>"
        body += (f'<tr{" class=tt-noon" if p == "DN" else ""}><th>{p}'
                 f'<div class="tt-time">{PERIOD_TIME[p]}</div></th>{cells}</tr>')
    credits = sum(float(c.get("credit") or 0) for c in cs)
    st.markdown(f'<div class="count">{t(LANG, "tt_total", n=len(cs), c=fmt_credit(credits))}</div>',
                unsafe_allow_html=True)
    if clashes:
        by_pair = {}
        for (d, p), who in sorted(clashes.items()):
            by_pair.setdefault(tuple(who), []).append((d, p))
        for who, slots in by_pair.items():
            when = "、".join(f"{t(LANG, 'tt_days')[d - 1]} {p}" for d, p in slots)
            st.markdown(f'<div class="cmp-banner cmp-bad">✕ {html.escape(t(LANG, "tt_clash", when=when, names="、".join(names[w] for w in who)))}</div>',
                        unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="cmp-banner cmp-ok">✓ {t(LANG, "tt_ok")}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="tbl"><table class="ct tt"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>',
                unsafe_allow_html=True)
    st.markdown(f'<div class="sec" style="margin-top:6px">{t(LANG, "tt_list")}</div>', unsafe_allow_html=True)
    with st.container(key="crows-mine"):
        tt_header("mine")
        for c in cs:
            tt_row(c, "mine", removing=True)
    picked = ids
    if len(ids) > 2:
        # 自己選要比較哪幾門（比較表最多 5 欄，與 compare_courses 工具的上限一致）
        prev = [i for i in st.session_state.get("tt-cmp-pick", []) if i in ids]
        st.session_state["tt-cmp-pick"] = prev or ids[:CMP_MAX]
        picked = st.multiselect(t(LANG, "tt_pick_cmp", n=CMP_MAX), ids, key="tt-cmp-pick",
                                max_selections=CMP_MAX, format_func=lambda i: f"{i} {names[i]}")
    x, y = st.columns(2)
    if len(ids) >= 2 and x.button(t(LANG, "tt_compare"), key="tt-compare", use_container_width=True, type="primary",
                                  disabled=len(picked) < 2):
        st.session_state.pending = [{"q": "比較 " + " 和 ".join(str(i) for i in picked[:CMP_MAX])}]
        st.session_state.scroll_to_new = True       # 回答出來後自動捲到那裡
        st.rerun()
    if y.button(t(LANG, "tt_clear"), key="tt-clear", use_container_width=True):
        ids.clear()
        tt_reopen()
    st.markdown(f'<div class="coverage">{t(LANG, "tt_note")}</div>', unsafe_allow_html=True)


# ---------- 登入／註冊／忘記密碼（視窗） ----------
AUTH_TABS = ["login", "signup", "forgot"]


def auth_go(mode, note=None):
    """換到另一個步驟（只重畫視窗）。"""
    st.session_state.auth_mode = mode
    st.session_state.pop("auth_tab", None)       # 讓上方分頁跟著換
    if note:
        st.session_state.auth_note = note
    st.rerun(scope="fragment")


def auth_done(u, remember, toast):
    st.session_state.user = u
    st.session_state.pop("_logged_out", None)
    st.session_state._acct_loaded = set()         # 每個學期第一次進去時，把帳號裡的課表和問答併進來
    if remember:
        tok = auth.new_session(u["id"])
        st.session_state._auth_token = tok
        st.session_state._cookie_set = tok
    for k in ("auth_mode", "auth_tab", "auth_email", "auth_note"):
        st.session_state.pop(k, None)
    st.session_state.auth_toast = toast
    st.rerun()


def auth_err(e):
    code = getattr(e, "code", None)
    if code in (auth.NO_USER, auth.BAD_PW) and st.session_state.get("auth_mode", "login") == "login":
        code = "login"                            # 登入失敗不透露是哪一個錯（帳號存不存在）
    st.error(t(LANG, f"auth_err_{code}") if code else t(LANG, "auth_err_server"))
    if not code:
        print(f"[auth] {e!r}", flush=True)


def show_auth():
    mode = st.session_state.get("auth_mode", "login")
    note = st.session_state.pop("auth_note", None)
    if mode in AUTH_TABS:
        st.markdown(f'<div class="coverage">{t(LANG, "auth_intro")}</div>', unsafe_allow_html=True)
        pick = st.segmented_control("mode", AUTH_TABS, default=mode, key="auth_tab",
                                    format_func=lambda m: t(LANG, f"auth_tab_{m}"), label_visibility="collapsed")
        if pick and pick != mode:
            auth_go(pick)
    if note:
        st.info(note)
    email = st.session_state.get("auth_email", "")
    try:
        if mode == "login":
            with st.form("auth-login"):
                em = st.text_input(t(LANG, "auth_email"), value=email, autocomplete="email")
                pw = st.text_input(t(LANG, "auth_pw"), type="password", autocomplete="current-password")
                remember = st.checkbox(t(LANG, "auth_remember"), value=True)
                if st.form_submit_button(t(LANG, "auth_login_btn"), type="primary", use_container_width=True):
                    try:
                        auth_done(auth.login(em, pw), remember, t(LANG, "auth_welcome", email=auth.norm_email(em)))
                    except auth.AuthError as e:
                        if e.code != auth.UNVERIFIED:
                            raise
                        st.session_state.auth_email = auth.norm_email(em)
                        auth_go("verify", t(LANG, "auth_unverified_note"))
        elif mode == "signup":
            with st.form("auth-signup"):
                em = st.text_input(t(LANG, "auth_email"), value=email, autocomplete="email")
                pw = st.text_input(t(LANG, "auth_pw"), type="password", autocomplete="new-password")
                pw2 = st.text_input(t(LANG, "auth_pw2"), type="password", autocomplete="new-password")
                if st.form_submit_button(t(LANG, "auth_signup_btn"), type="primary", use_container_width=True):
                    if pw != pw2:
                        st.error(t(LANG, "auth_pw_mismatch"))
                    else:
                        auth.register(em, pw)
                        st.session_state.auth_email = auth.norm_email(em)
                        auth_go("verify", t(LANG, "auth_sent", email=auth.norm_email(em)))
        elif mode == "verify":
            if not auth.mail_configured():
                st.caption(t(LANG, "auth_no_mail"))
            with st.form("auth-verify"):
                st.text_input(t(LANG, "auth_email"), value=email, disabled=True)
                code = st.text_input(t(LANG, "auth_code"), max_chars=6)
                if st.form_submit_button(t(LANG, "auth_verify_btn"), type="primary", use_container_width=True):
                    auth_done(auth.verify(email, code), True, t(LANG, "auth_welcome", email=email))
            a, b = st.columns(2)
            if a.button(t(LANG, "auth_resend"), key="auth-resend", use_container_width=True):
                auth.resend_verify(email)
                st.success(t(LANG, "auth_resent"))
            if b.button(t(LANG, "auth_back"), key="auth-back", use_container_width=True):
                auth_go("login")
        elif mode == "forgot":
            with st.form("auth-forgot"):
                em = st.text_input(t(LANG, "auth_email"), value=email, autocomplete="email")
                if st.form_submit_button(t(LANG, "auth_forgot_btn"), type="primary", use_container_width=True):
                    auth.request_reset(em)
                    st.session_state.auth_email = auth.norm_email(em)
                    auth_go("reset", t(LANG, "auth_reset_sent", email=auth.norm_email(em)))
        elif mode == "reset":
            if not auth.mail_configured():
                st.caption(t(LANG, "auth_no_mail"))
            with st.form("auth-reset"):
                st.text_input(t(LANG, "auth_email"), value=email, disabled=True)
                code = st.text_input(t(LANG, "auth_code"), max_chars=6)
                pw = st.text_input(t(LANG, "auth_new_pw"), type="password", autocomplete="new-password")
                pw2 = st.text_input(t(LANG, "auth_pw2"), type="password", autocomplete="new-password")
                if st.form_submit_button(t(LANG, "auth_reset_btn"), type="primary", use_container_width=True):
                    if pw != pw2:
                        st.error(t(LANG, "auth_pw_mismatch"))
                    else:
                        auth_done(auth.reset_password(email, code, pw), True, t(LANG, "auth_reset_done"))
            if st.button(t(LANG, "auth_back"), key="auth-back2"):
                auth_go("forgot")
    except auth.AuthError as e:
        auth_err(e)
    except Exception as e:                       # 資料庫出問題：顯示訊息，不讓頁面掛掉（st.rerun 不是 Exception，不會被吃掉）
        auth_err(e)


timetable_dialog = st.dialog(t(LANG, "my_tt"), width="large")(show_timetable)
find_dialog = st.dialog(t(LANG, "find_title"), width="large")(show_find)
auth_dialog = st.dialog(t(LANG, "acct_title"))(show_auth)
if st.session_state.pop("tt_open", False):
    timetable_dialog()
elif st.session_state.pop("find_open", False):
    find_dialog()
elif st.session_state.pop("acct_open", False):
    auth_dialog()


# ---------- 管理者頁面（?admin=1，只有管理者進得來；12/20 nico） ----------
# 管理者：.env 的 ADMIN_EMAILS 指定，或被其他管理者設定。一般人加 ?admin=1 會直接回到查課畫面。
def _admin_time(ts):
    if not ts:
        return t(LANG, "admin_never")
    from datetime import datetime
    from zoneinfo import ZoneInfo
    return datetime.fromtimestamp(ts, ZoneInfo("Asia/Taipei")).strftime("%Y-%m-%d %H:%M")


def admin_act(fn, uid, *args, done):
    try:
        fn(USER["id"], uid, *args)
        st.session_state.auth_toast = t(LANG, "admin_done", what=done)
    except auth.AuthError as e:
        st.session_state.auth_toast = t(LANG, f"auth_err_{e.code}")
    except Exception as e:
        print(f"[auth] 管理者操作失敗：{e!r}", flush=True)
        st.session_state.auth_toast = t(LANG, "auth_err_server")
    st.rerun()


def show_admin():
    head, back = st.columns([5, 1], vertical_alignment="center")
    head.markdown(f"### 🛠 {t(LANG, 'admin_title')}")
    if back.button(t(LANG, "admin_back"), key="admin-back", use_container_width=True):
        st.query_params.pop("admin", None)
        st.rerun()
    # 展示模式：開了就離開管理者頁面、回到查課畫面（左側出現展示用側邊欄）
    _lang_q = ("&lang=en" if LANG == "en" else "") + (f"&term={TERM}" if TERM != terms.DEFAULT else "")
    _demo_on = st.query_params.get("demo") == "1"
    st.markdown(f'<div class="coverage">{t(LANG, "admin_demo_note")}</div>'
                f'<a class="menu-link" href="?{"" if _demo_on else "demo=1"}{_lang_q}" target="_self">'
                f'{t(LANG, "menu_demo_off" if _demo_on else "menu_demo")}</a>', unsafe_allow_html=True)
    st.markdown("---")
    try:
        users = auth.list_users(USER["id"])
    except auth.AuthError as e:
        st.error(t(LANG, f"auth_err_{e.code}"))
        return
    m = st.columns(4)
    m[0].metric(t(LANG, "admin_m_total"), len(users))
    m[1].metric(t(LANG, "admin_m_verified"), sum(u["verified"] for u in users))
    m[2].metric(t(LANG, "admin_m_admins"), sum(u["is_admin"] for u in users))
    m[3].metric(t(LANG, "admin_m_disabled"), sum(u["disabled"] for u in users))
    q = st.text_input(t(LANG, "admin_search"), key="admin-q").strip().lower()
    shown = [u for u in users if q in u["email"]]
    if not shown:
        st.info(t(LANG, "admin_none"))
        return
    W = [3.2, 1.6, 1.6, 1.6, 1.0]
    for col, key in zip(st.columns(W), ("admin_col_email", "admin_col_created", "admin_col_last",
                                        "admin_col_status", "admin_col_action")):
        col.markdown(f"**{t(LANG, key)}**")
    for u in shown:
        me = u["id"] == USER["id"]
        c = st.columns(W, vertical_alignment="center")
        badges = ([t(LANG, "admin_badge_me")] if me else []) + \
                 ([t(LANG, "admin_badge_env") if u["env_admin"] else t(LANG, "admin_badge_admin")] if u["is_admin"] else [])
        c[0].markdown(html.escape(u["email"]) + "".join(f' <span class="tag">{b}</span>' for b in badges)
                      + (f'<br><span class="muted">{t(LANG, "admin_terms", terms=", ".join(u["terms"]))}</span>'
                         if u["terms"] else ""), unsafe_allow_html=True)
        c[1].markdown(_admin_time(u["created"]))
        c[2].markdown(_admin_time(u["last_login"]))
        status = ("admin_st_disabled" if u["disabled"] else "admin_st_active" if u["verified"] else "admin_st_unverified")
        c[3].markdown(t(LANG, status) + (f'<br><span class="muted">{t(LANG, "admin_sessions", n=u["n_sessions"])}</span>'
                                         if u["n_sessions"] else ""), unsafe_allow_html=True)
        if me:
            c[4].markdown(f'<span class="muted">—</span>', unsafe_allow_html=True)
            continue
        with c[4].popover(t(LANG, "admin_act"), use_container_width=True):
            k = u["id"]
            if u["disabled"]:
                if st.button(t(LANG, "admin_enable"), key=f"adm-en-{k}", use_container_width=True):
                    admin_act(auth.set_disabled, k, False, done=t(LANG, "admin_enable"))
            elif not u["env_admin"] and st.button(t(LANG, "admin_disable"), key=f"adm-dis-{k}", use_container_width=True):
                admin_act(auth.set_disabled, k, True, done=t(LANG, "admin_disable"))
            if not u["is_admin"]:
                if u["verified"] and st.button(t(LANG, "admin_make"), key=f"adm-mk-{k}", use_container_width=True):
                    admin_act(auth.set_admin, k, True, done=t(LANG, "admin_make"))
            elif not u["env_admin"] and st.button(t(LANG, "admin_unmake"), key=f"adm-um-{k}", use_container_width=True):
                admin_act(auth.set_admin, k, False, done=t(LANG, "admin_unmake"))
            if u["n_sessions"] and st.button(t(LANG, "admin_logout_all"), key=f"adm-lo-{k}", use_container_width=True):
                admin_act(auth.end_all_sessions, k, done=t(LANG, "admin_logout_all"))
            if u["env_admin"]:
                st.caption(t(LANG, "admin_env_note"))
            else:
                st.markdown("---")
                sure = st.checkbox(t(LANG, "admin_delete_confirm"), key=f"adm-sure-{k}")
                if st.button(t(LANG, "admin_delete"), key=f"adm-del-{k}", disabled=not sure,
                             type="primary", use_container_width=True):
                    admin_act(auth.delete_user, k, done=t(LANG, "admin_delete"))
    st.markdown(f'<div class="coverage">{t(LANG, "admin_note")}</div>', unsafe_allow_html=True)


if st.query_params.get("admin") == "1":
    if IS_ADMIN:
        show_admin()
        page_end()
        st.stop()
    st.query_params.pop("admin", None)          # 不是管理者：當作沒加這個參數


def render_result(tr, courses, k=0):
    summary, ids = split_answer(tr["answer"])
    if tr["injection"] and summary.startswith("（"):
        first, _, summary = summary.partition("\n")
        notice = i18n.INJECTION_NOTE["en"] if LANG == "en" else first.strip("（）")
        st.markdown(f'<div class="notice">{html.escape(notice)}</div>', unsafe_allow_html=True)
    shown = [courses[i] for i in ids if i in courses]
    no_data = summary.startswith("查無資料") and not shown
    if LANG == "en" and tr["verified"]:
        summary = i18n.en_summary(tr, shown)

    cmp = next((ev["result"] for ev in tr.get("evidence") or []
                if ev["tool"] == "compare_courses" and not ev["result"].get("error")), None)
    if cmp is not None and tr["verified"]:
        render_compare(cmp)
        summary, shown, no_data = "", [], False
    elif not tr.get("evidence") and tr["answer"].startswith("請告訴我要比較"):
        summary = t(LANG, "cmp_ask")
    if no_data:
        st.markdown(f'<div class="nodata"><div class="ic">∅</div><div><b>{t(LANG, "nodata_title")}</b>'
                    f'<span>{t(LANG, "nodata_body")}</span>'
                    f'<div class="coverage">{coverage_note()}</div></div></div>', unsafe_allow_html=True)
    elif summary:
        st.markdown(f'<div class="count">{html.escape(summary).replace(chr(10), "<br>")}</div>',
                    unsafe_allow_html=True)
    in_rows = tr["verified"] and len(shown) > 1          # 列表每一列都有加入按鈕
    if len(shown) == 1 and shown[0].get("found"):
        render_detail(shown[0], tr["question"])
    elif shown:
        course_table(shown, key=k if in_rows else None)
        render_show_all(tr, len(shown), k if in_rows else None)
    if tr["verified"] and not in_rows:
        add_controls(shown or [c for c in (cmp or {}).get("courses") or []]
                     + [o for a in (cmp or {}).get("ambiguous") or [] for o in a.get("options") or []], k)
    if tr.get("llm_error"):
        st.markdown(f'<div class="notice">{html.escape(t(LANG, "llm_down", err=i18n.llm_error(str(tr["llm_error"]), LANG)))}</div>',
                    unsafe_allow_html=True)
    st.markdown(f'<div class="foot">{status_line(tr)}<span class="muted">{t(LANG, "seconds", s=tr["latency_s"])}</span></div>',
                unsafe_allow_html=True)


def coverage_note():
    return t(LANG, "coverage", n=stats["courses"], terms=", ".join(stats["terms"]), url=i18n.OUTLINE_HOME)


SHOW_ALL_TOOLS = {"filter_courses", "check_assessment", "list_sections"}


def render_show_all(tr, n_shown, k=None):
    """回答只列出前 10 門時，可以展開看完整清單（同一個 MCP 工具、同樣的條件，只是放寬筆數上限）。"""
    ev = next((e for e in tr.get("evidence") or [] if e["tool"] in SHOW_ALL_TOOLS and not e["result"].get("error")),
              None)
    if not ev or (ev["result"].get("count") or 0) <= n_shown:
        return
    n = ev["result"]["count"]
    k_row, k = k, min(n, 100)
    label = t(LANG, "show_all", n=n) if n <= 100 else t(LANG, "show_first", k=k, n=n)
    with st.expander(label):
        key = json.dumps([ev["tool"], ev["args"]], ensure_ascii=False, sort_keys=True)
        cache = st.session_state.setdefault("show_all_cache", {})
        if key not in cache:
            res = hub.call(ev["tool"], {**ev["args"], "limit": k} if ev["tool"] != "list_sections" else ev["args"])
            cache[key] = res.get("courses") or res.get("sections") or []
        course_table(cache[key][:k], key=None if k_row is None else f"all{k_row}")


def _when(slots):
    return "、".join(f"{i18n.weekday(s['weekday'], LANG)} {','.join(s['sections'])}" for s in slots)


def render_compare(r):
    """比較／衝堂：衝堂結果放最上面，課程並排比較。所有內容都來自 compare_courses 的結果。"""
    for a in r.get("ambiguous") or []:
        st.markdown(f'<div class="count">{html.escape(t(LANG, "cmp_pick", ref=a["ref"], n=a["count"]))}</div>',
                    unsafe_allow_html=True)
        course_table(a["options"])
    for x in r.get("not_found") or []:
        st.markdown(f'<div class="notice">{html.escape(t(LANG, "cmp_missing", ref=x))}</div>', unsafe_allow_html=True)
    if r.get("not_found") and not r.get("courses") and not r.get("ambiguous"):
        st.markdown(f'<div class="coverage">{coverage_note()}</div>', unsafe_allow_html=True)
    cs = r.get("courses") or []
    if len(cs) == 1:
        st.markdown(f'<div class="count">{t(LANG, "cmp_one")}</div>', unsafe_allow_html=True)
        course_table(cs)
        return
    if len(cs) < 2:
        return
    names = {c["id"]: i18n.course_name(c, LANG) for c in cs}
    if r.get("conflicts"):
        msg = "<br>".join(html.escape(t(LANG, "cmp_clash", a=f"{names[cf['a']]} ({cf['a']})",
                                         b=f"{names[cf['b']]} ({cf['b']})", when=_when(cf["slots"])))
                          for cf in r["conflicts"])
        st.markdown(f'<div class="cmp-banner cmp-bad">✕ {msg}</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="cmp-banner cmp-ok">✓ {t(LANG, "cmp_ok")}</div>', unsafe_allow_html=True)
    rows_lbl = t(LANG, "cmp_rows")

    def when(c):
        return "<br>".join(f"{i18n.weekday(s['weekday'], LANG)} {html.escape(s['section'])} {html.escape(s.get('room') or '')}"
                           for s in c.get("schedules") or [] if str(s.get("weekday", "")).strip()) or "—"

    def assess(c):
        return "<br>".join(f"{html.escape(i18n.assess_item(a['item'], LANG))} {float(a['percent'] or 0):g}%"
                           for a in c.get("assessment") or []) or html.escape(t(LANG, "not_listed"))
    head = "<th></th>" + "".join(
        f'<th><a class="cid" href="{i18n.outline_url(c["id"], LANG)}" target="_blank">{html.escape(names[c["id"]])}</a>'
        f'<br><span class="muted">{c["id"]}</span></th>' for c in cs)
    values = [
        [html.escape(c.get("teacher") or "—") for c in cs],
        [fmt_credit(c.get("credit")) for c in cs],
        [html.escape(i18n.course_type(c.get("type") or "", LANG)) for c in cs],
        [html.escape(c.get("dept") or "—") for c in cs],
        [when(c) for c in cs],
        [html.escape(i18n.course_lang(c.get("language") or "", LANG) or "—") for c in cs],
        [assess(c) for c in cs],
    ]
    body = "".join(f"<tr><td>{html.escape(lbl)}</td>" + "".join(f"<td>{v}</td>" for v in vals) + "</tr>"
                   for lbl, vals in zip(rows_lbl, values))
    st.markdown(f'<div class="tbl"><table class="ct cmp"><thead><tr>{head}</tr></thead><tbody>{body}</tbody>'
                f'</table></div><div class="coverage">{html.escape(t(LANG, "cmp_basis"))}</div>',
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
            elif s["step"] == "repair":
                st.markdown(f"{head}{colon}{i18n.note(s['note'], LANG)}")
                for d in s.get("dropped") or []:
                    st.markdown(f"    - ~~{d}~~")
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
    st.markdown(f'<div class="me"><div class="bubble">{html.escape(text).replace(chr(10), "<br>")}</div></div>',
                unsafe_allow_html=True)


def shown_question(turn):
    """示範問題在英文模式顯示英文；自己打的問題照原樣顯示（英文問題顯示原文）。"""
    if LANG == "en" and turn.get("q_en"):
        return turn["q_en"]
    return turn["trace"].get("question_original") or turn["trace"]["question"]


@st.cache_data(show_spinner=False)
def all_teachers(_hub_id):
    return hub.read_resource("courses://catalog")["teachers"]


def import_add(ids):
    for cid in ids:
        tt_add(cid)


def render_import(turn, i):
    """聊天室貼上課程清單：逐行列出對到哪門課。對到一門可直接加入；好幾班請學生選；對不到就說查無資料。"""
    rows = turn["import"]
    one = [r for r in rows if r["status"] == "one"]
    many = [r for r in rows if r["status"] == "many"]
    none = [r for r in rows if r["status"] == "none"]
    mine = tt_ids()
    st.markdown(f'<div class="count">{html.escape(t(LANG, "imp_summary", n=len(rows), one=len(one), many=len(many), none=len(none)))}</div>',
                unsafe_allow_html=True)
    new = [c["id"] for r in one for c in r["courses"] if c["id"] not in mine]
    already = sum(1 for r in one for c in r["courses"] if c["id"] in mine)
    if already:
        st.markdown(f'<div class="muted">{t(LANG, "tt_bulk_already", n=already)}</div>', unsafe_allow_html=True)
    if new:
        st.button(t(LANG, "imp_add_all", n=len(new)), key=f"imp-all-{i}", type="primary",
                  on_click=import_add, args=(new,))
    for j, r in enumerate(rows):
        with st.container(key=f"imp-{i}-{j}"):
            left, mid, right = st.columns([2.2, 4, 1.2], vertical_alignment="center")
            left.markdown(f'<span class="muted">{html.escape(r["line"])}</span>', unsafe_allow_html=True)
            if r["status"] == "none":
                mid.markdown(f'<b>{t(LANG, "tt_search_none")}</b>', unsafe_allow_html=True)
                continue
            cs = r["courses"]
            label = {c["id"]: f'{c["id"]} {i18n.course_name(c, LANG)}｜{c.get("teacher") or ""}｜{c.get("dept") or ""}｜'
                              f'{fmt_credit(c.get("credit"))} {t(LANG, "credits_unit", c="").strip()}｜'
                              f'{i18n.fmt_schedule(c.get("schedule"), LANG)}' for c in cs}
            if len(cs) == 1:
                pick = cs[0]["id"]
                mid.markdown(f'{id_cell(cs[0])} {html.escape(label[pick].split(" ", 1)[1])}', unsafe_allow_html=True)
            else:
                pick = mid.selectbox(t(LANG, "imp_pick", n=len(cs)), list(label), format_func=label.get,
                                     key=f"imp-pick-{i}-{j}", index=None, placeholder=t(LANG, "imp_pick", n=len(cs)),
                                     label_visibility="collapsed")
            inn = pick in mine
            right.button(t(LANG, "tt_in_short") if inn else t(LANG, "tt_add_short"), key=f"imp-add-{i}-{j}",
                         disabled=inn or pick is None, type="secondary" if inn else "primary",
                         on_click=import_add, args=([pick],), use_container_width=True)
    st.markdown(f'<div class="coverage">{t(LANG, "imp_note")}</div>', unsafe_allow_html=True)


def render_turn(turn, i, show_question=True):
    if turn.get("import") is not None:
        if show_question:
            bubble(turn["q"])
        with st.container(key=f"bot-{i}"):
            render_import(turn, i)
        return
    tr = turn["trace"]
    courses = verifier.index_evidence(tr.get("evidence") or [])["courses"]
    if show_question:
        bubble(shown_question(turn))
    if tr.get("question_original"):
        st.markdown(f'<div class="asked-as">{html.escape(t(LANG, "asked_as", q=tr["question"]))}</div>',
                    unsafe_allow_html=True)
    with st.container(key=f"bot-{i}"):
        if turn.get("system1"):
            a, b = st.columns(2)
            with a:
                st.markdown("**System 2**")
                render_result(tr, courses, i)
            with b:
                st.markdown(f"**{t(LANG, 's1_title')}**")
                st.markdown(turn["system1"].replace("\n", "  \n"))
                st.markdown(f'<span class="bad">{t(LANG, "s1_unchecked")}</span>', unsafe_allow_html=True)
        else:
            render_result(tr, courses, i)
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

typed = st.chat_input(t(LANG, "placeholder"))
if not st.session_state.history and not st.session_state.get("pending") and not (typed and typed.strip()):
    st.markdown(f'<div class="hello"><h4>{t(LANG, "hello_title")}</h4>{t(LANG, "hello")}'
                f'<br><span class="rule">{t(LANG, "hello_rule")}</span></div>'
                f'<div class="try">{t(LANG, "try")}</div>', unsafe_allow_html=True)
    for col, (zh_label, en_label, q) in zip(st.columns(len(i18n.QUICK)), i18n.QUICK):
        if col.button(en_label if LANG == "en" else zh_label, key=f"quick-{zh_label}", use_container_width=True):
            st.session_state.pending = [{"q": q, "en": en_label}]
            st.rerun()

queue = [{"q": typed}] if typed and typed.strip() else st.session_state.pop("pending", [])
for item in queue:
    question = item["q"]
    i = len(st.session_state.history)
    bubble(item["en"] if LANG == "en" and item.get("en") else question)
    if tt_import.looks_like_list(question):
        # 貼上課程清單／「幫我把 … 加入課表」：直接用 MCP 工具逐行比對，不經過 LLM，也不改變問答的上下文
        with st.spinner(t(LANG, "thinking")):
            turn = {"import": tt_import.import_courses(question, hub.call, all_teachers(id(hub))), "q": question}
        st.session_state.history.append(turn)
        render_turn(turn, i, show_question=False)
        continue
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
    if st.session_state.pop("scroll_to_new", False):
        # 從「我的課表」按「比較這幾門」：視窗關掉後，捲到聊天裡的比較結果
        components.html(
            f"""<script>
            // 等聊天區自己捲到底之後再捲回比較結果的開頭（留出上方固定導覽列的高度）
            setTimeout(() => {{
              const doc = window.parent.document;
              const el = doc.querySelector('.st-key-bot-{i}');
              const q = el && el.previousElementSibling;
              const target = (q && q.querySelector('.me')) ? q : el;
              if (target) {{ target.style.scrollMarginTop = '80px';
                             target.scrollIntoView({{behavior: 'smooth', block: 'start'}}); }}
            }}, 700);
            </script>""", height=0)

page_end()

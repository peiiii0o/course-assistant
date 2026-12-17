"""
fju_sync_full.py：把整學期「全校」課程同步進資料庫（可中斷、可續抓）

為什麼另外寫一支？期中的 courses.db 是用關鍵字（程式、資料…）抓的 479 門，
所以「查無資料」有時只代表「不在我們抓的範圍」。這支把全校課程抓進來。

步驟（在專案根目錄，用自己電腦的終端機跑；需要能連到 outline.fju.edu.tw）：
    python fju_sync_full.py count          # 1. 試探：全校共幾門、要幾頁（只發 1 次請求）
    python fju_sync_full.py list           # 2. 抓全校課程清單（每頁 50 門，幾分鐘）
    python fju_sync_full.py outlines       # 3. 抓大綱（每門約 5 次請求、間隔 1 秒；可 Ctrl+C，下次自動續抓）
         --hours 8                         #    最多跑 8 小時就停（適合睡前開著跑）
    python fju_sync_full.py status         # 看進度：清單幾門、大綱完成幾門、預估還要多久
    python fju_sync_full.py promote        # 4. 檢查完整度，通過後取代 courses.db（舊的自動備份）
    python rag_core.py build --incremental # 5. 補建向量索引（額度用完會自動停，隔天再跑會續建）

檔案
    data/full/courses_full.db   同步中的資料庫（只有整理後的資料表）
    data/full/outline_raw.db    每支 API 的原始 JSON（很大，不上傳 GitHub）
    data/courses_backup_<時間>.db  promote 前的 courses.db 備份
其他學期加 --hy --ht（例如 --hy 115 --ht 2），會改用 data/full_115-2/，promote 寫到
data/courses_115-2.db，完全不碰 115-1 的 courses.db 和 data/full/。
已經抓過的 479 門課，原始 JSON 直接從 courses.db 複製，不重抓（加 --refetch-old 才重抓）。
"""

import argparse
import json
import shutil
import sqlite3
import sys
import time
from datetime import datetime
from pathlib import Path

import requests

try:
    # 學校網站的憑證少送中繼憑證，certifi 驗不過；truststore 改用系統（macOS 鑰匙圈）驗證。沒裝就照舊。
    import truststore
    truststore.inject_into_ssl()
except ImportError:
    pass

import fju_list_scraper as lister
import fju_outline_fetcher as fetcher

ROOT = Path(__file__).resolve().parent
FULL_DIR = ROOT / "data" / "full"
WORK_DB = FULL_DIR / "courses_full.db"
RAW_DB = FULL_DIR / "outline_raw.db"
LIVE_DB = ROOT / "courses.db"
PROCESSED_TABLES = ["courses", "schedules", "classifies", "outlines", "outline_fields", "methods", "names_en"]
SECONDS_PER_COURSE = 5 * (fetcher.SLEEP_SECONDS + 0.4)   # 5 支 API ＋ 間隔，用來估時間
MAX_CONSECUTIVE_FAILURES = 8                             # 連續失敗太多次（網站掛了或被擋）就停，不硬打
MAX_TRIES_PER_COURSE = 3                                 # 同一門課失敗 3 次就跳過（例如官網沒有這門課的大綱）
GITHUB_FILE_LIMIT_MB = 100
DEFAULT_TERM = (115, 1)                                  # 線上網站用的學期：路徑維持原樣


def _use_term(hy, ht):
    """其他學期（例如 115-2）用自己的資料夾和資料庫，不碰 115-1 的同步暫存和 courses.db。"""
    global FULL_DIR, WORK_DB, RAW_DB, LIVE_DB
    if (hy, ht) == DEFAULT_TERM:
        return
    FULL_DIR = ROOT / "data" / f"full_{hy}-{ht}"
    WORK_DB = FULL_DIR / "courses_full.db"
    RAW_DB = FULL_DIR / "outline_raw.db"
    LIVE_DB = ROOT / "data" / f"courses_{hy}-{ht}.db"   # promote 的目的地（data/ 不上傳）


# ---------- 共用 ----------

def _get(fn, *args, retries=4):
    """失敗時退避重試：1、2、4 秒…（429 或 5xx 時等更久）。4xx（例如沒有這門課）不重試。"""
    for attempt in range(retries):
        try:
            return fn(*args)
        except requests.HTTPError as e:
            code = e.response.status_code if e.response is not None else 0
            if (code and code < 500 and code != 429) or attempt == retries - 1:
                raise
            wait = (2 ** attempt) * (5 if code == 429 else 1)
        except (requests.ConnectionError, requests.Timeout, ValueError):
            if attempt == retries - 1:
                raise
            wait = 2 ** attempt
        time.sleep(wait)


def _work():
    FULL_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(WORK_DB)
    conn.executescript(lister.SCHEMA)
    fetcher.init_tables(conn)
    conn.execute("DROP TABLE IF EXISTS outline_raw")       # 原始 JSON 放在另一個檔案
    conn.execute("CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS sync_failures (jonCouSn INTEGER PRIMARY KEY, tries INTEGER, last_error TEXT)")
    return conn


def _raw():
    FULL_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(RAW_DB)
    conn.execute("""CREATE TABLE IF NOT EXISTS outline_raw (
        jonCouSn INTEGER, endpoint TEXT, json TEXT, PRIMARY KEY (jonCouSn, endpoint))""")
    return conn


def _set_meta(conn, **kv):
    for k, v in kv.items():
        conn.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)", (k, str(v)))
    conn.commit()


def _fmt_hours(sec):
    h, m = divmod(int(sec) // 60, 60)
    return f"{h} 小時 {m} 分" if h else f"{m} 分"


# ---------- 1. count ----------

def cmd_count(args):
    first = _get(lister.fetch_page, args.hy, args.ht, 1, 1, None, args.scotyp)
    n = first["totalItemCount"]
    print(f"{args.hy}-{args.ht} 學期（scoTyp={args.scotyp}）全校共 {n} 門課")
    print(f"清單：{-(-n // 50)} 頁，約 {_fmt_hours(-(-n // 50) * (lister.SLEEP_SECONDS + 0.5))}")
    print(f"大綱：約 {_fmt_hours(n * SECONDS_PER_COURSE)}（已抓過的 479 門會跳過）")
    print("下一步：python fju_sync_full.py list")


# ---------- 2. list ----------

def cmd_list(args):
    courses = []
    first = _get(lister.fetch_page, args.hy, args.ht, 1, 50, None, args.scotyp)
    courses += first["result"]
    pages = first["totalPages"]
    print(f"共 {first['totalItemCount']} 門，{pages} 頁")
    for page in range(2, pages + 1):
        time.sleep(lister.SLEEP_SECONDS)
        courses += _get(lister.fetch_page, args.hy, args.ht, page, 50, None, args.scotyp)["result"]
        print(f"\r  第 {page}/{pages} 頁", end="", flush=True)
    print()
    ids = {c["jonCouSn"] for c in courses}
    if len(ids) < first["totalItemCount"] * 0.98:
        sys.exit(f"只拿到 {len(ids)} 門（應有 {first['totalItemCount']}），清單可能不完整，沒有寫入。請重跑。")

    (FULL_DIR).mkdir(parents=True, exist_ok=True)
    (FULL_DIR / f"list_{args.hy}_{args.ht}.json").write_text(json.dumps(courses, ensure_ascii=False), encoding="utf-8")
    conn = _work()
    conn.close()
    lister.save_to_db(courses, str(WORK_DB))
    conn = _work()
    stale = [r[0] for r in conn.execute("SELECT jonCouSn FROM courses") if r[0] not in ids]
    for sn in stale:                                       # 已停開、不在新清單裡的課
        for t in PROCESSED_TABLES:
            conn.execute(f"DELETE FROM {t} WHERE jonCouSn = ?", (sn,))
    _set_meta(conn, term=f"{args.hy}-{args.ht}", list_synced_at=datetime.now().isoformat(timespec="seconds"),
              list_total=len(ids))
    conn.close()
    if stale:
        print(f"移除 {len(stale)} 門已不在清單上的課")
    _copy_existing_raw(args.refetch_old)
    print("下一步：python fju_sync_full.py outlines --hours 8")


def _copy_existing_raw(refetch_old):
    """期中已抓過的課：原始 JSON 從 courses.db 複製過來，整理後寫入同步資料庫，不必重抓。"""
    if refetch_old or not LIVE_DB.exists():
        return
    live = sqlite3.connect(f"{LIVE_DB.resolve().as_uri()}?mode=ro", uri=True)
    if not live.execute("SELECT 1 FROM sqlite_master WHERE name='outline_raw'").fetchone():
        live.close()
        return
    raw, work = _raw(), _work()
    wanted = {r[0] for r in work.execute("SELECT jonCouSn FROM courses")}
    have = {r[0] for r in work.execute("SELECT jonCouSn FROM outlines")}
    copied = {}
    for sn, ep, js in live.execute("SELECT jonCouSn, endpoint, json FROM outline_raw"):
        if sn in wanted and sn not in have:
            raw.execute("INSERT OR REPLACE INTO outline_raw VALUES (?,?,?)", (sn, ep, js))
            copied.setdefault(sn, {})[ep] = json.loads(js)
    for sn, r in copied.items():
        if len(r) == len(fetcher.ENDPOINTS):
            fetcher.save_records(work, sn, r)
    raw.commit()
    work.commit()
    live.close()
    raw.close()
    work.close()
    print(f"沿用期中已抓的大綱 {len(copied)} 門")


# ---------- 3. outlines ----------

def cmd_outlines(args):
    work, raw = _work(), _raw()
    todo = [(sn, t) for sn, t in work.execute(
        "SELECT jonCouSn, tchNo FROM courses WHERE jonCouSn NOT IN (SELECT jonCouSn FROM outlines) "
        "AND jonCouSn NOT IN (SELECT jonCouSn FROM sync_failures WHERE tries >= ?) ORDER BY jonCouSn",
        (MAX_TRIES_PER_COURSE,))]
    if not todo:
        print("大綱都抓完了。下一步：python fju_sync_full.py promote")
        return
    deadline = time.time() + args.hours * 3600 if args.hours else None
    print(f"待抓 {len(todo)} 門，預估 {_fmt_hours(len(todo) * SECONDS_PER_COURSE)}"
          + (f"；這次最多跑 {args.hours:g} 小時" if deadline else "") + "。可隨時 Ctrl+C，下次會續抓。")
    t0, done, fails, failed_ids = time.time(), 0, 0, []
    try:
        for i, (sn, tch_no) in enumerate(todo, 1):
            if deadline and time.time() > deadline:
                print("\n到達設定的時間上限，先停在這裡。")
                break
            try:
                data = {}
                for endpoint, needs_tch in fetcher.ENDPOINTS:
                    data[endpoint] = _get(fetcher.fetch_endpoint, endpoint, sn, tch_no, needs_tch)
                    time.sleep(fetcher.SLEEP_SECONDS)
                for ep, d in data.items():
                    raw.execute("INSERT OR REPLACE INTO outline_raw VALUES (?,?,?)",
                                (sn, ep, json.dumps(d, ensure_ascii=False)))
                fetcher.save_records(work, sn, data)
                work.execute("DELETE FROM sync_failures WHERE jonCouSn = ?", (sn,))
                raw.commit()
                work.commit()
                done, fails = done + 1, 0
            except (requests.RequestException, ValueError, KeyError, TypeError) as e:
                fails += 1
                failed_ids.append(sn)
                work.execute("INSERT INTO sync_failures VALUES (?, 1, ?) ON CONFLICT(jonCouSn) DO UPDATE "
                             "SET tries = tries + 1, last_error = excluded.last_error", (sn, (str(e) or type(e).__name__)[:200]))
                work.commit()
                print(f"\n  {sn} 失敗：{(str(e) or type(e).__name__)[:100]}")
                if fails >= MAX_CONSECUTIVE_FAILURES:
                    print(f"連續失敗 {fails} 次，可能是網站暫時無法連線或請求太頻繁，先停止。稍後再跑會續抓。")
                    break
            rate = (time.time() - t0) / max(i, 1)
            print(f"\r  [{i}/{len(todo)}] 完成 {done}　剩約 {_fmt_hours((len(todo) - i) * rate)}   ",
                  end="", flush=True)
    except KeyboardInterrupt:
        print("\n已中斷，進度都有存。下次執行會續抓。")
    finally:
        _set_meta(work, outlines_synced_at=datetime.now().isoformat(timespec="seconds"))
        work.close()
        raw.close()
    print(f"\n這次完成 {done} 門" + (f"，失敗 {len(failed_ids)} 門（下次會重試）" if failed_ids else ""))
    cmd_status(args)


# ---------- status / promote ----------

def _counts(conn):
    n = conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0]
    o = conn.execute("SELECT COUNT(*) FROM outlines WHERE text IS NOT NULL AND text != ''").fetchone()[0]
    return n, o


def cmd_status(args):
    if not WORK_DB.exists():
        print("還沒開始同步。第一步：python fju_sync_full.py count")
        return
    conn = _work()
    n, o = _counts(conn)
    meta = dict(conn.execute("SELECT key, value FROM meta"))
    skipped = conn.execute("SELECT COUNT(*) FROM sync_failures WHERE tries >= ?", (MAX_TRIES_PER_COURSE,)).fetchone()[0]
    conn.close()
    left = n - o - skipped
    print(f"學期 {meta.get('term', '?')}：清單 {n} 門，大綱完成 {o} 門（{o / max(n, 1):.0%}），"
          f"剩 {left} 門約 {_fmt_hours(left * SECONDS_PER_COURSE)}"
          + (f"；{skipped} 門抓了 {MAX_TRIES_PER_COURSE} 次都失敗，已跳過" if skipped else ""))
    if n and o >= n * args.min_coverage:
        print("已達可替換的完整度。下一步：python fju_sync_full.py promote")


def cmd_promote(args):
    if not WORK_DB.exists():
        sys.exit("還沒有同步資料，請先跑 list 和 outlines")
    work = _work()
    n, o = _counts(work)
    if n == 0 or o < n * args.min_coverage:
        sys.exit(f"大綱完成 {o}/{n} 門，未達 {args.min_coverage:.0%}，先不替換。請繼續跑 outlines。")
    old_ids = set()
    if LIVE_DB.exists():
        live = sqlite3.connect(f"{LIVE_DB.resolve().as_uri()}?mode=ro", uri=True)
        old_ids = {r[0] for r in live.execute("SELECT jonCouSn FROM courses")}
        live.close()
    new_ids = {r[0] for r in work.execute("SELECT jonCouSn FROM courses")}
    missing_old = old_ids - new_ids
    if missing_old and len(missing_old) > len(old_ids) * 0.05 and not args.force:
        sys.exit(f"原本的 {len(old_ids)} 門裡有 {len(missing_old)} 門不在新資料中（例如 {sorted(missing_old)[:5]}），"
                 "可能是清單參數不對。確認無誤再加 --force。")
    _set_meta(work, promoted_at=datetime.now().isoformat(timespec="seconds"), courses=n, outlines=o)
    work.close()

    tmp = LIVE_DB.with_name(LIVE_DB.name + ".new")
    if tmp.exists():
        tmp.unlink()
    out = sqlite3.connect(tmp)
    out.execute(f"ATTACH DATABASE '{WORK_DB.resolve()}' AS w")
    tables = out.execute("SELECT name, sql FROM w.sqlite_master WHERE type='table' AND name != 'sync_failures'").fetchall()
    for _, sql in tables:
        out.execute(sql)
    for t, _ in tables:
        out.execute(f"INSERT INTO main.{t} SELECT * FROM w.{t}")
    out.commit()
    out.execute("DETACH DATABASE w")
    out.execute("VACUUM")
    out.close()

    size_mb = tmp.stat().st_size / 1e6
    if LIVE_DB.exists():
        backup = ROOT / "data" / f"courses_backup_{datetime.now():%Y%m%d_%H%M}.db"
        backup.parent.mkdir(exist_ok=True)
        shutil.copy2(LIVE_DB, backup)
        print(f"舊的 {LIVE_DB.name} 備份到 {backup.relative_to(ROOT)}")
    tmp.replace(LIVE_DB)
    print(f"{LIVE_DB.relative_to(ROOT)} 已更新：{n} 門課、{o} 份大綱，{size_mb:.1f} MB"
          + (f"（新增 {len(new_ids - old_ids)} 門）" if old_ids else ""))
    if size_mb > GITHUB_FILE_LIMIT_MB * 0.9:
        print(f"⚠️ 檔案接近 GitHub 單檔 {GITHUB_FILE_LIMIT_MB} MB 上限，push 前先告訴組長。")
    print("下一步：python rag_core.py build --incremental　（補建新課程的向量索引）")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["count", "list", "outlines", "status", "promote"])
    p.add_argument("--hy", type=int, default=115, help="學年")
    p.add_argument("--ht", type=int, default=1, help="學期")
    p.add_argument("--scotyp", default="100", help="清單 API 的 scoTyp 參數（期中抓 479 門時用 100）")
    p.add_argument("--hours", type=float, default=None, help="outlines 最多跑幾小時")
    p.add_argument("--refetch-old", action="store_true", help="期中抓過的課也重抓大綱")
    p.add_argument("--min-coverage", type=float, default=0.97, help="promote 需要的大綱完成比例")
    p.add_argument("--force", action="store_true", help="promote 時略過「舊課程消失」的檢查")
    args = p.parse_args()
    _use_term(args.hy, args.ht)
    {"count": cmd_count, "list": cmd_list, "outlines": cmd_outlines,
     "status": cmd_status, "promote": cmd_promote}[args.command](args)


if __name__ == "__main__":
    main()

"""
terms.py：學期（115-1、115-2…）與各自的資料檔

- 115-1（預設）：專案根目錄的 courses.db、data/vector_index.npz（可用 COURSES_DB／VECTOR_INDEX 覆蓋，跟以前一樣）。
- 其他學期：data/courses_<學期>.db、data/vector_index_<學期>.npz，由 `fju_sync_full.py promote --hy --ht` 產生。
  資料庫存在才會出現在介面的學期切換裡；向量索引還沒建時，course-search 只用關鍵字（BM25）。

介面一次只服務一個學期：app.py 每次執行先呼叫 use(學期)，en_query／i18n 讀資料庫時用 db_path()。
每個學期的 MCP Server 是各自的子程序（環境變數不同），資料不會混在一起。
"""

import os
import re
from contextvars import ContextVar
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("COURSE_TERMS_DIR", ROOT / "data"))   # 其他學期資料檔的資料夾（測試可改）
DEFAULT = "115-1"
TERM_RE = re.compile(r"^\d{3}-[12]$")

_current = ContextVar("course_term_db", default=None)   # None＝預設學期（沿用各模組原本的 DB_PATH）


def files(term):
    """(資料庫, 向量索引) 路徑。"""
    if term == DEFAULT:
        return (Path(os.environ.get("COURSES_DB", ROOT / "courses.db")),
                Path(os.environ.get("VECTOR_INDEX", DATA / "vector_index.npz")))
    return DATA / f"courses_{term}.db", DATA / f"vector_index_{term}.npz"


def available():
    """有資料庫的學期，舊到新。預設學期永遠在。"""
    found = {DEFAULT}
    if DATA.exists():
        for p in DATA.glob("courses_*.db"):
            term = p.stem[len("courses_"):]
            if TERM_RE.match(term):
                found.add(term)
    return sorted(found)


def env(term):
    """給 MCP Server 子程序的環境變數覆蓋；預設學期不覆蓋（行為跟以前一樣）。"""
    if term == DEFAULT:
        return {}
    db, index = files(term)
    return {"COURSES_DB": str(db), "VECTOR_INDEX": str(index)}


def use(term):
    """這次執行（同一個執行緒）要用的學期。"""
    _current.set(None if term == DEFAULT else str(files(term)[0]))


def db_path(default):
    """目前學期的資料庫；預設學期回傳呼叫端原本的 DB_PATH。"""
    v = _current.get()
    return Path(v) if v else default

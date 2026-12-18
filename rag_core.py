"""
System 1：課程大綱選課助理的 RAG 核心（Cloudflare Workers AI 版）

需要的環境變數（不要寫進程式碼）:
    CF_ACCOUNT_ID   Cloudflare 帳號 ID（後台右側欄可看到）
    CF_API_TOKEN    具備 Workers AI 權限的 API Token

用法 Usage:
    pip install requests numpy streamlit
    python rag_core.py build                      # 重新建立全部向量索引
    python rag_core.py build --incremental        # 只補新課／大綱有改的課（額度用完會停，可續建）
    python rag_core.py ask "有沒有不用寫程式的課"    # 命令列測試
    streamlit run app.py                          # 開網頁介面
"""

import hashlib
import json
import math
import os
import re
import sqlite3
import sys
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np
import requests


def _load_env(path=Path(__file__).resolve().parent / ".env"):
    """讀取 .env（KEY=VALUE）；已設定的環境變數優先。System 2 用同一份 .env。"""
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_env()

DB_PATH = os.environ.get("COURSES_DB", "courses.db")
INDEX_PATH = Path(os.environ.get("VECTOR_INDEX", Path("data") / "vector_index.npz"))   # 其他學期：VECTOR_INDEX=data/vector_index_115-2.npz
LOG_PATH = Path("data") / "qa_log.jsonl"

EMBED_MODEL = os.environ.get("CF_EMBED_MODEL", "@cf/baai/bge-m3")
CHAT_MODEL = os.environ.get("CF_CHAT_MODEL", "@cf/meta/llama-3.3-70b-instruct-fp8-fast")

SYSTEM_PROMPT = """你是輔仁大學的選課助理。請只根據下方「參考課程大綱」回答使用者的問題，用繁體中文回答。
回答時列出符合的課程名稱、授課教師、學分與上課時間。"""
# 注意：System 1 刻意只用簡單的提示詞，沒有加入查證或拒答規則，
# 這樣才能在缺陷診斷時觀察到 naive RAG 的錯誤。


# ---------- Cloudflare Workers AI ----------

class TooLargeError(RuntimeError):
    pass


def _cf_run(model, payload, retries=3):
    account = os.environ.get("CF_ACCOUNT_ID")
    token = os.environ.get("CF_API_TOKEN")
    if not account or not token:
        raise RuntimeError("請先設定環境變數 CF_ACCOUNT_ID 和 CF_API_TOKEN")
    url = f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/{model}"
    for attempt in range(retries):
        resp = requests.post(url, json=payload, timeout=120,
                             headers={"Authorization": f"Bearer {token}"})
        if resp.status_code == 429 and attempt < retries - 1:  # 太快或額度用完
            time.sleep(5 * (attempt + 1))
            continue
        if resp.status_code == 413:
            raise TooLargeError(resp.text[:300])
        if not resp.ok:
            raise RuntimeError(f"Cloudflare API 錯誤 {resp.status_code}: {resp.text[:300]}")
        return resp.json()["result"]


MAX_DOC_CHARS = 6000  # bge-m3 單篇上限約 8192 token，過長的大綱截斷


def _embed_batch(texts):
    """送一批；如果超過模型上限（413），拆成兩半各自重送。"""
    try:
        return _cf_run(EMBED_MODEL, {"text": texts})["data"]
    except TooLargeError:
        if len(texts) == 1:
            raise RuntimeError("單篇大綱仍然太長，請調小 MAX_DOC_CHARS")
        mid = len(texts) // 2
        return _embed_batch(texts[:mid]) + _embed_batch(texts[mid:])


def embed(texts, batch_size=10):
    texts = [t[:MAX_DOC_CHARS] for t in texts]
    vectors = []
    for i in range(0, len(texts), batch_size):
        vectors.extend(_embed_batch(texts[i:i + batch_size]))
        if len(texts) > batch_size:
            print(f"  已完成 {min(i + batch_size, len(texts))}/{len(texts)}")
    arr = np.array(vectors, dtype=np.float32)
    return arr / np.linalg.norm(arr, axis=1, keepdims=True)


def chat(messages):
    result = _cf_run(CHAT_MODEL, {"messages": messages, "max_tokens": 1024})
    if isinstance(result, dict) and "response" in result:  # 一般 Workers AI 格式
        return result["response"]
    if isinstance(result, dict) and "choices" in result:  # OpenAI 相容格式的模型
        return result["choices"][0]["message"]["content"]
    return str(result)


# ---------- 資料 ----------

def load_documents(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    rows = conn.execute("""
        SELECT c.jonCouSn, c.couCNa, c.tchCNa, o.text
        FROM courses c JOIN outlines o ON c.jonCouSn = o.jonCouSn
        WHERE o.text IS NOT NULL AND o.text != ''
        ORDER BY c.jonCouSn""").fetchall()
    conn.close()
    if not rows:
        sys.exit("資料庫裡沒有大綱，請先執行 fju_outline_fetcher.py")
    return [{"id": r[0], "name": r[1], "teacher": r[2], "text": r[3]} for r in rows]


# ---------- 索引 ----------

def _doc_hash(text):
    return hashlib.sha1(text[:MAX_DOC_CHARS].encode("utf-8")).hexdigest()[:12]


def _save_index(ids, vectors, hashes):
    """先寫暫存檔再換名，建到一半中斷也不會留下壞掉的索引。"""
    INDEX_PATH.parent.mkdir(exist_ok=True)
    tmp = INDEX_PATH.with_name(INDEX_PATH.stem + ".tmp.npz")
    np.savez(tmp, ids=np.array(ids, dtype=np.int64), vectors=np.asarray(vectors, dtype=np.float32),
             hashes=np.array(hashes))
    os.replace(tmp, INDEX_PATH)


def build_index(db_path=DB_PATH, incremental=False, batch_size=10):
    """建立向量索引。
    incremental=True：保留已建好、內容沒變的課，只補新課與大綱有改的課；每 10 門存一次；
    Cloudflare 每日額度用完（429）時停下來，隔天再跑會從斷點續建。"""
    docs = load_documents(db_path)
    have = {}
    if incremental and INDEX_PATH.exists():
        data = np.load(INDEX_PATH)
        hashes = data["hashes"] if "hashes" in data.files else [None] * len(data["ids"])
        have = {int(i): (v, h) for i, v, h in zip(data["ids"], data["vectors"], hashes)}
    keep_ids, keep_vecs, keep_hash, todo = [], [], [], []
    for d in docs:
        h = _doc_hash(d["text"])
        old = have.get(d["id"])
        if old is not None and (old[1] in (None, "None") or str(old[1]) == h):
            keep_ids.append(d["id"])
            keep_vecs.append(old[0])
            keep_hash.append(h)   # 舊索引沒有記錄內容雜湊：視為與目前內容相同，之後的修改就偵測得到
        else:
            todo.append((d, h))
    dropped = len(set(have) - {d["id"] for d in docs})
    print(f"共 {len(docs)} 門課：沿用 {len(keep_ids)} 門，需要建立 {len(todo)} 門"
          + (f"，移除 {dropped} 門已不在資料庫的課" if dropped else "") + f"（模型 {EMBED_MODEL}）")
    if not todo:
        _save_index(keep_ids, keep_vecs if keep_vecs else np.zeros((0, 1024)), keep_hash)
        print(f"索引已是最新：{len(keep_ids)} 門")
        return
    done = 0
    try:
        for i in range(0, len(todo), batch_size):
            chunk = todo[i:i + batch_size]
            vecs = embed([d["text"] for d, _ in chunk], batch_size=batch_size)
            keep_ids += [d["id"] for d, _ in chunk]
            keep_vecs += list(vecs)
            keep_hash += [h for _, h in chunk]
            done += len(chunk)
            _save_index(keep_ids, keep_vecs, keep_hash)
            print(f"\r  已建立 {done}/{len(todo)}", end="", flush=True)
    except RuntimeError as e:
        msg = str(e)
        if "429" in msg or "allocation" in msg or "neurons" in msg:
            print(f"\nCloudflare 今天的免費額度用完了，已存下 {done} 門。台灣時間早上 8 點後再執行同一個指令會續建。")
        else:
            print(f"\n建立中斷（{msg[:120]}），已存下 {done} 門，再執行一次會續建。")
        return
    print(f"\n完成，索引共 {len(keep_ids)} 門，存到 {INDEX_PATH}")


def load_index():
    if not INDEX_PATH.exists():
        raise RuntimeError("找不到向量索引，請先執行：python rag_core.py build")
    data = np.load(INDEX_PATH)
    return data["ids"], data["vectors"]


# ---------- 檢索 ----------

def _tokens(text):
    """中文用字元 bigram、英文數字用整個單字，不需要額外斷詞套件。"""
    text = text.lower()
    words = re.findall(r"[a-z0-9]+", text)
    han = re.sub(r"[^一-鿿]", " ", text)
    bigrams = []
    for seg in han.split():
        bigrams += [seg[i:i + 2] for i in range(len(seg) - 1)] or [seg]
    return words + bigrams


class BM25:
    def __init__(self, texts, k1=1.5, b=0.75):
        self.docs = [Counter(_tokens(t)) for t in texts]
        self.lens = [sum(d.values()) for d in self.docs]
        self.avg = sum(self.lens) / len(self.lens)
        df = Counter(tok for d in self.docs for tok in d)
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}
        self.k1, self.b = k1, b

    def scores(self, query):
        q = _tokens(query)
        out = np.zeros(len(self.docs))
        for i, (d, L) in enumerate(zip(self.docs, self.lens)):
            for t in q:
                if t in d:
                    tf = d[t]
                    out[i] += self.idf[t] * tf * (self.k1 + 1) / (
                        tf + self.k1 * (1 - self.b + self.b * L / self.avg))
        return out


class Retriever:
    def __init__(self, db_path=DB_PATH):
        self.docs = {d["id"]: d for d in load_documents(db_path)}
        ids, vectors = load_index()
        keep = [i for i, sn in enumerate(ids) if int(sn) in self.docs]
        self.ids = [int(ids[i]) for i in keep]
        self.vectors = vectors[keep]
        self.bm25 = BM25([self.docs[sn]["text"] for sn in self.ids])

    def vector_search(self, query, k):
        q = embed([query])[0]
        sims = self.vectors @ q
        order = np.argsort(-sims)[:k]
        return [(self.ids[i], float(sims[i])) for i in order]

    def hybrid_search(self, query, k, rrf_k=60, pool=30):
        """關鍵字 BM25 + 向量，用 Reciprocal Rank Fusion 合併排名。"""
        vec = self.vector_search(query, pool)
        bm = self.bm25.scores(query)
        bm_rank = [self.ids[i] for i in np.argsort(-bm)[:pool] if bm[i] > 0]
        fused = Counter()
        for rank, (sn, _) in enumerate(vec):
            fused[sn] += 1 / (rrf_k + rank + 1)
        for rank, sn in enumerate(bm_rank):
            fused[sn] += 1 / (rrf_k + rank + 1)
        return [(sn, score) for sn, score in fused.most_common(k)]

    def search(self, query, k=5, mode="vector"):
        hits = self.hybrid_search(query, k) if mode == "hybrid" else self.vector_search(query, k)
        return [dict(self.docs[sn], score=score) for sn, score in hits]


# ---------- 問答 ----------

def answer(retriever, question, k=5, mode="vector"):
    hits = retriever.search(question, k, mode)
    context = "\n\n---\n\n".join(h["text"] for h in hits)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"參考課程大綱：\n\n{context}\n\n問題：{question}"},
    ]
    reply = chat(messages)
    log_qa(question, mode, hits, reply)
    return reply, hits


def log_qa(question, mode, hits, reply):
    """每次問答都記錄下來，缺陷診斷寫 Verification Log 時直接查這個檔案。"""
    LOG_PATH.parent.mkdir(exist_ok=True)
    rec = {
        "time": datetime.now().isoformat(timespec="seconds"),
        "question": question,
        "mode": mode,
        "model": CHAT_MODEL,
        "retrieved": [{"id": h["id"], "name": h["name"], "teacher": h["teacher"],
                       "score": round(h["score"], 4)} for h in hits],
        "answer": reply,
    }
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "build":
        build_index(incremental="--incremental" in sys.argv)
    elif len(sys.argv) >= 3 and sys.argv[1] == "ask":
        mode = sys.argv[3] if len(sys.argv) > 3 else "vector"
        reply, hits = answer(Retriever(), sys.argv[2], mode=mode)
        print("檢索到：", [f"{h['name']}（{h['teacher']}）" for h in hits])
        print("\n" + reply)
    else:
        print(__doc__)

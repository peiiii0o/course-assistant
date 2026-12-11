"""
pipeline.py：System 2 的完整流程（Multi-Agent + MCP）

    問題 → Guard（提示注入偵測）→ Router agent → MCP 工具（course-sql / course-search）
         → Answer agent → Verifier agent ─ 通過 → 回答
                                         └ 不通過 → 把問題回饋給 Answer agent 重寫一次
                                                    → 仍不通過 → 改用工具資料直接產生的安全回答

每一步都記錄在 trace（工具、參數、耗時、Verifier 的判斷），Streamlit 介面與評估腳本都用它。

命令列測試：
    python src/pipeline.py "推薦 3 學分以上的選修課"
"""

import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import answer_agent
import en_query
import router_agent
import verifier
from llm import get_llm
from mcp_hub import MCPHub

ROOT = Path(__file__).resolve().parents[1]
LOG_PATH = ROOT / "data" / "qa_log_system2.jsonl"
CONTEXT_TTL_S = 30 * 60   # 對話狀態保留 30 分鐘
NEED_COURSE = "請告訴我你問的是哪一門課（課名、老師或課號），我再幫你查。"
UNSUPPORTED = "目前沒辦法排除「{x}」這個條件；請改說你想要的條件（例如「只要選修」），我再幫你查。"
DETAIL_WORDS = ["考", "評分", "評量", "成績", "時間", "星期幾", "幾點", "教室", "上課", "報告", "作業"]
ASSESS_WORDS = ["考", "評分", "評量", "成績", "報告", "作業"]
MAX_DETAIL = 6   # 問評量、對到好幾門課時，最多逐門補查幾門（太多會讓 prompt 太長）


class GuardedLLM:
    """包住 LLM：呼叫失敗（每日額度用完、網路斷線）時記下原因並暫停一段時間，
    暫停期間整個系統自動改用離線規則模式，而不是讓現場 demo 當掉。"""

    def __init__(self, llm):
        self.inner, self.model = llm, llm.model
        self.paused_until, self.last_error = 0.0, None
        self.supports_tools = hasattr(llm, "tool_call")
        self.calls = 0

    @property
    def available(self):
        return time.time() >= self.paused_until

    def _guard(self, fn, *a, **kw):
        self.calls += 1                     # 統計呼叫次數：免費額度以呼叫的 token 計算
        try:
            return fn(*a, **kw)
        except Exception as e:
            msg = str(e)
            quota = "429" in msg or "allocation" in msg or "neurons" in msg
            self.last_error = "每日免費額度用完" if quota else f"LLM 無法使用：{msg[:80]}"
            self.paused_until = time.time() + (600 if quota else 60)
            raise

    def chat(self, *a, **kw):
        return self._guard(self.inner.chat, *a, **kw)

    def tool_call(self, *a, **kw):
        return self._guard(self.inner.tool_call, *a, **kw)


class Assistant:
    def _verify(self, text, evidence, catalog, question):
        """Verifier，外加「課程內容」說法的核對：先用 MCP 工具 outline_contains 查大綱，再交給 Verifier。"""
        content = None
        terms = verifier.content_terms(text)
        if terms:
            courses = verifier.index_evidence(evidence)["courses"]
            cited = [int(x) for x in re.findall(r"\[(\d{6})\]", text) if int(x) in courses]
            ids = list(dict.fromkeys(cited)) or list(courses)
            key = (tuple(ids[:30]), tuple(terms[:20]))
            if key not in self._content_cache:
                res = self.hub.call("outline_contains", {"course_ids": list(key[0]), "phrases": list(key[1])})
                self._content_cache[key] = None if res.get("error") else res
            content = self._content_cache[key]
        return verifier.verify(text, evidence, catalog, question, content=content)

    def __init__(self, hub=None, llm="auto", log=True):
        self.hub = hub or MCPHub()
        raw = get_llm() if llm == "auto" else llm
        self.llm = GuardedLLM(raw) if raw is not None and not isinstance(raw, GuardedLLM) else raw
        self.catalog = self.hub.read_resource("courses://catalog")
        self.last_courses = []  # 上一輪回答中出現的課，給追問用
        self._content_cache = {}
        # 對話狀態：上一輪的課號以外，也記下問題、工具與時間；超過 CONTEXT_TTL_S 沒互動就不再沿用
        self.context = {"question": None, "tools": [], "course_ids": [], "updated_at": None}
        self.log = log

    @property
    def mode(self):
        if not self.llm:
            return "離線規則模式（未設定 Cloudflare 憑證）"
        if not self.llm.available:
            return f"離線規則模式（LLM 暫停：{self.llm.last_error}）"
        return f"LLM（{self.llm.model}）"

    @property
    def active_llm(self):
        return self.llm if self.llm and self.llm.available else None

    def reset(self):
        self.last_courses = []
        self.context = {"question": None, "tools": [], "course_ids": [], "updated_at": None}

    def _expire_context(self):
        """太久沒互動，「它」很可能不是指上次那門課 → 清掉，讓 Router 請學生說清楚。"""
        at = self.context.get("updated_at")
        if self.last_courses and at is not None and time.time() - at > CONTEXT_TTL_S:
            self.reset()
            return True
        return False

    def ask(self, question):
        self._content_cache = {}
        t0 = time.perf_counter()
        trace = {"question": question, "steps": []}

        def step(name, **info):
            trace["steps"].append({"step": name, "t": round(time.perf_counter() - t0, 2), **info})

        # 0. 英文問題：先換成中文關鍵字（規則、資料庫和 Verifier 都是中文）
        zh, changed = en_query.to_zh(question)
        if changed:
            step("translate", original=question, note=zh)
            trace.update(question=zh, question_original=question)
            question = zh

        if self._expire_context():
            step("context", note=f"超過 {CONTEXT_TTL_S // 60} 分鐘沒有互動，不再沿用上一輪的課")
        trace["context_in"] = [c["id"] for c in self.last_courses]

        # 1. Router（含 Guard）
        terms = None
        llm = self.active_llm
        if llm:
            # MCP 工具 match_terms：找出問題中「資料庫裡真的存在」的課名、老師、系所，讓 Router 照抄
            terms = self.hub.call("match_terms", {"text": question})
            if terms.get("error"):
                terms = None
            else:
                step("terms", **terms)
        plan = router_agent.route(question, self.hub.tools, self.catalog, llm, self.last_courses, terms)
        if plan["injection"]:
            step("guard", flagged=True, note="偵測到疑似提示注入，問題中的指令部分不會被執行")
        step("router", by=plan["by"], reason=plan.get("reason", ""), calls=plan["calls"],
             note=plan.get("note"))

        # 追問對象不明確：不猜，請使用者指定（回答不含任何課程資料，不需查核）
        if plan.get("clarify") or plan.get("clarify_text") or plan.get("need_course") or plan.get("unsupported"):
            if plan.get("clarify_text"):
                final = plan["clarify_text"]
            elif plan.get("clarify"):
                final = (f"上一輪列出了 {plan['clarify']} 門課，請告訴我是哪一門"
                         "（例如課號、老師、開課班級，或「第 2 門」），我再幫你查。")
            elif plan.get("unsupported"):
                # 寧可說做不到，也不要照字面查出相反的結果
                final = UNSUPPORTED.format(x=plan["unsupported"])
            else:
                final = NEED_COURSE
            trace.update(answer=final, verified=True, attempts=[], evidence=[], router_by=plan["by"],
                         injection=bool(plan["injection"]), mode=self.mode,
                         latency_s=round(time.perf_counter() - t0, 2))
            if self.log:
                _log(trace)
            return trace

        # 2. 呼叫 MCP 工具
        evidence = []
        for call in plan["calls"]:
            s = time.perf_counter()
            res = self.hub.call(call["tool"], call["args"])
            evidence.append({"tool": call["tool"], "args": call["args"], "result": res})
            step("tool", server=self.hub.tool_owner.get(call["tool"]), tool=call["tool"],
                 args=call["args"], ms=round((time.perf_counter() - s) * 1000),
                 summary=_summary(res))

        # 只找到一門課、又問細節（考試、時間…）→ 自動補查 get_course
        found = verifier.index_evidence(evidence)["courses"]
        comparing = any(ev["tool"] == "compare_courses" for ev in evidence)
        if (not comparing and len(found) == 1 and any(w in question for w in DETAIL_WORDS)
                and not any(ev["tool"] == "get_course" for ev in evidence)):
            if True:
                args = {"course_id": next(iter(found))}
                res = self.hub.call("get_course", args)
                evidence.append({"tool": "get_course", "args": args, "result": res})
                step("tool", server="course-sql", tool="get_course", args=args, summary=_summary(res),
                     note="只找到一門課，自動補查完整資訊")
        # 問評量、卻對到好幾門課（例如一位老師開 5 門）→ 逐門補查評量，不讓 Answer agent 只看課程清單去猜
        # （2026-12-11 實測：全校資料裡吳周駿有 5 門課，回答寫「可能會有期中考」）
        elif (not comparing and 2 <= len(found) <= MAX_DETAIL and any(w in question for w in ASSESS_WORDS)
              and not any(ev["tool"] in ("get_course", "check_assessment") for ev in evidence)):
            for cid in list(found):
                args = {"course_id": cid}
                res = self.hub.call("get_course", args)
                evidence.append({"tool": "get_course", "args": args, "result": res})
                step("tool", server="course-sql", tool="get_course", args=args, summary=_summary(res),
                     note=f"問評量、對到 {len(found)} 門課，逐門補查評量")

        # 3. Answer agent → 4. Verifier（最多重寫一次）
        attempts = []
        llm = None if comparing else self.active_llm   # 比較／衝堂：直接由工具資料產生回答；Router 失敗時 LLM 可能剛被暫停
        if llm:
            feedback = None
            for i in range(2):
                try:
                    draft, summary, ids = answer_agent.write_parts(llm, question, evidence, feedback)
                except Exception:
                    draft = answer_agent.compose_safe(question, evidence)
                    v = self._verify(draft, evidence, self.catalog, question)
                    attempts.append({"draft": draft, "verdict": v})
                    step("fallback", note=f"{self.llm.last_error} → 改用工具資料直接產生的回答", ok=v["ok"])
                    break
                v = self._verify(draft, evidence, self.catalog, question)
                attempts.append({"draft": draft, "verdict": v})
                step("answer", attempt=i + 1, by="llm")
                step("verifier", attempt=i + 1, ok=v["ok"], problems=v["problems"])
                if v["ok"]:
                    break
                # 先只刪掉沒通過的句子（不必再呼叫 LLM）；整段都不能用才請 Answer agent 重寫
                if summary is not None:
                    pruned, dropped = answer_agent.prune_summary(
                        summary, ids, evidence, lambda t: self._verify(t, evidence, self.catalog, question))
                    if pruned is not None:
                        v2 = self._verify(pruned, evidence, self.catalog, question)
                        if v2["ok"]:
                            draft, v = pruned, v2
                            attempts.append({"draft": draft, "verdict": v, "pruned": dropped})
                            step("repair", note=f"刪除 {len(dropped)} 句沒有資料支持的句子，不必重寫",
                                 dropped=[d["sentence"] for d in dropped], ok=True)
                            break
                feedback = v["problems"]
            final, ok = draft, v["ok"]
            if not ok:
                final = answer_agent.compose_safe(question, evidence)
                v = self._verify(final, evidence, self.catalog, question)
                step("fallback", note="LLM 兩次都未通過查核，改用工具資料直接產生的安全回答", ok=v["ok"])
        else:
            final = answer_agent.compose_safe(question, evidence)
            v = self._verify(final, evidence, self.catalog, question)
            attempts.append({"draft": final, "verdict": v})
            step("answer", attempt=1, by="rules")
            step("verifier", attempt=1, ok=v["ok"], problems=v["problems"])

        if not v["ok"]:  # 安全回答理論上一定通過；萬一沒有，寧可不答
            final = answer_agent.NO_DATA
        if plan["injection"]:
            final = "（問題中要求改變規則的指令已忽略，以下只依課程資料回答）\n" + final

        # 記住這一輪的課，給下一輪追問
        # 依回答中出現的順序記住（「第 2 門」要對到學生看到的第 2 門）
        courses = verifier.index_evidence(evidence)["courses"]
        if courses and v["ok"]:
            shown = [int(x) for x in re.findall(r"\[(\d{6})\]", final) if int(x) in courses]
            order = list(dict.fromkeys(shown)) or list(courses)
            self.last_courses = [{"id": i, "name": courses[i].get("name"), "teacher": courses[i].get("teacher"),
                                  "dept": courses[i].get("dept")} for i in order]
        else:
            # 這一輪查無資料：學生接著說「它」指的是這一輪問的課，不能跳回更早那一輪的課
            self.last_courses = []
        self.context = {"question": question, "tools": [e["tool"] for e in evidence],
                        "course_ids": [c["id"] for c in self.last_courses], "updated_at": time.time()}

        trace["llm_error"] = self.llm.last_error if self.llm and not self.llm.available else None
        trace.update(answer=final, verified=v["ok"], attempts=attempts, evidence=evidence,
                     router_by=plan["by"], injection=bool(plan["injection"]),
                     latency_s=round(time.perf_counter() - t0, 2), mode=self.mode)
        if self.log:
            _log(trace)
        return trace


def _summary(res):
    if res.get("error"):
        return f"錯誤：{res['error'][:80]}"
    if "has_conflict" in res:
        if res.get("ambiguous") or res.get("not_found"):
            return f"對到 {res.get('count')} 門，另有課名需要指定班級或查無資料"
        return f"比較 {res.get('count')} 門，{'有衝堂' if res['has_conflict'] else '沒有衝堂'}"
    if res.get("found") is False or res.get("count") == 0 or res.get("returned") == 0:
        return "查無資料"
    if "count" in res:
        return f"符合 {res['count']} 門（回傳 {res.get('returned')}）"
    if "returned" in res:
        return f"搜尋回傳 {res['returned']} 門（{res.get('mode_used')}，非完整清單）"
    if res.get("found"):
        return f"取得 {res.get('name')} 的完整資訊"

    return ""


def _log(trace):
    LOG_PATH.parent.mkdir(exist_ok=True)
    rec = {"time": datetime.now().isoformat(timespec="seconds"),
           "question": trace["question"], "mode": trace["mode"], "router_by": trace["router_by"],
           "calls": [s for s in trace["steps"] if s["step"] == "tool"],
           "drafts": [{"draft": a["draft"], "ok": a["verdict"]["ok"], "problems": a["verdict"]["problems"]}
                      for a in trace["attempts"]],
           "answer": trace["answer"], "verified": trace["verified"], "latency_s": trace["latency_s"]}
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    bot = Assistant()
    print("模式：", bot.mode)
    for q in sys.argv[1:] or ["推薦 3 學分以上的選修課"]:
        tr = bot.ask(q)
        print(f"\n問：{q}")
        for s in tr["steps"]:
            print("  ·", json.dumps(s, ensure_ascii=False)[:220])
        print(f"答（{tr['latency_s']}s，查核{'通過' if tr['verified'] else '未通過'}）：\n{tr['answer']}")
    bot.hub.close()

# 12/18 Demo Fair — 張齊祐、林軒宏 講稿

> 2026-12-16 依 nico 要求寫的（郭昭佑的 Mac，Claude）。數字全部來自 repo 現況：`docs/benchmark_system2.md`（12/15）、`docs/eval_system2.md`（12/11）、`tests/test_system2.py`（166 項）、`VERIFICATION_LOG.md`。
> 分工依 nico 12/16 回覆：**張齊祐＝報告與海報，林軒宏＝報告**。兩段都設計成可以插進全組 3–5 分鐘導覽（公告建議：1 分鐘痛點 → 1.5 分鐘 MCP 架構 → 1.5–2 分鐘 Live Demo）。
> **給做簡報／總講稿的 AI**：總講稿（4 分鐘英文版）在郭昭佑的 Claude 帳號裡，不在 repo。下面兩段如果和總講稿重疊，以總講稿的順序為準，把這兩段當成這兩位負責的部分。
> 講稿是英文（海報、簡報是英文）；每段後面附中文重點，忘詞時照重點講就好。每段約 60–75 秒，大約 150 字／分鐘。

---

## 建議順序（全組 4–5 分鐘）

| 順序 | 誰 | 內容 | 時間 | 對應海報區塊 |
|---|---|---|---|---|
| 1 | 張齊祐 | 痛點、目標使用者、KPI（用海報開場） | ~1 分鐘 | ① The problem |
| 2 | 林軒宏 | System 1 為什麼失敗、怎麼驗證（VERIFICATION_LOG） | ~1 分鐘 | ② Why naive RAG failed、④ 下方的 Before/After 表 |
| 3 | （負責架構的組員） | MCP 架構：3 個 MCP server、Router／Answer／Verifier | ~1.5 分鐘 | ③ 架構圖、⑥ |
| 4 | （負責 Live Demo 的組員） | Live Demo | ~1.5 分鐘 | ⑤ |
| 5 | 張齊祐 | 結果與學到的事（收尾） | ~30 秒 | ④ Results、⑦ What we learned |

第 3、4 段誰講，等全組確認分工後填（見 `docs/CONTRIBUTIONS.md`）。

---

## 張齊祐（報告與海報）

### Part A — Opening: the problem（約 60 秒，指著海報 ①）

> Hi, we're Group 5. Our project is the **FJU Course Assistant** — a course-selection assistant that answers from Fu Jen's official course outlines.
>
> Here's the problem. *(point to ①)* When you choose courses at FJU, every course has its own outline page. Credits, time slots and grading are all on separate pages, so you open them one by one. Same-name courses are worse: 程式設計概論 has nine sections — seven are 3 credits, two are 2 credits. And the questions students actually ask, like "courses on Friday evening" or "courses with no final exam", can't be typed into the official search.
>
> Our users are FJU undergraduates, especially first- and second-year students and anyone taking courses outside their department.
>
> So we set clear KPIs: every filter question must return the **exact** total, the system must say 「查無資料」 — "no data found" — when the data has no answer, and **zero** invented facts may reach the student. The median response time must be under 10 seconds.
>
> Our system covers every course of this semester: **4,909 sections**. My teammate will show you why a normal RAG chatbot couldn't do this.

**中文重點**
- 每門課一個大綱頁面，資訊分散；同名課很多班（程式設計概論 9 班：7 班 3 學分、2 班 2 學分）；日常問法官方搜尋打不進去。
- 使用者：輔大大學部，尤其大一大二、跨系選課的人。
- KPI：總數要精確、沒資料就說查無資料、送到學生面前的錯誤是 0、回應中位數 ≤ 10 秒。
- 資料：115-1 全校 4,909 個班。

### Part B — Closing: results and lessons（約 30–40 秒，指著海報 ④ ⑦）

> *(point to ④)* Results. All **9 of 9** of our before-and-after evaluation cases pass, including the System 1 failures F-01 to F-05. On our 38-question benchmark, run on December 15 in LLM mode with all 4,909 sections, we got **38 of 38**, and of the **220 course IDs** the system listed, **zero** were wrong. Median response time is **6.7 seconds**, under our 10-second target. We also have **166 automated tests**, including drafts with invented facts that the Verifier must block.
>
> The poster was printed with our December 11 numbers — 37 of 38 — and the one miss has since been fixed and re-run.
>
> *(point to ⑦)* What we learned: most errors were retrieval problems, not language problems; you have to check what you ask the tool, not only what it answers; and a passing score is not the same as a correct answer — we still read every answer. Thank you! The code is on GitHub — scan the QR code.

**中文重點**
- eval 9 題前後對照全部通過（12/11，包含 System 1 的 F-01～F-05 失敗案例；不是 9 個 System 1 失敗）；benchmark 38/38（12/15，LLM 模式，全校資料），列出 220 個課號 0 錯；中位數 6.7 秒；166 項自動測試。
- 海報上印的是 12/11 的數字（37/38、152 tests），要主動說「印完之後修好並重跑了」。
- 學到的三件事：錯誤多在檢索不在語言；要檢查丟給工具的參數；分數過了不代表答案對。

### 評審可能問張齊祐的問題

| 問題 | 回答重點 |
|---|---|
| KPI 怎麼量？ | benchmark 38 題（期中 33 題＋5 題冷門主題），標準答案用 SQL 直接查資料庫算，不經過我們的系統（`src/benchmark_system2.py`）。 |
| 為什麼海報是 37/38？ | 12/11 那次有一題（L2）清單少列 1 門，已修好加測試；12/15 重跑 38/38。 |
| 6.7 秒是怎麼來的？ | 38 題 benchmark 實測的中位數，最慢 14 秒，最慢的是 Verifier 攔下草稿、重寫的題目。 |
| 資料哪裡來？ | 輔大公開的課程大綱系統 outline.fju.edu.tw，爬蟲每次請求間隔至少 1 秒。 |
| 海報怎麼做的？ | 依老師規定的三大區塊：痛點與 KPI、MCP 架構圖（主體）、亮點＋截圖＋QR code。（細節請張齊祐自己補實際做法） |

---

## 林軒宏（報告）

### System 1 failures and how we verified them（約 60–75 秒，指著海報 ② 和 ④ 下方的表）

> Before building System 2, we tested our midterm prototype, System 1. It was a normal RAG chatbot: vector search for the five most similar outlines, then Llama 3.3 writes the answer.
>
> We didn't judge the answers by eye. For every test question we wrote a **SQL query** on the same database to get the correct answer, then compared. *(point to ②)* **Five of six questions failed.**
>
> Three examples, from our Verification Log. **F-01**: "electives with 3 or more credits" — there were 7, it found 1. Vector search can't apply a number filter, and it only sees 5 courses. **F-02**: "courses with no final exam" — it found 3 of 20, and it **invented a make-up exam** that no outline mentions. **F-03**: "the CS department's 程式設計概論" — there is none, but it listed five sections from other departments as if they were CS. It never said "not found".
>
> *(point to the table under ④)* System 2 fixes each one: F-01 now uses an exact SQL tool and gives the full count; F-02 reads the official assessment list and states its basis; F-03 says 「查無資料」.
>
> And one lesson for us: our own AI-written code had a bug too — it labelled classroom rules as "grading", which likely fed that invented exam. So we check AI code against real data, not just "does it run".

**中文重點**
- System 1：向量檢索取最像的 5 份大綱，LLM 回答。
- 驗證方法：每題自己寫 SQL 算標準答案再比對，不是用眼睛看；6 題錯 5 題。
- F-01：3 學分以上選修有 7 門，只找到 1 門（向量檢索不會篩數字、只看 5 門）。
- F-02：沒有期末考的課 20 門只找到 3 門，還編造「期末補考」。
- F-03：資工系沒有開程式設計概論，卻把別系 5 個班當成資工系的。
- System 2：F-01 用 SQL 工具給精確總數；F-02 看官方學習評量清單並說明依據；F-03 回答查無資料。
- 反思：AI 寫的程式也有錯（把「課堂規範」標成「評分方式」），要用真資料檢查。

### 評審可能問林軒宏的問題

| 問題 | 回答重點 |
|---|---|
| 標準答案怎麼來的？ | 用結構化欄位（學分、必選修、班級、官方學習評量清單）寫 SQL，和系統回答比 precision／recall。 |
| System 1 測了幾門課？ | 期中 System 1 用 47 門（課名含「程式」）；System 2 現在用全校 4,909 門，兩邊數字不能直接比，VERIFICATION_LOG 有寫。 |
| 為什麼不再讓 LLM 自己檢查？ | Verifier 刻意用規則：同一份草稿每次結果一樣，而且可以寫測試；另一個 LLM 可能犯同樣的錯。 |
| 還有哪些限制？ | 「沒有期末考」是看官方評量清單，清單沒列不代表一定沒有；只收 115-1 這學期；衝堂只看星期和節次，沒有單雙週資料。 |
| VERIFICATION_LOG 在哪？ | repo 根目錄 `VERIFICATION_LOG.md`，有 System 1 錯誤 → System 2 修正前後對照、上線後又發現的問題、反思。 |

---

## 當天提醒

- 每段先練到計時內；兩位都要能不看稿講出「中文重點」那幾點。
- 評審問到自己沒做的部分，就說「這塊是 ○○ 負責的」，請那位組員回答，不要猜。
- 回饋當場記到 `docs/FEEDBACK_1218.md`（1/7 簡報要用）。

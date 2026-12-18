# 組員分工與貢獻比例（草稿，待全員確認）

> **狀態：草稿。** 下面的「git 紀錄」是實際從 `git log` 算出來的；「負責模組」「貢獻比例」**還沒有人確認**，AI 不可以自己填。
> 全員確認後：把最後的表格抄到 `README.md` 的 *Team contribution*（英文）和期末簡報第 1 頁（公告要求「完整組員分工與貢獻比例表」），再把本檔標題的「草稿」拿掉。
> 整理日期：2026-12-15（郭昭佑的 Mac，Claude 整理）；12/16 依 nico 回覆更新第 4 節；12/17 陳沛慈確認 petts9837-svg、peiiii0o 是她的帳號

## 1. git 紀錄看得到什麼（2026-12-15，`main` 加上 TUF 分支）

只有兩個 git 帳號 commit 過。**commit 的人不一定是寫的人**（有人把別人的檔案一起推、合併分支、AI 協助產生的程式都算在 commit 的人身上），而且資料核對、測試、海報校稿、訪談、Demo 練習這些工作在 git 裡看不到。所以這只是參考，不能直接換算成比例。

| git 帳號 | commit 數 | 新增行數（約） | 時間 | 主要碰過的檔案 |
|---|---|---|---|---|
| 郭昭佑（含 GitHub 帳號 NicoKuo 1 次） | 34 | 9,100 | 10/25–12/15 | System 2 幾乎全部：`src/app.py`、`src/router_agent.py`、`src/verifier.py`、`src/answer_agent.py`、`src/pipeline.py`、`src/en_query.py`、`src/tt_import.py`、`src/mcp_servers/` 三個 server、`tests/test_system2.py`、`fju_sync_full.py`、eval／benchmark 腳本、`KPI.md`、`MCP.md`、`README.md`、架構圖、海報 |
| petts9837-svg（**陳沛慈**，12/17 確認；GitHub 帳號 peiiii0o 也是她的） | 11 | 3,050 | 10/23–12/06 | 期中 System 1：`fju_list_scraper.py`、`fju_outline_fetcher.py`、`rag_core.py`、根目錄 `app.py`、`courses.db` 第一版、`VERIFICATION_LOG.md` 初版；期末：System 2 第一版（`system2/`，11/27）、中英文介面切換（`src/i18n.py`，12/04）、Router 分辨追問與否定條件（12/06） |

各檔案的 commit 人次（`git log --follow`）：

| 檔案／模組 | 郭昭佑 | petts9837-svg |
|---|---|---|
| 爬蟲 `fju_list_scraper.py`、`fju_outline_fetcher.py` | 1 | 4 |
| System 1 `rag_core.py`、`app.py` | 2 | 3 |
| MCP servers `src/mcp_servers/` | 10 | 2 |
| Router `src/router_agent.py` | 7 | 1 |
| Answer `src/answer_agent.py` | 6 | 0 |
| Verifier `src/verifier.py` | 7 | 0 |
| 流程 `src/pipeline.py` | 6 | 1 |
| 介面 `src/app.py`、`src/i18n.py` | 25 | 4 |
| 測試 `tests/test_system2.py` | 11 | 1 |
| `VERIFICATION_LOG.md` | 10 | 3 |
| `KPI.md`、`MCP.md` | 16 | 0 |

林軒宏、張齊祐在 git 裡沒有 commit（可能是透過別人的帳號交檔案，或做的是 git 以外的工作）。

## 2. 目前 README 的分工（建議版）和 git 對不起來的地方

目前 `README.md` 的分工是依程式模組平均切的**建議版**，不是實際分工：

| 組員 | README 現在寫的 | git 紀錄 |
|---|---|---|
| 林軒宏 | 問題定義、資料收集、System 1 診斷（爬蟲、`courses.db`、`VERIFICATION_LOG.md`） | 爬蟲和 `courses.db` 第一版是 petts9837-svg commit 的 |
| 陳沛慈 | MCP servers | MCP servers 主要是郭昭佑 commit 的 |
| 郭昭佑 | Guard、Router、離線備案 | 符合，另外 Verifier、Answer、介面、測試、評估也大多是郭昭佑 commit 的 |
| 張齊祐 | Answer、Verifier、測試與評估 | 這些檔案沒有張齊祐的 commit |

## 3. 要組員回答的問題

1. ~~petts9837-svg 是誰的帳號？~~ **陳沛慈**（12/17 確認）。repo 現在的 `peiiii0o/course-assistant` 也是她的帳號
2. 每個人實際做了什麼？包括 git 以外的工作：找資料、人工核對答案、寫 VERIFICATION_LOG 案例、做海報／簡報／講稿、拍備用影片、找同學試用、12/18 顧攤。
3. 12/18 每個人要講哪一塊？（公告：老師和評審會問每個人「自己參與開發的模組」，講的內容要跟這張表一致）
4. 貢獻比例怎麼算？四個人加起來要 100%。

## 4. 定稿用的表（全員確認後填）

| 組員 | 實際負責 | 12/18 講解的模組／海報區塊 | 主要檔案或成果 | 貢獻比例 |
|---|---|---|---|---|
| 林軒宏 | 報告（12/17 確認） | System 1 失敗與驗證（講稿見 `docs/DEMO_SCRIPTS.md`） | 待確認 | ?% |
| 陳沛慈 | 依第 1 節 petts9837-svg 的 git 紀錄：期中爬蟲與 `courses.db` 第一版、System 1 RAG、`VERIFICATION_LOG.md` 初版；期末 System 2 第一版、中英文介面切換、Router 分辨追問與否定條件（細項待本人確認） | 待確認 | `fju_list_scraper.py`、`fju_outline_fetcher.py`、`rag_core.py`、`src/i18n.py`、`src/router_agent.py`（追問／否定） | ?% |
| 郭昭佑 | 依第 1 節 git 紀錄：System 2 大部分（agents、MCP servers、介面、測試、評估、文件） | 待確認 | 見第 1 節 | ?% |
| 張齊祐 | 海報（12/17 確認） | 開場痛點與 KPI、結尾結果（講稿見 `docs/DEMO_SCRIPTS.md`） | 海報 | ?% |
| **合計** | | | | **100%** |

12/16 nico 的回覆：以第 1 節 git 紀錄為主，再加上張齊祐負責報告與海報、林軒宏負責報告。12/17 陳沛慈確認 petts9837-svg／peiiii0o 是她的帳號，並確認林軒宏負責報告、張齊祐負責海報。**還沒確認**：陳沛慈負責的細項、12/18 架構和 Live Demo 誰講、四人比例。

確認人／日期：＿＿＿＿＿＿

# 專案進度總覽（PROJECT_STATUS）

> 輔大課程大綱選課助理（FJU Course Assistant）｜第 5 組（Group_05）｜AI 語言模型整合應用期末專題
> 最後更新：2026-12-20 01:30（台北時間）
> **人和 AI 都請先讀這份。** AI 每次做了什麼，詳細紀錄在 [WORKLOG.md](WORKLOG.md)。 完成一段工作後，請更新本檔的「目前狀態」「待辦」「更新紀錄」。給 AI 的工作規則在 [AGENTS.md](AGENTS.md)。

---

## 1. 一句話說明

學生用一句話問選課問題（中文或英文），系統查官方課程大綱資料後回答；**每個回答都先和資料逐行核對，資料裡沒有的就回答「查無資料」，不猜、不推薦替代課程。**

- 領域：Knowledge Services & RAG（校園知識庫問答）
- Repo：https://github.com/peiiii0o/course-assistant（公開）。海報 QR code 和海報上的文字是舊網址 `github.com/petts9837-svg/course-assistant`，GitHub 會自動轉到新網址（12/15 測過 301 → peiiii0o）。**petts9837-svg 帳號不要再建立叫 course-assistant 的 repo，否則 QR code 會失效。** 1/7 繳交時填新網址
- 線上展示（備援）：https://course.kuocy.com（架在郭昭佑的 TUF 筆電，Cloudflare Tunnel；筆電要開著才連得到，見 WORKLOG 12/15）
- 組員：林軒宏、陳沛慈、郭昭佑、張齊祐（GitHub 協作者 petts9837-svg）

## 2. 截止日

| 日期 | 要交什麼 | 狀態 |
|---|---|---|
| 12/13 | A3 直式海報（300 DPI，檔名 `[Group_05]_ProjectTitle_Poster.pdf`）＋公開 repo | 海報 PDF：`docs/[Group_05]_FJU_Course_Assistant_Poster.pdf`（A3、12/11 版、QR code 12/15 驗證可開）；repo 公開 ✅ |
| 12/18 | 現場 Demo 擺攤（3–5 分鐘，**每個人都要講自己負責的模組**） | 講稿、Q&A、備用影片已備好；線上備援 course.kuocy.com；回饋記在 `docs/FEEDBACK_1218.md` |
| 1/7 | 期末簡報（`[Group_05]_ProjectTitle_FinalSlides.pdf`）＋repo 網址，組長上傳 | 簡報 15 頁已做好，數字待更新；要加 5 大區塊（見下方對照） |

### 繳交規範對照（12/15 依老師公告檢查 repo）

| 公告要求 | repo 現況 |
|---|---|
| `src/`、`docs/`：可執行的 MCP server／client 程式、高解析架構圖 | ✅ `src/`、`src/mcp_servers/`（3 個）；`docs/architecture.png` 4800×2700 |
| 不上傳 `.env`／金鑰，用 `.env.example` | ✅ 查過整個 git 歷史，沒有 `.env` 或金鑰；`.env.example` 在 |
| README：簡介與痛點、MCP 架構、安裝執行步驟、組員分工貢獻表 | ✅ 前三項齊；安裝步驟 12/15 補上 clone 和 venv。⚠️ **分工表是草稿**，貢獻比例待全員確認（`docs/CONTRIBUTIONS.md`） |
| VERIFICATION_LOG：≥3 個 System 1 缺陷 → System 2 修正前後對照＋反思 | ✅ F-01～F-05、T-07、S-01、S-02 對照表＋Reflection。⚠️ 人工覆核 8 項還沒勾（組員要自己做） |
| 海報 QR code 和 repo 一致 | ✅ QR 指向舊網址，會自動轉到 peiiii0o（見第 1 節） |
| 1/7 簡報 5 大區塊：分工比例表、最終架構（標 12/18 後的調整）、**12/18 後優化 Before/After**、VERIFICATION_LOG 精華 2–3 例、UI 流程＋KPI＋反思 | 簡報由另一個 AI 負責。repo 這邊準備好：分工草稿 `docs/CONTRIBUTIONS.md`、回饋與 Before/After 紀錄表 `docs/FEEDBACK_1218.md` |

## 3. 目前狀態（2026-12-16）

| 項目 | 狀態 |
|---|---|
| System 2 程式 | ✅ 完成，持續加強中 |
| 自動測試 | ✅ **261 項全過**（12/20 管理者頁面 +31；12/20 合併：第二輪防呆修正 10 項＋帳號 37 項＋課表重複提示；12/18 學期切換 179；之前 166）（`tests/test_system2.py`，不需金鑰） |
| 分工表 | ⚠️ 部分確認（12/16 nico）：以 git 紀錄為主，林軒宏＝報告、張齊祐＝海報（12/17 確認）；petts9837-svg／peiiii0o 是陳沛慈（12/17 確認）。比例還沒定 → `docs/CONTRIBUTIONS.md`、README 比例 TBD |
| 12/18 講稿 | 張齊祐（開場痛點＋結尾結果）、林軒宏（System 1 失敗與驗證）的英文講稿＋中文重點＋可能被問的問題 → `docs/DEMO_SCRIPTS.md` |
| 全校資料 LLM 實測 | eval 9/9（12/11，中位數 6.02 秒）；**benchmark 38/38（12/15 重跑，全部 LLM 模式）**，220 個課號 0 錯，中位數 6.73 秒、最慢 13.98 秒，Verifier 攔 9 份草稿（6 份只刪句子）→ `docs/benchmark_system2.md` |
| LLM 模式 eval | ✅ 9/9（12/09，479 門資料，中位數 4.27 秒，最慢 10.40 秒）→ `docs/eval_system2.md` |
| LLM 模式 benchmark（479 門） | ✅ 38/38，列出的 167 個課號 0 個錯，中位數 4.65 秒，最慢 14.99 秒（12/09，479 門資料；報告已被 12/15 全校版取代，在 git 歷史裡） |
| 向量門檻校正 | ✅ `tune_search.py` 12/09 跑過：相關／不相關兩組重疊（0.575 vs 0.623），維持關鍵字優先、`.env` 門檻 0.7 不改 |
| 離線模式 | ✅ eval 9/9、benchmark 38/38 → `docs/*_offline.md` |
| 全校資料同步 | ✅ **12/09 已 promote**：`courses.db` 現在是 115-1 全校 4,909 門（大綱 4,909 份）。舊的 479 門版本備份在 `data/courses_479_before_promote_20261209.db` 和 `data/courses_backup_20261209_2301.db`（也在 git 歷史裡）。✅ 向量索引 12/09 已補建完成（4,909 門全部有向量） |
| 115-2 下學期資料 | ✅ 12/19 抓完並 promote：`data/courses_115-2.db`（4,576 門、大綱 4,576 份、0 失敗）。介面右上角學期切換（`?term=115-2`）。✅ 向量索引 12/19 建好（`data/vector_index_115-2.npz`，4,576 門）。✅ 12/19 已上線 course.kuocy.com |
| 登入／註冊（email） | 🔄 分支 `claude/login-email`（worktree `.worktrees/login`）已做好、測過，12/20 已併 main 並 push。寄件信箱還沒設定（沒設定時驗證碼印在終端機）。12/20 修好全空白密碼、忘記密碼透露帳號；第二輪防呆測試找到 9 項（2 中 7 低，還沒修）→ WORKLOG 12/18 19:40、12/20 00:40、12/20 01:00 |
| 海報、簡報、講稿、備用影片 | ✅ 海報 12/09 已更新數字與架構圖並重新輸出 PDF（用 479 門的 12/09 實測數字）；**簡報、講稿數字還沒改**（不在 repo，要在郭昭佑的 Claude 帳號裡改） |

## 4. 功能清單

### 學生看得到的
- **一句話問課**：學分、時間、老師、教室、評分方式、必選修、系所、全英文授課、遠距、跟程式無關的課……
- **查無資料**：資料裡沒有就說「查無資料」，並註明「本系統收錄 115-1 學期 4,909 個班」，附官方課程大綱查詢連結。
- **同名課分班**：例如「程式設計概論」9 個班，會全部列出，並寫出學分分布。
- **追問**：「那它在星期幾上課？」會接著上一輪的課；上一輪有多門課時會反問是哪一門。
- **比較與衝堂**：「749446 和 743463 有沒有衝堂？」「吳周駿和蔡明志的程式設計概論有沒有衝堂」「比較這兩門」。同名課有多個班時不猜，列出選項請學生指定。
- **我的課表**：回答下方「＋ 加入課表」，右上角「我的課表」顯示週課表（衝堂標紅）、總學分、「比較這幾門」。沒登入時只存在這次瀏覽，重新整理就會清空；登入後存在帳號裡。
- **登入／註冊（選用）**：右上角「登入／註冊」，email 註冊要輸入寄到信箱的驗證碼；有忘記密碼、記住我（30 天）。登入後課表和問答紀錄存到帳號（每學期分開），換電腦也看得到。
- **英文提問**："Electives with 3 or more credits on Friday evening" 等，由規則轉成中文條件（不靠 LLM，離線也能用）；英文老師姓名也可以（「Jing-Tean Sheu」「Professor Sheu」）。
- **中英文介面**：右上角切換；網址加 `?lang=en` 直接開英文版。
- **官方大綱連結**：每個課號都連到 outline.fju.edu.tw 那門課的大綱（中文版 `/1028`、英文版 `/1033`）。
- **顯示全部**：「共 90 門，以下列出 10 門」時可展開完整清單（最多 100 門）。
- **聊天室貼課程清單加入課表**：一行一門（課號、課名、老師、學分、星期、節次任意組合），對到一門直接加、好幾班讓學生選、對不到說查無資料。
- **列表直接加入課表**：課程列表每一列都有「＋ 加入」；上方「🔍 搜尋課程」與我的課表都能搜尋課名／老師／課號、用「沒有期中考／沒有期末考／沒有報告／沒有作業」篩選、一次貼好幾個課號；課表是一般課表（週一到週五 × D1–E4，每節標時間）加條列清單。上方導覽列捲動時固定。
- **深淺色背景**：⋮ 選單切換。⋮ 也有清除對話、重新整理、展示模式、關於。
- **展示模式**：管理者登入後才能開（⋮ 選單或管理者頁面；網址 `?demo=1` 對一般人沒作用），左側顯示系統狀態與示範題組按鈕（擺攤用）。
- **管理者頁面**（12/20）：`.env` 的 `ADMIN_EMAILS` 指定管理者（nicokuo1023@gmail.com）。帳號選單 →「管理者頁面」：看所有帳號、停用／啟用、強制登出、刪除、設／取消管理者；不能鎖掉自己。一般人看不到。

### 系統內部
- **3 個 MCP Server**（stdio）：
  - `course-sql`：`filter_courses`、`list_sections`、`get_course`、`check_assessment`、`compare_courses`、`match_terms`、`outline_contains`（Router 看不到，Verifier 用）
  - `course-search`：`search_courses`（BM25＋bge-m3 向量，RRF 融合，有相關度門檻）、`index_status`
  - `fju-sync`：`sync_status`、`check_outline_updates`、`refresh_course`（要 `confirm=true` 才寫入；Router 看不到，學生問問題不會改到資料）
- **Guard**：偵測提示注入；英文問題先轉中文條件（`src/en_query.py`）。
- **Router agent**（LLM，Llama 3.3 70B）：用 MCP 工具 schema 做原生 tool calling；參數必須出現在問題或資料庫裡（防止 LLM 把「選修」寫成「选成」）；比較／衝堂、追問等由規則處理。
- **Answer agent**（LLM）：只能用工具資料；課程清單和「共 N 門」由系統依工具資料產生，不讓 LLM 自己寫。
- **Verifier agent**（規則，不是 LLM）：逐行核對課號、課名、老師、學分、總數、星期、評量、衝堂說法、「這門課會教 X」（用 `outline_contains` 查大綱）。不通過時先只刪錯的句子；全部不能用才請 Answer agent 重寫一次；再不過就改用資料直接產生的安全回答。
- **離線備案**：Cloudflare 額度用完或沒網路時，自動改用規則路由，回答一樣經過 Verifier。

## 5. 檔案地圖

| 路徑 | 用途 |
|---|---|
| `src/app.py` | System 2 介面（Streamlit）。`streamlit run src/app.py` |
| `src/pipeline.py` | 問答流程：Guard → Router → MCP 工具 → Answer → Verifier |
| `src/router_agent.py` / `answer_agent.py` / `verifier.py` | 三個 agent |
| `src/en_query.py` | 英文問題 → 中文條件 |
| `src/auth.py` | 帳號：註冊、驗證碼寄信、登入、記住我、存課表與問答（`data/users.db`） |
| `src/i18n.py` | 介面中英文字與對照表（**新增文字一定要中英兩份都加**） |
| `src/mcp_hub.py` | MCP client，啟動並連接三個 server |
| `src/mcp_servers/` | 三個 MCP server |
| `src/llm.py` | Cloudflare Workers AI 呼叫、額度用完自動降級 |
| `src/eval_system2.py` / `benchmark_system2.py` / `tune_search.py` | 評估腳本 |
| `tests/test_system2.py` | 自動測試（假 LLM，不需金鑰）；`tests/fixtures/courses_479.db` 是固定的 479 門快照，**測試永遠用它** |
| `courses.db` | 系統用的課程資料庫（12/09 起為 115-1 全校 4,909 門） |
| `fju_list_scraper.py` / `fju_outline_fetcher.py` | 期中的爬蟲 |
| `fju_sync_full.py` | 全校課程同步（可中斷、可續抓） |
| `rag_core.py`、`app.py`（根目錄）、`benchmark.py`、`run_edge_tests.py` | System 1（期中），只拿來對照 |
| `README.md` | 英文完整說明（安裝、執行、結果、限制） |
| `KPI.md` | KPI 與結果 |
| `MCP.md` | MCP 架構與 Verifier 規則（中文） |
| `VERIFICATION_LOG.md` | 缺陷診斷紀錄（含 7 項**人工覆核**清單） |
| `docs/` | 架構圖、評估報告、海報（`docs/poster/` 是原始檔）、備用 Demo 影片 |
| `data/` | 各自電腦產生的檔案（向量索引、問答紀錄、全校同步暫存），**不上傳** |

## 6. 怎麼跑

```bash
cd course-assistant
python3 -m venv .venv && source .venv/bin/activate     # 第一次
pip install -r requirements.txt
cp .env.example .env                                    # 填 CF_ACCOUNT_ID、CF_API_TOKEN（向組長要）

streamlit run src/app.py                 # 學生畫面；?demo=1 展示模式、?lang=en 英文
python tests/test_system2.py             # 166 項，應為「通過 166，失敗 0」
python src/eval_system2.py               # 9 題對照 → docs/eval_system2.md（耗額度）
python src/benchmark_system2.py          # 38 題 → docs/benchmark_system2.md（耗額度）
```

沒有 `.env` 或額度用完時，系統自動以「離線規則模式」執行，介面一樣能用。

### 全校資料同步（進行中）

```bash
python fju_sync_full.py count                       # 試探總數（1 次請求）
python fju_sync_full.py list                        # 清單（已完成：4,909 門）
caffeinate -i python fju_sync_full.py outlines --hours 8   # 大綱，約 6 小時；可 Ctrl+C，下次自動續抓
python fju_sync_full.py status                      # 看進度
python fju_sync_full.py promote                     # 完整度檢查通過才取代 courses.db（舊的自動備份）
python rag_core.py build --incremental              # 補向量索引；額度用完會停，隔天再跑會續建
```

## 7. 待辦

| # | 事項 | 誰 | 期限 |
|---|---|---|---|
| 1 | ~~commit 並 push 12/09 的改動~~（12/10 已 push，a53f8c3） | 郭昭佑 | ✅ |
| 2 | **確認四人分工和貢獻比例**：看 `docs/CONTRIBUTIONS.md`，回答第 3 節的問題（petts9837-svg 是誰、每人實際做什麼、12/18 講哪塊、比例），填第 4 節的表，再抄到 README 和簡報。git 紀錄跟現在 README 的建議版對不起來 | 全員 | 12/18 前（當天評審會問每個人） |
| 3 | **Verification Log 人工覆核**：8 項要組員實際看過再勾，**AI 不可代勾** | 組員 | 1/7 前 |
| 4 | 海報已用 479 門的 12/09 實測數字（標示「479-section data」），系統資料是全校版。組員確認這樣可以 | 全員 | 12/13 前 |
| 5 | **更新簡報、講稿的數字**（KPI、README、VERIFICATION_LOG、海報 12/11 已改）：測試 → **166**；全校資料 eval 9/9（中位數 6.0 秒）、**benchmark 38/38（220 個課號 0 錯，中位數 6.7 秒，12/15）**；資料 4,909 門；新功能：搜尋課程、篩選、列表加入、一般課表。檔案在之前的 Claude 對話裡，要先上傳才能改 | 郭昭佑＋Claude | 12/13 前 |
| 6 | ~~重跑 benchmark~~ 12/15 已跑：38/38（全部 LLM 模式）；README、KPI、VERIFICATION_LOG 已改。**海報 PDF 還是 12/11 的數字**（已送印就不改） | Claude | ✅ |
| 7 | 每人練講稿到 1 分鐘內，照講稿最後的「當天檢查清單」準備。張齊祐、林軒宏的段落在 `docs/DEMO_SCRIPTS.md`；架構和 Live Demo 誰講還沒定 | 全員 | 12/18 |
| 8 | 找 3–5 位同學試用，記下他們怎麼問、哪裡卡住（報告素材） | 全員 | 1/7 前 |
| 9 | **12/18 當天記回饋**：評審、老師、同學說的話和發現的問題記進 `docs/FEEDBACK_1218.md` 第 1 張表，並記下當天早上的 commit（簡報要標架構調整處）；之後修的時候填 Before/After（簡報評分核心） | 全員 | 12/18 起 |
| 10 | 12/18 早上確認 TUF 筆電開著、course.kuocy.com 打得開（備援）；要不要放 `.env` 讓它用 LLM，要考慮公開網址會吃額度 | 郭昭佑 | 12/18 |
| 11 | ~~115-2 下學期資料~~：12/19 抓完、promote、建向量索引、上線 course.kuocy.com | 郭昭佑＋Claude | ✅ |
| 13 | **防呆待修**（12/19–20 檢查，見 WORKLOG 12/20 00:50）：密碼可以一直猜、比較混到不存在課號整個查無資料、比較超過 5 門默默截掉；~~英文問課號查不到、英文「no final exam on Monday」否定範圍錯、「第 99 節」回答矛盾、新問題被當追問~~（12/20 已修）；英文問題 LLM 有時漏掉「選修」條件（12/20 新發現） | nico 決定＋Claude | — |
| 14 | **管理者頁面上線**：TUF `.env` 加 `ADMIN_EMAILS=nicokuo1023@gmail.com`，`git pull`、pm2 重開（要先問 nico） | nico＋Claude | — |
| 12 | **登入功能**：寄件 Gmail 應用程式密碼填進 `.env`（欄位見 `.env.example`）；12/20 已併 main、push，TUF 要更新程式並填 `.env` 才會在 course.kuocy.com 上；第二輪防呆找到的 9 項（WORKLOG 12/20 01:00）要不要修等 nico | nico＋Claude | — |

## 8. 注意事項（一定要看）

**金鑰與額度**
- `.env` 有 Cloudflare 金鑰，**絕對不要 commit**（已在 `.gitignore`）。只上傳 `.env.example`。
- Cloudflare 免費額度每天約 10,000 neurons，**台灣時間早上 8:00 重置**。eval＋benchmark 跑一次會用掉不少；12/18 早上不要先跑測試，把額度留給現場。
- 錯誤訊息出現 429 或「daily free allocation」，代表額度用完，不是金鑰錯；系統會自動切離線模式。
- 不要用多個人的帳號輪流繞過免費額度。

**Git**
- `data/` 整個不上傳（向量索引、問答紀錄、全校同步暫存都在裡面）。
- `courses.db` 是二進位檔，兩個人同時改會無法合併：要改資料的人先講。
- push 前先 `git pull`；別人剛改過 `src/app.py` 或 `src/i18n.py` 的話，先拉下來再改。

**系統規則（改程式前要知道）**
- **「查無資料」規則**：沒資料就只說查無資料，不推薦替代課程、不挑別系的班級回答。
- Verifier 是**規則**，刻意不用 LLM（同一份草稿每次結果一樣，而且可以測試）。
- 改任何 `src/` 程式後要跑 `python tests/test_system2.py`，**全部通過**才 commit。
- 介面新增文字要在 `src/i18n.py` 的中文與英文**兩邊都加**。
- 測試用 `tests/fixtures/courses_479.db` 固定快照，所以 promote 全校資料不會改變測試結果；benchmark 和 eval 則用 `courses.db` 即時計算標準答案。

**Mac／環境**
- 在 zsh 貼指令時，`#` 後面的註解會被當成參數，指令後面不要接註解。
- 先 `cd` 到 course-assistant 再 `source .venv/bin/activate`，不然會用到別的專案的環境。
- 長時間下載要用 `caffeinate -i`，螢幕開著、接電源；蓋上螢幕通常還是會睡眠。
- Streamlit 只在啟動時讀 `.streamlit/config.toml`，改了要重開。

**擺攤當天**
- 備用影片 `docs/Group_05_Demo_Backup.mp4`（80 秒、無聲、離線模式）先存到桌面，程式開不起來就播影片、照稿講。
- 用 `?demo=1` 開展示模式，先按「清除對話」。
- 自己筆電的程式開不起來時，第二個備援是線上版 https://course.kuocy.com（`?demo=1` 一樣可用；架在 TUF 筆電，要開機、接電源、不能睡眠）。有沒有 `.env`（LLM 模式）見 WORKLOG 12/15。
- 評審、同學的回饋當場記到 `docs/FEEDBACK_1218.md`。

## 9. 不在 repo 裡的東西

這些只存在郭昭佑的 Claude 帳號裡。要分享給其他人，或匯出 PDF 放進 `docs/`：
- 期末簡報（Slides，15 頁，英文）
- Demo 講稿（Docs：分工、4 分鐘英文講稿、Extra demos、Q&A、當天檢查清單）

## 10. 更新紀錄

| 日期 | 誰 | 內容 |
|---|---|---|
| 11/27 | 郭昭佑＋Claude | System 2：3 個 MCP server、Router／Answer／Verifier、Streamlit 介面、離線備案；LLM 實測 9/9 |
| 12/04 | 郭昭佑＋Claude | 海報、簡報、講稿、備用影片；修 F8（全英文被當英文系）、T6（期末報告不在評量清單）；介面改版；LLM benchmark 38/38 |
| 12/04 | petts9837-svg | 中英文介面切換 |
| 12/04 | 郭昭佑＋Claude | 比較／衝堂、英文提問、官方大綱連結、顯示全部、資料範圍說明、深色模式、我的課表；85 項測試 |
| 12/05–06 | 郭昭佑＋Claude、petts9837-svg | 架構圖與海報、簡報、講稿、影片補新功能；Router 分辨追問與新問題、否定與複合時間條件；12/06 LLM 實測 eval 9/9、benchmark 38/38 |
| 12/08 | 郭昭佑（未 commit） | `outline_contains` 核對課程內容說法、逐句修正、英文老師姓名、全校同步腳本與 479 門測試快照；126 項測試；開始下載全校大綱 |
| 12/08 | 郭昭佑＋Claude | 新增本檔、`AGENTS.md`、`CLAUDE.md`、`.github/copilot-instructions.md` |
| 12/09 | 郭昭佑＋Claude | LLM 模式重跑 eval 9/9、benchmark 38/38、`tune_search.py`；全校大綱下載完成並 promote（4,909 門，舊檔已備份）；向量索引補建完成（4,909 門）；README、KPI、VERIFICATION_LOG、海報、架構圖改成新數字；介面收錄範圍文字改成全校 |
| 12/11 | 郭昭佑＋Claude | 修 F-04 多門課評量會猜（逐門補查＋Verifier 規則 8–10）、全校資料的課名誤判、清單少列；介面：導覽列固定、列表每列加入課表、課表搜尋與一次貼多個課號、比較後捲到結果、自選要比較的課（最多 5 門）；修 git pull 後介面文字 KeyError；152 項測試；全校 eval 9/9、benchmark 37/38 |
| 12/15 | nico＋Claude | 網站架在 nico 的 TUF 筆電：https://course.kuocy.com（Cloudflare Tunnel＋pm2，程式碼沒改；目前沒 `.env`，離線模式）。細節見 WORKLOG |
| 12/15 | 郭昭佑＋Claude | 依老師繳交公告檢查 repo：分工表草稿（`docs/CONTRIBUTIONS.md`，從 git 紀錄整理，比例待確認）、12/18 回饋紀錄表（`docs/FEEDBACK_1218.md`）、README 安裝步驟；海報 QR 驗證可開；benchmark LLM 模式重跑 38/38；程式沒改 |
| 12/20 | nico＋Claude | 管理者頁面（ADMIN_EMAILS、帳號停用／刪除／強制登出／設管理者）、展示模式只給管理者；261 項測試 |
| 12/20 | nico＋Claude | 登入防呆：擋全空白密碼、忘記密碼不透露信箱有沒有註冊；216 項測試；未 push |
| 12/18 | nico＋Claude | 登入／註冊（email 驗證碼、忘記密碼、記住我、課表與問答存到帳號）；分支 `claude/login-email`，209 項測試；未 push |
| 12/16 | 郭昭佑＋Claude | 分工表依 nico 回覆更新（張齊祐報告與海報、林軒宏報告，其餘待確認）；新增張齊祐、林軒宏 12/18 講稿 `docs/DEMO_SCRIPTS.md` |
| 12/18 | nico＋Claude | TUF 筆電更新到 main 最新版（e723f36）並 pm2 重啟；course.kuocy.com 確認為 LLM 模式、4,909 門。程式沒改，細節見 WORKLOG |
| 12/20 | nico＋Claude | 課表重複加入同一門課會提示（含一次貼多個課號、聊天室貼清單）；183 項測試；未 push |
| 12/19 | nico＋Claude | 115-2 上線 course.kuocy.com（學期切換＋4,576 門＋向量索引）；驗收 179／209 項全過；第一輪防呆檢查。細節見 WORKLOG 12/20 00:50 |
| 12/20 | nico＋Claude | 第二輪防呆檢查（兩學期），新發現 4 個問題記在待辦 #13 |
| 12/20 | nico＋Claude | 修第二輪防呆 4 項：課號問題直接查（上一輪有清單時 LLM 會當課名查）、英文否定範圍、「第 N 節」說明做不到、「課名＋這門課」不當追問；193 項測試（併入 main 後含登入功能共 230 項） |

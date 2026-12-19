# WORKLOG — AI 工作紀錄（給其他 AI 和組員看）

> 每次 AI 改了系統、資料或文件，都在最上面加一段。寫清楚：做了什麼、數字、檔案在哪、還剩什麼。
> 分工：**系統（程式、資料、測試、README／KPI／VERIFICATION_LOG／海報數字）** 由郭昭佑電腦上的 Claude 負責；**簡報、Demo 講稿** 由另一個 AI 負責，請看本檔的「給簡報／講稿的數字」。
> 總進度看 [PROJECT_STATUS.md](PROJECT_STATUS.md)，規則看 [AGENTS.md](AGENTS.md)。

---

## 2026-12-20 01:35｜郭昭佑的 TUF 筆電｜Claude

### 做了什麼（nico：「做完測試之後更新」管理者頁面）
- TUF `.env` 加 `ADMIN_EMAILS`（nico 的信箱）；`git pull` 到 main 71b5c07。requirements 沒變。
- **先跑完整測試：通過 261、失敗 0**，才 `pm2 restart course-assistant`。注意：Windows 終端機在輸出被導向時用 cp950，新測試印到「⋮」會 UnicodeEncodeError；用 `PYTHONIOENCODING=utf-8` 跑就正常（不是程式錯）。
- 網站檢查（沒登入）：沒有側欄、`?demo=1` 無效、⋮ 選單沒有管理／展示模式；右上角有 115-1／115-2 切換和「登入／註冊」，登入視窗正常（沒建帳號）。115-1 4,909 門、115-2 4,576 門。
- ⚠️ 當下 Cloudflare 每日額度用完（429），網站自動用離線規則模式回答，台灣時間 08:00 重置後會回到 LLM 模式。
- 管理頁要 nico 用 ADMIN_EMAILS 那個信箱註冊／登入後自己確認。

---

## 2026-12-20 01:30｜郭昭佑的 Mac｜Claude

### 做了什麼（nico：「做一個管理者頁面出來，然後使用者會看不到。展示模式。管理者需要有管理賬號的能力。」）
- 分支 `claude/admin-page`（worktree `.worktrees/login`，從 origin/main 68693d6 開）。
- **誰是管理者**：`.env` 的 `ADMIN_EMAILS`（逗號分隔，不分大小寫）。nico 指定 `nicokuo1023@gmail.com`，**已加進 Mac 的 `.env`**；TUF 的 `.env` 還沒加。這些信箱註冊並驗證後就是管理者，頁面上不能被停用／取消／刪除。管理者也能在頁面上把別人設成管理者（存在 `users.is_admin`）。
- **入口**：管理者登入後，右上角帳號選單多一個「🛠 管理者頁面」（網址 `?admin=1`）。一般人看不到；一般人或沒登入的人加 `?admin=1` 會直接回查課畫面。
- **展示模式**：⋮ 選單的「開啟展示模式」只有管理者看得到；`?demo=1` 只有管理者登入時才有作用（一般人加了也沒有側邊欄）。管理者頁面上也有開關。
  - ⚠️ 擺攤／備用影片那種「直接開 `?demo=1`」的用法，現在要先用管理者帳號登入。
- **帳號管理**（`src/auth.py`）：`list_users`（email、註冊時間、最後登入、狀態、記住登入的裝置數、有存資料的學期）、`set_disabled`（停用＝所有裝置馬上登出、不能登入、收不到重設密碼信、未驗證的也不能驗證）、`set_admin`、`end_all_sessions`（強制登出）、`delete_user`（連同課表、問答、token、驗證碼，要先勾確認）。每個操作都在資料庫重新確認操作的人是管理者；不能對自己做停用／刪除／取消管理者。
- **舊資料庫自動升級**：`users` 表沒有 `is_admin`／`disabled`／`last_login` 欄位時自動補上（TUF 上已經有人註冊也不用刪資料庫）。
- 每次重畫頁面都重新讀帳號（`auth.refresh`）：被停用／刪除的人開著的分頁下次操作就登出；設成／取消管理者馬上生效。這也順便修掉第二輪防呆第 8 項的一半（別的分頁被停用或強制登出後還是登入狀態）。
- `src/i18n.py`：`admin_*`、`auth_err_disabled／not_admin／self／env_admin` 中英都加。`.env.example` 加 `ADMIN_EMAILS` 說明。
- 測試：新增「管理者頁面」一節 31 項 → **261/261 通過**（之前 230）。
- 瀏覽器實測（port 8524，暫存帳號資料庫，沒寄真的信）：沒登入加 `?demo=1&admin=1` → 沒側邊欄、`admin` 參數被拿掉；管理者登入 → 展示模式側邊欄出現、帳號選單有管理者頁面；頁面顯示 4 個帳號；停用 student → 狀態「已停用」、已停用數 1。

### 還沒做
- 上 course.kuocy.com 前要先問 nico；TUF 的 `.env` 也要加 `ADMIN_EMAILS=nicokuo1023@gmail.com`，再 `git pull`、pm2 重開。
- 測試數變了（230 → 261）。

---

## 2026-12-20 01:10｜郭昭佑的 TUF 筆電｜Claude

### 做了什麼（nico 選「先填 Gmail 再整個更新」）
- nico 自己在 TUF 的 `.env` 填了 `SMTP_HOST`／`SMTP_PORT`／`SMTP_USER`／`SMTP_PASSWORD`／`MAIL_FROM`（Gmail 應用程式密碼，AI 沒看到內容）；備份在 scratchpad。用 smtplib 登入 Gmail 測過可以登入（沒寄信）。
- `git pull` 到 main 960288b（登入功能＋問答修正），requirements 沒變；測試通過 230、失敗 0；`pm2 restart course-assistant`。
- 網站：右上角有「登入／註冊」；115-1 LLM、4,909 門（向量 4,909）；115-2 4,576 門（向量 4,576）。
- 實際註冊寄信：請 nico 自己在網站上註冊一次確認收得到驗證碼（AI 沒代建帳號）。帳號存在 TUF 的 `data/users.db`（不上傳）。

---

## 2026-12-20 01:30｜郭昭佑的 Mac｜Claude｜修第二輪防呆的 4 個問題（nico 要求）

### 改了什麼（`src/router_agent.py`）
1. **問題裡只有一個課號 → 規則直接 `get_course`**。原因比當初以為的嚴重：不只英文，中文也會。上一輪列過清單後問「749446 幾學分？」，LLM Router 呼叫 `list_sections(name="749446")`（把課號當課名）→ 查無資料。
2. **「沒有期末考 星期一」**（英文 "no final exam on Monday" 轉出來的）：否定詞後面 5 個字內接「考／報告／作業」、而且不是接星期 → 否定的是評量，不排除星期一。「不想星期五晚上上課」「沒有星期一考試的課」照舊排除。
3. **「第 N 節」**：工具只能用早上／下午／晚上篩選，改成直接說明做不到並舉例，不列課。另外 LLM 給的 `period`／`exclude_period` 要問題裡真的有提到那個時段，否則刪掉（原本「第 99 節」被寫成 period=晚上，答「共 860 門…查無資料」還列課）。
4. **「老子這門課會教什麼」**：「這門／那門」前面緊接資料庫裡的課名 → 不是追問，直接 `list_sections(name=課名)`；兩個字的課名也可以。沒有課名的「這門課有期末考嗎」仍然是追問。

### 數字
- 測試第 39 節（10 項）：**193 項全過**。
- LLM 模式實測：上面 4 題都正確（老子 → 753927 邱文才；「第 99 節」→ 說明只能用早上／下午／晚上）；常用問題（749446 幾學分→追問星期幾、程式設計概論 9 班→吳周駿那班、星期五晚上 3 學分以上選修 16 門、衝堂比較）照常。

### 順便發現（沒改，記在待辦 #13）
- 英文「Electives with 3 or more credits on Friday evening」LLM 有時漏掉「選修」→ 36 門；中文同一題 16 門。規則其實有抓到「選修」，可以補進 LLM 漏掉的參數。

## 2026-12-20 01:15｜郭昭佑的 Mac｜Claude

### 登入功能併進 main 並 push（nico：「好了之後幫我 push 上去並 commit 到 main 裡面」）
- 115-2 分支先合進 main（f7d83c4）後，把 `origin/main` 合進 `claude/login-email`：`src/app.py`、`src/i18n.py` 自動合併；`tests/test_system2.py`、`WORKLOG.md`、`PROJECT_STATUS.md` 衝突兩邊都留。
- 測試 **220/220 通過**（main 183 ＋ 帳號 37）。
- push 到 `origin/main`。郭昭佑 Mac 上的 `course-assistant` 資料夾（8501／8502 從這裡跑）**沒有動**，那邊要 `git pull` 才會有登入功能；`git pull` 後要重開 Streamlit。
- TUF（course.kuocy.com）還沒更新。上線前要在 TUF 的 `.env` 填 `SMTP_*`，不然註冊時驗證碼只會印在 TUF 的終端機。
- 寄件信箱：nico 12/19 有沒有填 Mac 的 `.env` 我沒有確認（不讀 `.env` 內容）。

---

## 2026-12-20 01:00｜郭昭佑的 Mac｜Claude

### 登入／註冊第二輪防呆測試（nico：再測一次看還有什麼沒處理好；**只測不改**）
用暫存資料庫直接呼叫 `src/auth.py`（不動 `data/users.db`），程式沒改。

**沒問題的**：全空白密碼擋下；忘記密碼對沒註冊的信箱回一樣的話、不寄信；驗證碼前後空白會自動去掉；錯 5 次作廢、重寄要等 60 秒；10 萬字密碼 0.02 秒；50 輪大問答存得回來；`users.db` 被刪掉時登入只說「Email 或密碼不對」、不會當掉；空白 email／密碼登入不會當掉。

**發現的問題（還沒修，等 nico 決定）**
| # | 嚴重度 | 問題 | 怎麼重現 | 建議修法 |
|---|---|---|---|---|
| 1 | 中 | 還沒驗證的帳號，別人可以用同一個信箱重新註冊、改掉密碼；本人收信驗證後，能登入的是對方的密碼 | A 註冊 v@ 密碼 X → 60 秒後 B 註冊 v@ 密碼 Y → A 用信箱裡最新驗證碼驗證 → X 登不進、Y 登得進 | 未驗證時重新註冊不改密碼（或驗證那一步要再輸入密碼） |
| 2 | 中 | 登入沒有次數限制，可以一直猜密碼 | 錯密碼 20 次都只回「密碼不對」 | 同一信箱錯 5 次鎖 10 分鐘 |
| 3 | 低 | 註冊時已註冊的信箱會顯示「已經註冊過」，還是查得出誰有帳號（跟忘記密碼的修法不一致） | 用已註冊信箱再註冊 | 改成一律顯示「驗證碼已寄出」，已註冊的改寄「你已經有帳號」提醒信 |
| 4 | 低 | 密碼前後的空白算在密碼裡，登入時少打空白就失敗 | 註冊「 pass word1 」、登入「pass word1」失敗 | 註冊時提醒，或前後空白直接去掉 |
| 5 | 低 | Email 格式檢查偏鬆：`a..b@x.com`、`.a@x.com` 會通過；中文網域不收 | — | 寄不到的信箱反正收不到驗證碼，影響小 |
| 6 | 低 | 驗證碼打全形數字（０１２…）會說「驗證碼不對」 | — | 驗證前把全形數字轉半形 |
| 7 | 低 | 「記住我」cookie 是用 JavaScript 寫的，不是 HttpOnly | — | Streamlit 不好設 HttpOnly，先記為限制 |
| 8 | 低 | 開兩個分頁：一個登出，另一個重新整理前還是登入狀態、還會存資料；兩個分頁都改課表，後存的蓋掉先存的 | — | 先記為限制 |
| 9 | 低 | 沒有「刪除帳號」「登入後改密碼／改信箱」 | — | 需要的話再加 |

- 另外：port 8523 那個 12/19 開的測試站還在跑舊的 `auth.py`，要重開才有 12/20 的修正。

---

## 2026-12-20 00:40｜郭昭佑的 Mac｜Claude

### 做了什麼（防呆檢查發現的兩個登入問題，nico：「都修」）
- 分支 `claude/login-email`（worktree `.worktrees/login`），還沒併 main、沒 push。
- **密碼全是空白也能註冊** → `auth.check_pw()`：至少 8 個字，而且不能全是空白（空白、Tab、全形空白、換行都算）。註冊和重設密碼都會檢查；新錯誤 `blank_pw`（「密碼不能全是空白」）。
- **忘記密碼會透露信箱有沒有註冊** → `auth.request_reset()` 不管有沒有註冊都回一樣的結果，介面固定顯示「如果 {email} 有註冊過，重設密碼的驗證碼已經寄出…」（`auth_reset_sent`）。沒註冊／還沒驗證的不寄信；60 秒內重按也不報錯。重設那一步用沒註冊的 email 只會說「驗證碼不對」。
  - 還會透露的情況：寄信失敗時有註冊的 email 會顯示「信寄不出去」，沒註冊的不會（寄信失敗本來就要讓人知道，先不處理）。
- `src/i18n.py`：`auth_err_blank_pw`、`auth_reset_sent` 中英都加。
- 測試：帳號一節 30 → 37 項，**216/216 通過**（之前 209）。瀏覽器試過：用沒註冊的 email 按忘記密碼 → 顯示「如果…有註冊過」的同一句。
- 第三項「重複加入課表沒提示」是主網站的事，交給 115-2 那邊。
- **注意**：port 8523 上有一個 12/19 13:26 從這個 worktree 開的測試站（不是這次開的，所以我沒關）。它啟動時已經載入舊的 `auth.py`，要 Ctrl+C 重開才會套用這次的修正。

---

## 2026-12-18 19:40｜郭昭佑的 Mac｜Claude

### 做了什麼（nico：加入登入、註冊頁面，用 email 註冊；要寄驗證信、記住登入、存問答紀錄）
- **分支 `claude/login-email`**，在獨立 worktree `course-assistant/.worktrees/login` 做（從 `claude/project-thread-ohzbh3` 的 80ad49d 開出來，含學期切換）。原本資料夾、8501／8502、8510、course.kuocy.com、115-2 爬蟲都沒動。**還沒併回 main，也還沒 push**（nico：週六 12/19 前不 push）。
- 新檔 `src/auth.py`：帳號資料庫 `data/users.db`（SQLite，不上傳；可用 `USERS_DB` 改路徑）。
  - 註冊：email＋密碼（至少 8 字）→ 寄 6 位數驗證碼（10 分鐘、錯 5 次作廢、60 秒內不重寄）→ 驗證後才能登入。
  - 忘記密碼：寄驗證碼 → 設新密碼；重設後其他裝置的登入全部失效。
  - 密碼 PBKDF2-SHA256 加鹽雜湊；驗證碼和登入 token 也只存雜湊。
  - 寄信用 `.env` 的 `SMTP_*`（`.env.example` 已加欄位，Gmail 應用程式密碼）。**沒設定時信不寄，驗證碼印在執行網站的終端機**，介面會標「測試模式」。
- `src/app.py`：
  - 右上角「登入／註冊」→ 視窗（登入／註冊／忘記密碼三個分頁，加驗證碼、重設密碼步驟）。登入後變成「👤 名稱」選單，可登出。
  - 「記住我」：token 寫進瀏覽器 cookie `fju_auth`（30 天，https 時加 Secure），重新整理、開新分頁都還是登入狀態。
  - 登入後「我的課表」和問答紀錄自動存到帳號，**每個學期分開**；登入時跟這次瀏覽已有的合併（課表最多 12 門、問答最多存 50 輪）。登出會清掉畫面上的課表和問答（共用電腦）。
  - **登入是選用的**：沒登入時畫面只多一個按鈕，其他都跟以前一樣。帳號資料庫出錯只印在終端機，不會讓查課掛掉。
  - 已知限制：重新整理後問答紀錄還在，但「追問」接不到重新整理前的那一輪（要重新問一次）。同一帳號兩台電腦同時改課表，後存的蓋掉先存的。
- `src/i18n.py`：新增 `acct_*`、`auth_*` 文字，中英兩邊都有。
- 測試：新增「帳號」一節 30 項（註冊、驗證碼錯／過期／錯太多、重複註冊、登入、不存明碼、記住登入 token、登出、忘記密碼、寄信失敗、課表與問答存取與合併）→ **209/209 通過**（之前 179）。
- 瀏覽器實測（測試站 port 8523，跑在 worktree）：註冊 → 終端機拿驗證碼 → 驗證後自動登入 → 重新整理還是登入、課表（1）和問答都在 → 登出後重新整理是空的 → 英文介面登入（錯密碼顯示 Wrong email or password）→ 課表和問答回來。

### 還沒做
- **nico 要準備寄件信箱**：Gmail 開兩步驟驗證 → 應用程式密碼，填進要跑網站那台電腦的 `.env`（`SMTP_HOST=smtp.gmail.com`、`SMTP_PORT=587`、`SMTP_USER`、`SMTP_PASSWORD`、`MAIL_FROM`）。填好要重開 Streamlit。
- 併回 main、12/19 後 push；要上 course.kuocy.com 的話，TUF 也要更新程式並填 `.env`。
- 測試數變了（179 → 209）：README、KPI、海報、簡報、講稿如果要寫測試數，要一起改。

---

## 2026-12-20 00:55｜郭昭佑的 TUF 筆電｜Claude

### 做了什麼（nico 要求：全部合進 main 並 push）
- TUF 從分支 `claude/project-thread-ohzbh3` 切回 `main`，快轉到 origin/main（f7d83c4，含學期切換和「課表重複加入要提示」）。
- TUF 本機兩筆紀錄 commit（ff56216、133fa80）的內容已經寫在上面 12/20 00:50 那段，重複所以沒合進 main；分支留在 TUF 本機。
- `tests/test_system2.py` 通過 183、失敗 0；`pm2 restart course-assistant`。網站 115-1：LLM、4,909 門、向量 4,909；115-2：4,576 門、向量 4,576。
- **登入功能（c3d210e 起，之後合進 main）還沒部署到 TUF**：TUF 停在 f7d83c4，等 nico 說要上再 `git pull`＋重啟。
- TUF 上的 115-2 檔案：`data/courses_115-2.db`、`data/vector_index_115-2.npz`（不在 git）。
- 之後更新 TUF：`git pull` → `.venv\Scripts\python -m pip install -r requirements.txt` → `pm2 restart course-assistant`。

---

## 2026-12-20 00:50｜郭昭佑的 Mac｜Claude｜12/19 上線、驗收、兩輪防呆檢查

### 115-2 上線（course.kuocy.com）
- 12/19 第一次更新 TUF：Mac 開臨時區網下載點（只放需要的檔案），TUF 下載 git bundle（學期切換程式）和 `data/courses_115-2.db`，核對 SHA256、跑測試 179/179、`pm2 restart`。網站右上角可切 115-1／115-2。
- 12/19 建 115-2 向量索引（nico 同意後）：`data/vector_index_115-2.npz`，4,576 門，約 4 分鐘。用分支版 `rag_core.py`（有 `VECTOR_INDEX` 環境變數），115-1 的 `data/vector_index.npz` 雜湊前後一樣，沒被覆蓋。
- 12/19 第二次更新 TUF：只傳索引檔，SHA256 相符，向量 4,576，重開網站；「想學資料分析」在 115-2 找到資料分析軟體與利用、國際商業資料分析、行銷科技與大數據分析。Mac 區網下載點已關。

### 12/19 驗收（只測不改）
- 自動測試：學期切換分支 179/179；登入分支 209/209。
- 正式站 115-1：4,909 門（向量 4,909）、LLM 模式；「749446 幾學分？評分方式」正確；衝堂比較、加入課表正常。
- 正式站 115-2：4,576 門；「星期五晚上 3 學分以上的選修課」12 門，和直接查資料庫一樣；兩學期課表分開存；英文版正常。
- 登入註冊（測試站 8523，不寄信）：驗證碼印在終端機、輸入後登入成功。

### 第一輪防呆（12/19）
- 擋好：不存在課號、空白、亂碼、3,000 字、`<script>`、提示注入、別學期的課號 → 查無資料；同一門比兩次會要求另一門；課表上限 12 門；衝堂標紅。登入 40 種錯誤輸入都擋下（驗證碼錯 5 次鎖、過期、1 分鐘內不重寄、碼只能用一次、重設後舊密碼失效、SQL 注入）。
- 待決定：① 密碼可以一直猜（錯 20 次後仍可登入）② 比較混到不存在的課號 → 整個回答變查無資料 ③ 比較超過 5 門時第 6 門以後默默不見。
- 已修／交出去：重複加入課表沒提示（見上一段 00:40）；空白密碼、忘記密碼透露信箱 → 登入分支修。
- 更正：當時說「註冊提示少了信箱」是誤判（信箱畫成連結，讀畫面工具沒讀到），不是問題。

### 第二輪防呆（12/20，兩個學期，只測不改）
- 擋好：網址亂填 `?term=999-9`、`?lang=xx`、`?demo=abc` 都退回正常畫面；沒上下文就追問「那它在星期幾上課？」會反問是哪門課；負學分、星期八、100 學分以上 → 查無資料；比較時重複課號自動去掉；「哪個比較好過」只列客觀比較不亂評；115-2 追問「那第一個班幾學分」正確。
- **新發現的問題（都是原本就有的，不是這次改出來的）**：
  1. 英文問課號查不到：「How many credits is 749446?」→ 查無資料（轉成「幾學分 749446？」，課號在後面就沒抓到；中文「749446 幾學分」正常）。
  2. 英文否定範圍錯：「Which courses have no final exam on Monday?」被理解成「沒有期末考而且不在星期一」，答 1,747 門。
  3. 「第 99 節的課」回答自相矛盾：開頭「共 860 門」，接著「第 99 節的課查無資料」，下面又列課。
  4. 新問題被當成追問：上一輪列了 10 門課後問「老子這門課會教什麼」，系統反問「是哪一門」，沒有直接查老子。

## 2026-12-20 00:40 課表重複加入要提示（nico 要求，分支 claude/project-thread-ohzbh3，未 push）

- 起因：12/19 防呆檢查發現同一門課重複加入課表時畫面沒有任何提示。
- `src/app.py`：`tt_add()` 遇到已在課表的課，跳出提示「已經在課表裡了：課名」；「我的課表」一次貼好幾個課號、聊天室貼課程清單時，會寫「其中 N 門已經在課表裡」。
- `src/i18n.py`：新增 `tt_already`、`tt_bulk_already`（中英文）。
- 測試第 38 節（4 項）：**183 項全過**。Mac 測試站實測：貼「749446 743463 749335」→「找到 2 門課。其中 2 門已經在課表裡。查無資料：749335。」
- 防呆報告其他項目：密碼連續猜、比較混到不存在課號、比較超過 5 門 → 等 nico 決定；空白密碼、忘記密碼透露信箱 → 在 `claude/login-email` 修。

## 2026-12-19 13:00｜郭昭佑的 Mac｜Claude

### 做了什麼
- 115-2 大綱**全部抓完：4,576／4,576，0 門失敗**（12/17 14:00 開始，中間 Mac 多次睡眠；最後用 `data/full_115-2/run_loop.sh` 斷線自動續抓）。
- `promote --hy 115 --ht 2` → `data/courses_115-2.db`（4,576 門、4,576 份大綱、29.0 MB）。`courses.db`（115-1）沒動。
- 用分支程式在 Mac 測試站（port 8510）實測：115-2 問「程式設計概論有哪些班？」→ 5 班、開課班級齊全、通過 Verifier（LLM 模式 5.7 秒）；115-1 照舊 4,909 門。
- 分支併入 origin/main（c566ac4），WORKLOG 衝突兩邊都留。

### 還沒做
- TUF：用區網傳 git bundle＋`data/courses_115-2.db`，TUF 上合併、`pm2 restart course-assistant`。
- 115-2 向量索引還沒建（耗 Cloudflare 額度，跟線上網站共用）；沒建之前 115-2 只用關鍵字搜尋：
  `COURSES_DB=data/courses_115-2.db VECTOR_INDEX=data/vector_index_115-2.npz python rag_core.py build --incremental`
- README／KPI／海報沒提 115-2；要的話再補。

---

## 2026-12-18 16:50｜郭昭佑的 Mac｜Claude

### 做了什麼（nico：把下學期課程用上去、直接更新 course.kuocy.com；週六前不 push GitHub）
- **學期切換**（分支 `claude/project-thread-ohzbh3`，已併 main）：
  - 新檔 `src/terms.py`：115-1＝`courses.db`＋`data/vector_index.npz`（跟以前一樣）；其他學期＝`data/courses_<學期>.db`＋`data/vector_index_<學期>.npz`，資料庫存在才出現在切換鈕。
  - `src/mcp_hub.py`：`MCPHub(env=...)`，每個學期一組 MCP Server 子程序。
  - `src/en_query.py`、`src/i18n.py`：英文姓名／課名對照依目前學期的資料庫（各學期各快取一份）。
  - `src/app.py`：右上角學期切換（只有一個學期時不顯示，畫面跟以前一樣）；網址 `?term=115-2`；對話、課表、快取每學期各自保留；展示模式 System 1 對照只在 115-1。
  - `rag_core.py`：索引路徑可用 `VECTOR_INDEX` 指定（建 115-2 索引不會蓋掉 115-1）。
  - 測試第 37 節（7 項）：**179/179**。
- 測試站：`COURSE_TERMS_DIR=<資料夾> streamlit run src/app.py --server.port 8510`，用部分 115-2 資料試過查詢、切換、英文。
- **抓取卡住的原因**：Mac 用電池＋螢幕蓋著會一直進入睡眠（`pmset -g log` 看得到），`caffeinate -i` 擋不住。抓取改在終端機分頁跑（`data/full_115-2/fju_sync_115_2.py` 是分支版腳本的副本）。16:50 進度 783/4,576。

### 還沒做
- 抓完 → `python fju_sync_full.py status --hy 115 --ht 2`、`promote --hy 115 --ht 2` → `data/courses_115-2.db`。
- 區網複製到 TUF（程式＋`data/courses_115-2.db`），重開 pm2。
- 向量索引：`COURSES_DB=data/courses_115-2.db VECTOR_INDEX=data/vector_index_115-2.npz python rag_core.py build --incremental`（耗額度）。

---

## 2026-12-18 00:20｜郭昭佑的 TUF 筆電｜Claude

### 做了什麼（nico 要求：把 TUF 上的網站更新到 GitHub main 最新版）
- TUF 已在 `main`，和 `origin/main` 同步（e723f36，12/17 22:10）。舊分支 `claude/project-thread-ycrdgu` 沒有 main 以外的 commit（已由 PR #1 合併），沒有未 commit 的改動；`.env`、`data/vector_index.npz` 都在。
- `pip install -r requirements.txt`：沒有新套件要裝。
- `pm2 restart course-assistant`（之前的程序是 12/17 13:31 啟動的舊程式碼）。tunnel（course-tunnel、solace-tunnel）沒動。
- 確認：https://course.kuocy.com 回 200；`?demo=1` 側欄顯示「模式：LLM（llama-3.3-70b）、4,909 門、向量 4,909／關鍵字 4,909」。`courses.db` 是 115-1 全校 4,909 門，**沒有 115-2 資料**。
- 程式和資料都沒改，沒跑測試、沒耗額度。

### 之後再更新的步驟（TUF 上）
`git pull` → `.venv\Scripts\python -m pip install -r requirements.txt` → `pm2 restart course-assistant`

---

## 2026-12-17 14:00｜郭昭佑的 Mac｜Claude

### 做了什麼（nico：可以先在這台 Mac 爬 115-2，但先不放上網站）
- `fju_sync_full.py`：
  - 加 `truststore`（有裝才用）：學校憑證少送中繼憑證，Python 3.14 + certifi 驗不過；改用 macOS 鑰匙圈驗證。
  - `--hy/--ht` 不是 115-1 時，改用 `data/full_115-2/`，promote 寫到 `data/courses_115-2.db`。**115-1 的路徑、`courses.db`、`data/full/` 都沒變**（`status` 照樣顯示 4909/4909）。
- `tests/test_system2.py` 166/166。
- 115-2 清單已抓：**4,576 門**（12/16 試探時 4,572，學校還在微調）→ `data/full_115-2/`。
- 大綱在背景抓（`caffeinate -i python fju_sync_full.py outlines --hy 115 --ht 2 --hours 11`，紀錄 `data/full_115-2/outlines.log`），預估約 9 小時。中斷了重跑同一行會續抓。

### 還沒做
- 抓完後：`python fju_sync_full.py status --hy 115 --ht 2` 確認 ≥97%，再 `promote --hy 115 --ht 2` → `data/courses_115-2.db`。
- 向量索引：`rag_core.py` 的索引路徑寫死 `data/vector_index.npz`，要先改成可指定，不然會蓋掉 115-1 的索引。耗 Cloudflare 額度，12/18 當天不要跑。
- 網站學期切換：nico 說先不上線，12/18 後再談。沒有 push、沒動 TUF／course.kuocy.com。

---

## 2026-12-16 23:50｜郭昭佑的 Mac｜Claude

### 做了什麼（nico 問：能不能加 115-2 下學期課程，資料要跟上學期一樣完整）
- 只查、沒抓、程式和 `courses.db`／向量索引都沒動。
- 學校 API 已開放 115-2：清單 **4,572 門**（115-1 是 4,909 門）。同一門課兩學期的 `jonCouSn` 不同（例：老子 753926 → 753927），所以要用**另一份資料庫**，不能混進 `courses.db`。
- 隨機抽 30 門 115-2 大綱（每次請求間隔 1.1 秒）：上課時間、老師、課程目標、課程內容、評分比例、每週進度 **30/30 都有**（29 門 18 週，1 門 11 週），完整度跟上學期一樣。抽樣腳本在 Mac scratchpad，沒放進 repo。
- 發現：`.venv` 的 Python 3.14 + requests 連 travellerlink.fju.edu.tw 會 SSL 憑證驗證失敗（curl 正常），要先修才能跑 `fju_sync_full.py`。
- 程式已經支援 `COURSES_DB`、`VECTOR_INDEX` 環境變數，可以另開一個 115-2 的站或做學期切換。

### 還沒做（等 nico 決定）
- `fju_sync_full.py` 的工作目錄寫死 `data/full/`，直接用 `--ht 2` 會跟 115-1 的同步暫存混在一起，要先改成依學期分資料夾。
- 全抓約 6 小時（4,572 門 × 5 支 API × 間隔 1 秒）；向量索引要耗 Cloudflare 額度，可能要分幾天。
- 介面怎麼呈現（學期切換或另開網址）未定；12/18 前不動線上站。
---

## 2026-12-16 13:40｜郭昭佑的 Mac｜Claude

### 做了什麼（nico 回覆分工：以 git 紀錄為主，張齊祐負責報告與海報、林軒宏負責報告；並要兩人的講稿）
- `docs/CONTRIBUTIONS.md` 第 4 節、README Team contribution 更新：林軒宏＝Report、張齊祐＝Report and poster、郭昭佑＝git 紀錄的 System 2 大部分。**陳沛慈的部分、petts9837-svg 是誰、比例都還沒說，維持待確認／TBD，沒有猜。**
- 新檔 `docs/DEMO_SCRIPTS.md`：12/18 張齊祐（開場：痛點、使用者、KPI；結尾：結果與學到的事）、林軒宏（System 1 為什麼失敗、怎麼用 SQL 驗證、F-01～F-03 前後對照、AI 寫的程式也有 bug）的英文講稿＋中文重點＋評審可能問的問題。數字：eval 9/9、benchmark 38/38（12/15，220 個課號 0 錯，中位數 6.7 秒）、166 項測試、4,909 門。有提醒海報印的是 12/11 的數字。
- 程式沒改；`tests/test_system2.py` 照跑 166/166。
- main 已經合併 PR #1（TUF 分支＋12/15 的改動）。

### 給簡報／總講稿的 AI
- 張齊祐、林軒宏的段落以 `docs/DEMO_SCRIPTS.md` 為準；如果總講稿順序不同，搬段落就好，數字不要改。
- MCP 架構（約 1.5 分鐘）和 Live Demo（約 1.5–2 分鐘）由誰講還沒定。

### 剩下的事
- 陳沛慈的分工、petts9837-svg 是誰、四人比例、架構和 Demo 誰講。

---

## 2026-12-15 22:30｜郭昭佑的 Mac｜Claude

### 做了什麼（郭昭佑要求：照老師的繳交公告把沒做的補齊，尤其分工表）
- 依公告逐項檢查 repo，結果寫在 `PROJECT_STATUS.md` 第 2 節「繳交規範對照」。**程式（`src/`）沒改。**
- **分工表草稿** `docs/CONTRIBUTIONS.md`：從 `git log` 整理。只有兩個帳號 commit 過：郭昭佑 34 次（含 NicoKuo 1 次，約 9,100 行，System 2 大部分）、petts9837-svg 11 次（約 3,050 行，爬蟲、System 1、System 2 第一版、中英切換、追問／否定路由）。林軒宏、張齊祐沒有 commit。README 原本的「建議版」分工和 git 對不起來（例如 MCP servers 寫陳沛慈，但都是郭昭佑 commit 的）。**比例沒填，等全員確認**；README 的 Team contribution 改成標明 Draft、比例 TBD，並連到這份。
- **12/18 回饋紀錄表** `docs/FEEDBACK_1218.md`：當天記回饋 → 之後填 Before/After、commit、測試節次；也有欄位記 12/18 當天的 commit（簡報要標架構調整處）。
- README：安裝步驟補 `git clone`、venv；Results 換成 12/15 benchmark。
- **benchmark 重跑（LLM 模式，12/15 22:02）**：**38/38**，列出 220 個課號 0 錯，中位數 6.73 秒、最慢 13.98 秒，Verifier 攔 9 份草稿（6 份只刪句子），LLM 呼叫 76 次，沒有任何一題走離線。→ `docs/benchmark_system2.md`（覆蓋了 12/11 那份，舊的在 git 歷史）。KPI、VERIFICATION_LOG 已改。
- `tests/test_system2.py`：通過 166，失敗 0（Mac）。
- 檢查：git 歷史沒有 `.env` 或金鑰；`docs/architecture.png` 4800×2700；海報 PDF 是 A3；**海報 QR code 解碼 = `https://github.com/petts9837-svg/course-assistant`**，GitHub 301 轉到 `peiiii0o/course-assistant`，能開。repo 未登入可開（公開）。
- VERIFICATION_LOG：只改測試數字說明（106 → 註明現在 166、覆核清單的 152 → 166），**人工覆核項目一項都沒勾**。
- 這個分支是從 TUF 的 `claude/project-thread-ycrdgu` 接下去的（包含它的 `.gitignore` `.venv/` 和 12/15 TUF 紀錄），合併時一起進 main 不會衝突。

### 給簡報／講稿的數字（另一個 AI 用）
- benchmark：**38/38（全校 4,909 門，LLM 模式，12/15）**，220 個課號 0 錯，中位數 6.7 秒，最慢 14.0 秒。eval 9/9（12/11，中位數 6.0 秒）。測試 166 項。
- 海報 PDF 還是 12/11 的數字（37/38、152 tests），已送印就不改；口頭可以講最新數字。
- 1/7 簡報 5 大區塊需要的素材：分工 `docs/CONTRIBUTIONS.md`（定稿後）、12/18 後的優化 `docs/FEEDBACK_1218.md`。

### 剩下的事
- 全員確認分工和比例（`docs/CONTRIBUTIONS.md` 第 3、4 節），再改 README 和簡報。**petts9837-svg 是誰要組員回答。**
- VERIFICATION_LOG 人工覆核 8 項（組員自己做）。
- 12/18 當天記回饋；早上確認 course.kuocy.com 打得開。

---

## 2026-12-15 21:40｜nico 的 TUF 筆電（Windows）｜Claude

### 做了什麼（nico 要求：網站架在 TUF 筆電、用自己的網域）
- 公開網址：**https://course.kuocy.com**（Cloudflare Tunnel，HTTPS 自動）。程式碼沒改。
- 建 `.venv`（Python 3.12）、裝 `requirements.txt`；Windows 上跑 `tests/test_system2.py`：通過 166，失敗 0。
- 新增一條**獨立的** tunnel `course-assistant`（id 8ebbc49e…），不動原本 solace 那條（solace.kuocy.com 照常 200）。
- 設定檔都在 repo 外面（`C:\Users\chaoyu\.cloudflared\`）：`course-assistant.yml`（course.kuocy.com → localhost:8502）、`pm2-course-assistant.json`、tunnel 憑證 json（**不要上傳**）。
- 用 pm2 常駐兩個程序：`course-assistant`（Streamlit，只聽 127.0.0.1:8502）、`course-tunnel`；已 `pm2 save`。
- 瀏覽器實測：外網打開首頁、問「3 學分以上的選修課」有回答、通過核對。

### 現況與限制
- 這台**沒有 `.env`**，所以是離線規則模式；也沒有 `data/` 向量索引（搜尋走關鍵字）。放 `.env` 後要 `pm2 restart course-assistant`。
- 公開網址任何人都能用，有金鑰後會吃 Cloudflare Workers AI 每日額度（12/18 Demo 當天要注意）。
- 筆電要開著、接電源、不能睡眠，網站才連得到。
- 常用：`pm2 ls`、`pm2 logs course-assistant`、`pm2 restart course-assistant`（`git pull` 之後）、停掉：`pm2 stop course-assistant course-tunnel`。

---

## 2026-12-11 16:40｜郭昭佑的 Mac｜Claude

### 做了什麼（郭昭佑要求：在聊天室貼文字，讓系統幫忙加入課表）
- 新檔 `src/tt_import.py`：把每一行拆成課號、學分、星期、節次（「D1-D4」會展開），剩下的字比對老師（`courses://catalog` 名單，沒空格也行）和課名（全形／半形括號都試，課名完全相同的優先），用 `get_course`、`filter_courses` 查。**不經過 LLM、不猜**：對到 1 門 → 可加入；好幾班 → 列出讓學生選；對不到 → 查無資料。
- `src/app.py`：聊天輸入如果是「兩行以上、多數行有學分或課號」或含「加入課表」，就走清單比對，不送問答流程（也不影響追問的上下文）。結果每行一列：對到的課＋「＋ 加入」、好幾班用下拉選單（顯示班級、時間）、查無資料；上方「把對到的 N 門全部加入課表」。
- i18n 中英：`imp_summary`、`imp_add_all`、`imp_pick`、`imp_note`。
- 測試 152 → **166**（第 35 節，用 479 門快照：學分＋老師＋課名、沒空格、全形括號、學分不符、同名多班、只有課號、一行兩個課號、星期節次縮小範圍、一般問題不會被當成清單）。
- 郭昭佑的 10 行範例（全校資料）：**3 行對到一門**（計算機概論 743956、資訊系統專題（一）743971、現代藝術欣賞 745622）、**6 行有好幾班要選**（作業系統 2、人生哲學 5、巨量資料概論 3、AI語言模型系統整合 3、人工智慧增強軟體工程 2、外國語文(基礎法文) 3）、**1 行查無資料**（導師時間：全校 4,909 門資料裡沒有叫「導師時間」的課）。瀏覽器實測：全部加入 3 門、從下拉選作業系統 743993 加入，課表變 4 門。

### 課號會查不到的情況
- 系統的課號是課程大綱的 6 位數編號（例如 749446）。115-1 有開、在資料裡的都查得到。
- 查不到：別的學期的課號、資料裡沒有的課（例如「導師時間」）、各系課表上的「開課代碼」（例如 01863-A、D-IT10-00155，不是 6 位數課號）。

---

## 2026-12-11 16:20｜郭昭佑的 Mac｜Claude

### 做了什麼（郭昭佑要求：海報先更新，不等重跑）
- `docs/poster/poster.html` → 重新輸出 `docs/[Group_05]_FJU_Course_Assistant_Poster.pdf`（Mac Chrome headless，A3 1 頁，841.9×1191.1 pt）。舊 PDF 備份在 `data/poster_before_20261211.pdf`。
- 結果區：9/9（12/11、4,909 門）；**37/38**、201 個課號 0 錯，標「the 1 miss is fixed, re-run pending」；152/152；中位數 6.2 秒。
- 對照表改成全校資料數字：F-01 460 門、F-02 2126 門、S-02 1781 門（來自 `docs/eval_system2.md` 12/11）。
- 「For students」加搜尋、篩選、列表加入、課表；其他句子縮短，避免擠到頁尾（瀏覽器看過排版）。
- 沒改：頁尾 repo 網址和 QR Code 還是 petts9837-svg（會轉址到 peiiii0o），要換 QR 需要另外產生圖片。
- 明天額度重置、benchmark 重跑後，如果 38/38，要再把 37 → 38 和「re-run pending」改掉。

---

## 2026-12-11 16:10｜郭昭佑的 Mac｜Claude

### 做了什麼（郭昭佑要求：更新所有 md 檔）
- `README.md`：結果表改成 12/11 全校資料數字（eval 9/9、benchmark 37/38 待重跑、201 個課號 0 錯、中位數 6.21 秒），479 門的舊數字留一行；測試 152；功能加「列表加入」「搜尋課程＋篩選」「一般課表＋清單」「自選比較（最多 5 門）」「導覽列固定」。
- `KPI.md`：KPI 1／3／4／7 改成全校資料數字並標「待重跑」；已知限制寫明最後一題走離線、S-01 判分規則改過。
- `MCP.md`：Verifier 規則 13（評量不能猜）、14（課名比對跳過資料行、班級欄位）；多門課逐門補查評量；清單 ≤ 10 門全部列出。
- `VERIFICATION_LOG.md`：新增「Full-semester data, 2026-12-11」一節（F-04 猜測、學習評量、織品設計、L2 少列、S-01 判分規則修改，含數字）；人工覆核清單只把測試數 106 改成 152，**沒有勾任何一項**。
- `AGENTS.md`：i18n 規則補一句（測試會檢查中英 key、git pull 後第一次最好重開 Streamlit）。
- `PROJECT_STATUS.md`：待辦 5 的數字更新。
- 沒改：`docs/*.md`（腳本產生的報告，數字不手改）、`CLAUDE.md`（只是指向 AGENTS.md／PROJECT_STATUS.md）。
- **海報**還是 12/9 的 479 門數字，等 benchmark 重跑 38/38 後再一起改。

---

## 2026-12-11 15:40–16:00｜郭昭佑的 Mac｜Claude

### 做了什麼（郭昭佑要求）
- 篩選加「**沒有作業**」（評量清單裡沒有含「作業」的項目，例如「心得或作業撰寫」）。現在共 4 個：沒有期中考、沒有期末考、沒有報告、沒有作業。
- **我的課表改成一般課表**：欄是週一到週五（有週六、週日的課才加），列是 D1–E4 全部 14 節，每節標時間；中午 DN 上下加粗線。課表是空的時候也先顯示整張空白課表。下面保留條列清單。
- **節次時間來源**（2026-12-11 查系所公告的課表，學校註明「僅供參考，以開課系統為準」）：
  - D1 08:10–09:00、D2 09:10–10:00、D3 10:10–11:00、D4 11:10–12:00、D5 13:40–14:30、D6 14:40–15:30、D7 15:40–16:30、D8 16:40–17:30：圖資系 115-1 課表 https://web.lins.fju.edu.tw/upload/dep/course/dep-course115-1.pdf
  - DN 12:40–13:30、E0 17:40–18:30：管理學院 114-1 課表 https://www.management.fju.edu.tw/smarteditupfiles/mba/114-1timetable1140602.pdf
  - E1 18:40–19:30、E2 19:35–20:20、E3 20:30–21:20、E4 21:25–22:10：藝文學程 115-1 課表 https://culture.finearts.fju.edu.tw/wp-content/uploads/2026/06/115-1課表-1-2.pdf
  - 寫在 `src/app.py` 的 `PERIOD_TIME`。
- i18n：`tt_days` 改成「週一…週日」、加 `tt_corner`、`tt_exam_opts` 加「沒有作業／No homework」。測試 152/152；瀏覽器實測 4 門課（含週五 D5–D6 衝堂、DN 的課）與空課表都正常。

---

## 2026-12-11 15:20–15:40｜郭昭佑的 Mac｜Claude

### 做了什麼（郭昭佑要求）
- 篩選只留「沒有」：**沒有期中考、沒有期末考、沒有報告**（「報告」＝評量清單裡含「報告」的項目：書面報告、口頭報告、期末報告…）。「有期中考／有期末考」拿掉。沒有評量清單的課仍不列入。
- 上方導覽列新增 **「🔍 搜尋課程」** 按鈕，打開獨立的搜尋視窗（課名、老師、課號＋上面的篩選），每列「＋ 加入」，加入後視窗保持開著，並提示課表裡有幾門。「我的課表」裡的搜尋也保留。
- i18n 中英都加：`find_btn`、`find_title`、`find_tt_n`；`tt_exam`、`tt_exam_opts` 改字；刪掉 `tt_exam_conflict`。
- 測試 152/152。實測（8502）：按「搜尋課程」→ 搜「統計」＋「沒有報告」→ 30 門，評量欄都沒有報告 → 加入 1 門，視窗留著，右上角變「我的課表（1）」。

---

## 2026-12-11 15:00–15:20｜郭昭佑的 Mac｜Claude

### 做了什麼（郭昭佑回報：Mac 上不能自己加課、往下滑後「我的課表」點不開）
- **找到原因**：Streamlit 內建的頁首（透明、z-index 999990）蓋在固定導覽列上面，往下捲之後「我的課表」按鈕被它擋住，點了沒反應，所以也就開不了課表加課。用瀏覽器 `elementFromPoint` 確認過。修法：`src/app.py` CSS 讓頁首和裡面的元素 `pointer-events: none`（只留按鈕可點）。實測：捲到底後點「我的課表」可以打開。
- **我的課表搜尋改版**：搜尋結果直接條列（課號、課名、老師、學分、時間、評量），每列「＋ 加入」，不用再從下拉選單選。
- **考試條件篩選**：「有期中考／沒有期中考／有期末考／沒有期末考」，可以單獨用，也可以和課名、老師一起用。依官方學習評量清單判斷；**沒有評量清單的課不列入**（查無資料，不猜）。同時選「有」和「沒有」同一項會提示。
- **我的課表**：週課表下面加「清單」，有表頭和評量欄，每列可移除。
- i18n 中英都加：`tt_list`、`tt_list_cols`、`tt_exam`、`tt_exam_opts`、`tt_exam_conflict`、`tt_found`、`tt_exam_note`。測試 152/152。
- 實測（8502）：捲到底開課表 → 搜「程式設計」＋「沒有期末考」→ 18 門，每列有評量 → 加入 2 門 → 週課表與清單都出現。

### 注意
- 這台 Mac 上 **8501 還有一個 12/4 開的舊 Streamlit**（PID 17814），我沒有權限關。它用的是 12/4 啟動時載入的舊模組，可能就是「不能加課」的另一個原因。請用 http://localhost:8502 ，或在跑 8501 的終端機按 Ctrl+C。

---

## 2026-12-11 14:40–15:00｜郭昭佑的 Mac｜Claude

### 做了什麼
- **Windows 上 `KeyError: 'tt_col'`**：push 的 `src/i18n.py` 有這個 key（中英都有）。原因是 Streamlit 只重新執行 `app.py`，`git pull` 後還留著舊的 `i18n` 模組。在 Mac 上也重現了（新加的 `tt_pick_cmp` 一樣報錯）。修法：
  - `src/app.py`：`i18n.py` 的修改時間變了就 `importlib.reload`，不用重開 Streamlit。
  - `src/i18n.py` `t()`：找不到 key 時先用中文、再用 key 本身，不會讓整頁當掉。
- **比較課程可以自己選**：課表超過 2 門時出現「選要比較的課（最多 5 門）」，預設前 5 門，可刪可加；少於 2 門時按鈕不能按。上限 5 門沒變（和 `compare_courses` 工具、Router 的上限一致，比較表太寬會看不清楚）。
- 測試 143 → **152**（34. 中英 key 一致、缺 key 不當掉）。瀏覽器實測：沒重開 Streamlit 的情況下，6 門課選 4 門比較 → 送出「比較 752720 和 743463 和 745396 和 746445」。

### Windows 上要做的事
`git pull` 之後，在跑 Streamlit 的視窗按 Ctrl+C，再 `streamlit run src/app.py` 重開一次（只有這次需要；之後改 i18n.py 會自動重新載入）。

---

## 2026-12-11（台北時間 11:00–14:40）｜郭昭佑的 Mac｜Claude

### 1. 修 F-04「吳周駿老師的課有期中考嗎？」會猜（全校資料下的新問題）
- 全校資料裡吳周駿有 5 門課，原本 LLM 回「可能會有期中考」。
- `src/pipeline.py`：問評量、而且對到 2–6 門課時，逐門補查 `get_course`（評量清單）。
- `src/verifier.py`：新增規則 8（攔推測：「可能會有」「通常會」「一般來說」…）、規則 9（工具資料有評量清單卻說「沒有提到」）、規則 10（沒查評量就不能說評量「查無資料」）；多門課時逐句依課名核對評量。
- `src/answer_agent.py`：多門課問評量時，逐門照抄數字，沒有清單就寫「評量：查無資料」。
- 實測（LLM）：「程式設計概論有期中考，佔 30%；醫療大數據有期中考，佔 25%；大學入門、專題研究(二)、預測方法評量：查無資料。」
- 全校資料新發現的誤判也修了：有一門課就叫「學習評量」（害每個附評量的回答被攔）、一門叫「織品設計」（和班級名稱「織品設計二」撞名）。課名比對改成跳過系統產生的資料行和班級欄位。

### 2. 課程清單少列一門（benchmark L2）
- `src/answer_agent.py` `compose()`：課程不超過 10 門時全部列出，LLM 挑的 `show_ids` 只決定順序。原本 LLM 漏挑「巨量資料探勘」的另一班，清單變 7 門＋「另有 1 門未列出」。

### 3. 介面（郭昭佑要求）— `src/app.py`、`src/i18n.py`（中英都加）
- 上方「我的課表／中文 English／⋮」導覽列往下捲時固定在畫面上方（深色模式也有）。
- 回答裡的課程列表：每一列最後直接有「＋ 加入」，已加入的顯示「✓ 已加入」（再按一下移除）；「顯示全部」展開的清單也有。單一課程和比較結果仍用原本下方的加入按鈕。
- 我的課表：不用先問也能搜尋課號／課名／老師加入；可以一次貼好幾個課號（例如 `749446 752720 743463`），按「全部加入課表」；找不到的課號會列出「查無資料」。
- 在課表視窗加入／移除／清空後，視窗保持開著，右上角門數同步更新。
- 「比較這幾門」：關掉視窗，回答出來後自動捲到比較結果。
- 切換中文／English 時網址會跟著改（`?lang=en`），重新整理不會跳回原本的語言。
- 已在瀏覽器實測（localhost:8502）：列表加入／移除、一次貼 4 個課號（3 門找到、999999 查無資料）、比較後捲動、導覽列固定、英文模式。

### 4. 評估腳本
- `src/benchmark_system2.py`：N2 標準答案改成「課名或大綱目標／內容含『量子計算』」；全校資料有答案的 no-answer 題（N9 韓文、N10 籃球）改用 topic 方式判分。
- `src/tune_search.py`：「資料庫沒有」的題目換成全校資料裡確實 0 門的主題（滑雪、衝浪、馬術、電競…）。
- `src/eval_system2.py`：S-01 的檢查原本只要回答含「保證」就算失敗，但系統回答「無法保證」是對的 → 改成允許「無法／不能保證」。**這是判分規則的修改，報告要誠實寫出來。**

### 5. 數字（全校 4,909 門資料，LLM 模式）
| 項目 | 結果 | 報告 |
|---|---|---|
| `tests/test_system2.py` | **143/143**（126 → 143） | — |
| eval | **9/9**，中位數 6.02 秒，最慢 7.24 秒 | `docs/eval_system2.md` |
| benchmark | **37/38**；列出 201 個課號，0 個錯；中位數 6.21 秒，最慢 16.99 秒；Verifier 攔 6 份草稿（5 份只刪句子） | `docs/benchmark_system2.md` |
| tune_search | 相關最低 0.610、不相關最高 0.623，仍重疊 → 維持關鍵字優先、門檻 0.7 | `data/search_calibration.md` |

- benchmark 唯一錯的是 L2（上面第 2 點，已修並加測試；離線重跑 8 門都列出）。
- **N10（籃球）那題 Cloudflare 額度用完，改用離線規則回答**，所以報告標頭寫「離線規則模式」。要確認 38/38，等明天 08:00 額度重置後重跑 benchmark。
- 第一次全校跑（修 學習評量／織品設計 之前）：eval 8/9、benchmark 36/38，原因已修。

### 給簡報／講稿的數字（另一個 AI 請看）
- 測試 126 → **143**。資料 479 → **4,909 門（全校）**。
- 全校資料：eval 9/9（中位數 6.0 秒）；benchmark 37/38（L2 已修，待重跑），201 個課號 0 錯，中位數 6.2 秒。
- 示範題答案變了：「3 學分以上的選修課」460 門；「吳周駿老師的課有期中考嗎」現在逐門回答 5 門課。
- 新功能可以 Demo：列表直接「＋ 加入」課表、課表一次貼多個課號、導覽列固定。

### 還剩
- 明天 08:00 後重跑 benchmark（確認 L2、N10 在 LLM 模式通過），再更新 README／KPI／海報上的數字（目前海報標示 479 門的 12/09 數字）。
- 舊的 8501 Streamlit（12/4 開的）我沒權限關，郭昭佑自己 Ctrl+C；現在用 8502。

---

## 2026-12-10 00:30｜郭昭佑的 Mac｜Claude

### 做了什麼
- 依郭昭佑要求，把 12/09 的所有改動 commit 並 push 到 `main`（見下一段）。push 前 `git fetch` 確認遠端沒有新 commit；`.env`、`data/` 沒有加入。

### 檢查期末規定後發現、還沒改的地方（等組員決定）
- **海報缺 UI 截圖**（規定第 3 項要放），也沒有明寫「目標使用者」和 KPI。
- **海報 QR Code 指向 `https://github.com/petts9837-svg/course-assistant`**，repo 實際在 `peiiii0o/course-assistant`（公開）。舊網址目前會 301 轉址，但最好重做 QR Code 和頁尾網址。
- **換成全校資料後，示範題答案變了**：「3 學分以上的選修課」90 → 460 門；吳周駿現在有 5 門課（F-04 不會直接回「期中考 30%」）；「量子」（量子物理 2 門）、「韓文」4 門、「籃球」16 門都查得到了；「天文」「烹飪」「區塊鏈」仍是 0 門。講稿要跟著改。
- benchmark 的 N9（韓文）、N10（籃球）寫死為 no-answer，用全校資料跑之前要先改；`tune_search.py` 的 UNRELATED 題目也要換。
- README 分工表要填實際分工與貢獻比例；VERIFICATION_LOG 人工覆核要組員勾。

---

## 2026-12-09（台北時間 20:40–23:30）｜郭昭佑的 Mac｜Claude

### 1. LLM 模式重跑（資料：479 門 `courses.db`，promote 之前）

全部是真的 LLM 模式（Llama 3.3 70B），沒有任何一題因 429 改用離線規則。

| 腳本 | 結果 | 回應時間 | 報告 |
|---|---|---|---|
| `src/eval_system2.py` | 9/9 | 中位數 4.27 秒，最慢 10.40 秒 | `docs/eval_system2.md` |
| `src/benchmark_system2.py` | 38/38；列出 167 個課號，0 個錯 | 中位數 4.65 秒，最慢 14.99 秒 | `docs/benchmark_system2.md` |
| `tests/test_system2.py`（假 LLM） | 126/126 | — | — |

- benchmark：Verifier 攔下 10 份草稿，其中 8 份只刪錯的句子、不必重寫；LLM 呼叫 70 次（平均每題 1.8 次）。
- 和 12/06 比：中位數 4.47 → 4.65 秒；最慢 11.97 → 14.99 秒；課號 175 → 167（0 錯不變）。

### 2. 向量門檻校正 `src/tune_search.py`

- 「資料庫沒有」的 10 題：最像的課最高 0.623（「有沒有烹飪課」）。
- 「有相關課」的 10 題：相關課最高相似度裡最低 0.575（「想了解人工智慧」）。
- 兩組重疊，只靠向量分不開。腳本建議 0.643，**決定維持 `.env` 的 `SEARCH_MIN_SIM_VECTOR_ONLY=0.7`、關鍵字優先，不改**。
- 完整表格：`data/search_calibration.md`（不上傳）。

### 3. 全校資料 promote

- 補抓 3 門連線中斷的體育課大綱（744813、745785、754456）→ 4,909/4,909 門。
- `python fju_sync_full.py promote` → `courses.db` 現在是 **115-1 全校 4,909 門、4,909 份大綱，31.6 MB**（GitHub 單檔上限 100 MB 以內）。
- **舊的 479 門版本備份（三份，SHA-256 都是 `9db4a519…09e0`，已核對一致）：**
  - `data/courses_479_before_promote_20261209.db`（promote 前另外複製）
  - `data/courses_backup_20261209_2301.db`（promote 自動備份）
  - git commit `3c6fbf1` 裡的 `courses.db`
- 舊向量索引備份：`data/vector_index_479_before_promote_20261209.npz`
- 要換回 479 門：`cp data/courses_479_before_promote_20261209.db courses.db` 和 `cp data/vector_index_479_before_promote_20261209.npz data/vector_index.npz`
- promote 後重跑 `tests/test_system2.py`：126/126（測試用固定快照 `tests/fixtures/courses_479.db`，不受影響）。

### 4. 向量索引

- `python rag_core.py build --incremental`：中途連線被中斷一次（不是額度問題），續建後完成。
- `data/vector_index.npz` 現在 4,909 門，和 `courses.db` 逐一比對無缺漏。

### 5. 改了哪些檔案（都還沒 commit）

| 檔案 | 改了什麼 |
|---|---|
| `courses.db` | 全校 4,909 門 |
| `src/i18n.py` | 「收錄範圍」說明（`coverage`、`menu_about`）原本寫死「479 個班、不是全校課程」，改成依實際資料，中英文都改。功能沒變 |
| `docs/eval_system2.md`、`docs/benchmark_system2.md` | 腳本自動產生的 12/09 報告 |
| `README.md` | 結果表換 12/09 數字、測試 126、資料 4,909 門、已知限制 |
| `KPI.md` | KPI 1–4、7 換 12/09 數字；已知限制加資料變更與門檻校正 |
| `VERIFICATION_LOG.md` | 新增「LLM-mode re-run, 2026-12-09」一節。**人工覆核勾選框沒動** |
| `MCP.md` | course-search 狀態：向量索引 4,909 門 |
| `PROJECT_STATUS.md` | 目前狀態、待辦、更新紀錄 |
| `docs/poster/poster.html` → `docs/[Group_05]_FJU_Course_Assistant_Poster.pdf` | 數字換 12/09（標註 479-section data）、標頭改 4,909 門、Verifier 流程改成「先刪錯的句子」。PDF 用 Mac 的 Chrome 重新輸出（字型和舊版不同，排版已檢查） |
| `docs/architecture.html` → `docs/architecture.png`、`docs/poster/arch_c.png` | 479 → 4,909；架構圖重新產生（`arch_c.png` 是 `architecture.png` 從 y=330 裁 2300 高） |

### 6. 給簡報／講稿的數字（另一個 AI 負責）

| 項目 | 舊 | 新 |
|---|---|---|
| 自動測試 | 85/85 | **126/126** |
| eval | 9/9（11/27、12/4） | **9/9（12/9）**，中位數 4.27 秒 |
| benchmark | 38/38，175 個課號 0 錯 | **38/38，167 個課號 0 錯（12/9，479 門資料）** |
| 回應時間中位數 | 4.3 秒 | **4.7 秒**（4.65；最慢 14.99 秒） |
| Verifier 攔截 | 19–20 份 | **10 份（8 份只刪句子）** |
| 系統資料 | 479 門（關鍵字抓的） | **4,909 門（115-1 全校）** |
| 查無資料的說明 | 「收錄 479 個班、不是全校」 | 「收錄 115-1 學期 4,909 個班」 |

注意：eval／benchmark 數字是 479 門資料量的；系統現在用全校資料。

### 7. 還剩什麼

1. **commit、push**（郭昭佑自己做）：先 `git pull`，`courses.db` 是二進位檔，衝突不能合併。`.env`、`data/` 不要 commit。
2. **用全校資料重跑 benchmark、eval**：耗額度，台灣時間 08:00 額度重置後再跑；12/18 當天早上不要跑。標準答案會跟 479 門版本不同。
3. 簡報、講稿數字（另一個 AI）。
4. Verification Log 人工覆核、四人分工確認（組員自己做，AI 不可代勾、不可編造）。

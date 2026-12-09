# WORKLOG — AI 工作紀錄（給其他 AI 和組員看）

> 每次 AI 改了系統、資料或文件，都在最上面加一段。寫清楚：做了什麼、數字、檔案在哪、還剩什麼。
> 分工：**系統（程式、資料、測試、README／KPI／VERIFICATION_LOG／海報數字）** 由郭昭佑電腦上的 Claude 負責；**簡報、Demo 講稿** 由另一個 AI 負責，請看本檔的「給簡報／講稿的數字」。
> 總進度看 [PROJECT_STATUS.md](PROJECT_STATUS.md)，規則看 [AGENTS.md](AGENTS.md)。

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

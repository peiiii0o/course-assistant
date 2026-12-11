# AGENTS.md — 給 AI 助手（Claude、Codex、Copilot、Cursor…）的工作規則

這是輔仁大學「AI 語言模型整合應用」第 5 組的期末專題：**輔大課程大綱選課助理**（Python、Streamlit、FastMCP、SQLite、Cloudflare Workers AI）。

## 開始工作前

1. **先讀 [PROJECT_STATUS.md](PROJECT_STATUS.md)**：目前進度、截止日、待辦、注意事項都在那裡。
2. 再依任務讀 `README.md`（英文完整說明）、`MCP.md`（MCP 架構與 Verifier 規則）、`VERIFICATION_LOG.md`（失敗案例與修正紀錄）。
3. 用 `git status`、`git log -5` 看有沒有別人還沒推上去或剛推上來的改動。

## 溝通

- 跟組員說話用**繁體中文**，簡短、直接；專有名詞可以用英文。
- 程式碼註解用繁體中文；`README.md`、海報、簡報是英文。
- 不確定需求時先問，不要猜。

## 一定要遵守

1. **「查無資料」規則**：資料裡沒有答案時只回答「查無資料」，不推薦替代課程、不拿別系的班級回答、不推測。
2. **Verifier 必須是規則，不能換成 LLM**：同一份草稿每次結果都要一樣，而且要能測試。
3. **改 `src/` 任何程式後，都要跑 `python tests/test_system2.py`，全部通過才能 commit。** 新功能或修 bug 要加測試，重現原本的問題。
4. **不要改壞現有功能**：中文問題、追問、比較／衝堂、英文提問、離線模式、展示模式（`?demo=1`）、中英文切換都要照常運作。
5. **介面新增文字，要在 `src/i18n.py` 的中文和英文兩邊都加。**（測試第 34 節會檢查兩邊的 key 一樣。`app.py` 會在 `i18n.py` 改過時自動重新載入；但 `git pull` 之後第一次，最好還是 Ctrl+C 重開 Streamlit。）
6. **不要 commit**：`.env`（金鑰）、`data/`（向量索引、問答紀錄、全校同步暫存）。
7. **`courses.db` 是二進位檔**：除了 `fju_sync_full.py promote` 和組員明確要求以外，不要改它。測試用的是 `tests/fixtures/courses_479.db`，不要動這份快照。
8. **不要代替組員勾選 `VERIFICATION_LOG.md` 的人工覆核項目**，也不要編造分工、訪談或測試結果。數字一律來自實際執行的報告（`docs/*.md`）。
9. **節省 Cloudflare 額度**：額度每天約 10,000 neurons，台灣時間 08:00 重置。沒有必要不要跑 `eval_system2.py`、`benchmark_system2.py`、`rag_core.py build`。不要用多個帳號輪流繞過額度。
10. 對學校網站（outline.fju.edu.tw）的請求要保持每次間隔至少 1 秒，不要平行狂打。

## 改完之後

- 把做了什麼、數字有沒有變、還剩什麼，寫進 `PROJECT_STATUS.md` 的「目前狀態」「待辦」「更新紀錄」，並在 `WORKLOG.md` 最上面加一段詳細紀錄（檔案、數字、備份位置、剩下的事）。
- 數字變了（測試數、benchmark、回應時間）的話，提醒組員：`README.md`、`KPI.md`、海報（`docs/poster/poster.html`）、簡報、講稿也要一起更新。
- commit 訊息用英文、一句話說清楚改了什麼。push 前先 `git pull`。

## 常用指令

```bash
source .venv/bin/activate
streamlit run src/app.py                 # ?demo=1 展示模式、?lang=en 英文
python tests/test_system2.py             # 不需金鑰
python src/eval_system2.py               # 耗額度
python src/benchmark_system2.py          # 耗額度
python fju_sync_full.py status           # 全校資料同步進度
```

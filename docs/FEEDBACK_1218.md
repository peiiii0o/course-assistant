# 12/18 Demo Fair Feedback and Fixes (Before → After)

> 給 1/7 期末簡報第 3 區塊「12/18 發表會後之系統優化成果」（評分核心）用。
> **12/18 當天**：每聽到一個回饋或發現一個問題，就在第 1 張表加一列（誰說的、原話、當時問了什麼）。來不及打字就先拍照或錄音，回家再補。
> **修的時候**：在第 2 張表寫 Before／After，證據放 `docs/feedback/`（截圖檔名用編號，例如 `FB-03_before.png`），並附 commit 和測試節次。
> 只記實際發生的事，不要事後補編；沒修的也要留著，寫原因。

## 1. Feedback log (filled in on 12/18)

| ID | From (judge / teacher / peer group / team) | What they said or found (quote if possible) | Question or action that showed it | Type (bug / wrong answer / UX / missing feature / explanation) | Priority (high / mid / low) |
|---|---|---|---|---|---|
| FB-01 | | | | | |
| FB-02 | | | | | |
| FB-03 | | | | | |

## 2. Before → After (filled in while fixing, 12/19 – 1/7)

| ID | Before (screenshot / log) | Change | After (screenshot / log) | Commit | Test (`tests/test_system2.py` section) | Status |
|---|---|---|---|---|---|---|
| FB-01 | | | | | | open |

Status: `open`, `fixed`, `won't fix (reason)`.

## 3. Numbers to re-check after fixes

改完之後要重跑、並更新 README／KPI／簡報的數字：

- `python tests/test_system2.py` (no API key)
- `python src/eval_system2.py` and `python src/benchmark_system2.py` (LLM mode, uses the daily Cloudflare quota; run once at the end, not after every fix)

## 4. Architecture changes since 12/18

簡報第 2 區塊要「標註與 12/18 發表會版本相比之調整處」。12/18 的版本 = 當天早上的 commit：＿＿＿＿＿＿（當天記下 `git log -1 --format=%h`）。之後架構有改的地方記在這裡：

| Date | What changed in the MCP / agent architecture | Why (feedback ID) |
|---|---|---|
| | | |

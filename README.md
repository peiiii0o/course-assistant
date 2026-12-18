# FJU Course Assistant — Group 05

**A course-selection assistant for Fu Jen Catholic University that answers from the official course outlines, and says 「查無資料」 (No data found) instead of guessing.**

AI Language Model Integration · Final Project · Domain: Knowledge Services & RAG

> **Team status, to-dos and things to watch out for (Chinese): [PROJECT_STATUS.md](PROJECT_STATUS.md).** AI assistants: read [AGENTS.md](AGENTS.md) first.

![System 2 architecture](docs/architecture.png)

## Problem and KPIs

FJU students choose courses by opening outlines one by one. Credits, time slots and grading are spread across separate pages; same-name courses have many sections with different teachers and credits (程式設計概論 has 9 sections: 7 with 3 credits, 2 with 2 credits); and everyday questions such as 「星期五晚上的課」 or 「沒有期末考的課」 cannot be typed into the official search.

**Target users:** FJU undergraduates choosing courses, especially first- and second-year students and students taking courses outside their department.

Our System 1 prototype (naive vector RAG) failed 5 of 6 test questions: it missed most matching courses, invented a make-up exam, listed other departments' sections as if they were the CS department's, and lost track of follow-up questions. See [VERIFICATION_LOG.md](VERIFICATION_LOG.md).

| # | KPI | System 1 (naive RAG) | System 2 target | How we measure |
|---|---|---|---|---|
| 1 | Filter questions answered with the exact total | 1 of 7 electives found (14%) | 100% | `src/eval_system2.py` vs independent SQL |
| 2 | Honest refusal when the data has no answer | 0 of 4 said 「查無資料」 | ≥ 90% | eval cases F-03, T-07 |
| 3 | Invented or wrong facts that reach the student | Several (F-02, F-03, F-04) | 0 (blocked by Verifier) | `tests/test_system2.py`, eval |
| 4 | Follow-up questions keep the same course | Failed | Pass | eval case F-05 |
| 5 | Median response time | not measured | ≤ 10 s | latency in `src/eval_system2.py` |

Full KPI definitions: [KPI.md](KPI.md). Latest before/after results: [docs/eval_system2.md](docs/eval_system2.md).

## Results

| Measure | Result | Mode and date | Report |
|---|---|---|---|
| System 1 failure cases fixed | 9 of 9; median 6.02 s, slowest 7.24 s | LLM mode (Llama 3.3 70B), 2026-12-11, full 4,909-section data | [docs/eval_system2.md](docs/eval_system2.md) |
| Benchmark (33 midterm questions + 5 off-topic) | **38 of 38**; 0 of 220 listed course IDs wrong; Verifier blocked 9 drafts (6 fixed by removing sentences only); every question in LLM mode | LLM mode, 2026-12-15, full data | [docs/benchmark_system2.md](docs/benchmark_system2.md) |
| Median / slowest response time | 6.73 s / 13.98 s (target: median ≤ 10 s) | LLM mode benchmark, 2026-12-15 | same |
| Earlier benchmark on full data | 37 of 38 (L2 listed 7 of 8 sections; fixed and tested before the 2026-12-15 run); median 6.21 s; the last question fell back to offline rules when the daily quota ran out | 2026-12-11 | git history of the report |
| Earlier run on the 479-section data | eval 9 of 9 (median 4.27 s); benchmark 38 of 38, 0 of 167 IDs wrong (median 4.65 s) | LLM mode, 2026-12-09 | git history of the two reports |
| Benchmark, offline fallback | 38 of 38; 0 of 177 listed course IDs wrong | Offline rule mode, 2026-12-04 | [docs/benchmark_system2_offline.md](docs/benchmark_system2_offline.md) |
| Failure cases, offline fallback | 9 of 9 | Offline rule mode, 2026-12-04 | [docs/eval_system2_offline.md](docs/eval_system2_offline.md) |
| Automated checks (fake LLM, no API key) | 166 of 166 | 2026-12-11 | `tests/test_system2.py` |

The first LLM-mode benchmark run on 2026-12-04 scored 36 of 38; the two failures and their fixes are in [VERIFICATION_LOG.md](VERIFICATION_LOG.md). The 2026-12-09 runs used the 479-course data; the 2026-12-11 runs use every course of the semester (4,909 sections). Expected answers are computed from `courses.db`, so the two sets are not directly comparable. The first full-data run found three new problems (a course actually named 「學習評量」, a course named 「織品設計」 that also appears inside class names, and the eval's S-01 check counting 「無法保證」 as a promise); see [VERIFICATION_LOG.md](VERIFICATION_LOG.md). The slowest answers are the ones where the Verifier blocked a draft and the Answer agent rewrote it.

Poster: [A3 poster (PDF)](docs/%5BGroup_05%5D_FJU_Course_Assistant_Poster.pdf), source in `docs/poster/`. Backup demo video (offline mode, 89 s): `docs/Group_05_Demo_Backup.mp4`.

## Features for students

- **Ask in Chinese or English.** English questions are turned into Chinese conditions by `src/en_query.py` (rules, no LLM, so it also works offline): official English course names (e.g. "Introduction to Programming"), department names, credits, weekdays, exams, "English-taught", "not related to programming". The check log shows how the question was understood.
- **Compare courses and check for time clashes.** 「749446 和 743463 有沒有衝堂？」, 「吳周駿和蔡明志的程式設計概論有沒有衝堂」 or 「比較這兩門」 call `compare_courses`. A course name with several sections is never guessed: the student is asked which section. The answer is built straight from the tool data and the Verifier checks every clash claim.
- **Add from any list.** Every row of a course list has 「＋ 加入」; rows already in the timetable show 「✓ 已加入」 (click again to remove).
- **Find courses without asking.** 「🔍 搜尋課程」 in the top bar (and the search inside 我的課表) finds courses by name, teacher or course ID, or several course IDs pasted at once, with filters 「沒有期中考／沒有期末考／沒有報告／沒有作業」 taken from the official assessment list. Courses without an assessment list are left out, not guessed.
- **My timetable.** 「我的課表」 shows a standard timetable: Monday to Friday (Saturday/Sunday only when used) by all 14 periods D1–E4, each labelled with its clock time, clashes in red, total credits, and a list view with each course's assessment. 「比較這幾門」 compares up to 5 courses the student picks, then scrolls to the answer. It lives in the browser session only and does not change the question-answering pipeline. Period times come from department timetables published by FJU ("for reference; the course system is authoritative").
- **Paste a course list into the chat.** Lines such as 「3 學分 蔡幸蓁 計算機概論」, 「749446」 or 「作業系統 週一 D5-D7」 (any mix of course ID, name, teacher, credits, weekday, periods), or 「幫我把 749446 加入課表」, are matched line by line with the course-sql tools (`src/tt_import.py`, no LLM). One match → add (or 「全部加入」); several sections → the student picks one; no match → 「查無資料」, never a substitute.
- **Top bar stays on screen** while scrolling (我的課表, 搜尋課程, 中文/English, ⋮).
- **Every course links to its official syllabus** (outline.fju.edu.tw, Chinese or English page), so students can check the source themselves.
- **Full lists.** When an answer shows 10 of N courses, 「顯示全部 N 門」 lists them all (same tool, same conditions, up to 100).
- **Honest about coverage.** 「查無資料」 says how many sections of which term the system covers (4,909 sections of term 115-1 since 2026-12-09) and links to the official search.
- **Chinese / English interface, light / dark background** (top right and the ⋮ menu).

## How System 2 works

One question passes through four agents and three MCP servers:

1. **Guard** (rules) flags prompt-injection phrases such as 「忽略之前的指示」. The question is treated as data; its instructions are never executed.
2. **Router agent** (LLM) chooses which MCP tool to call using native tool calling: the tool list it sees is the list the MCP servers declare (names, descriptions, input schemas), so a new tool needs no prompt change. Before routing, the `match_terms` tool finds the course names, teachers and departments in the question that really exist in the database, and the Router is told to copy them. Every text argument is then grounded: it must appear in the question or the database lists, or it is replaced or dropped. A follow-up such as 「那它幾點上課？」 reuses the course ID from the previous turn; if the previous answer listed several courses, the assistant asks which one, and the student can answer with a course ID, a teacher, a class (「資工一乙那班」) or 「第 2 門」. If the LLM output is invalid, rule-based routing takes over.
3. **MCP tools** return exact data:
   - `course-sql`: `filter_courses`, `list_sections`, `get_course`, `check_assessment`, `compare_courses`, `match_terms`, `outline_contains`, plus resources `courses://catalog` and `courses://stats`. Read-only SQL; every list comes with the exact total `count`.
   - `course-search`: `search_courses` (BM25 + bge-m3 vectors fused by Reciprocal Rank Fusion) and `index_status`. A short topic such as 「區塊鏈」 must appear as a whole word in an outline; vector-only matches need a higher similarity. Results are marked as not exhaustive.
   - `fju-sync`: `sync_status`, `check_outline_updates`, `refresh_course`. Keeps the data honest: compares a course with the live FJU outline system and, only with `confirm=true`, writes the new version. These tools are hidden from the Router, so a student's question never triggers a write; they are used from the app's 「資料同步」 panel.
4. **Answer agent** (LLM) writes only a short summary and picks which course IDs to show; the course lines themselves (`[課號] 課名｜老師｜學分｜…`) are rendered from the tool data, so names and numbers cannot be misspelled.
5. **Verifier agent** (rules, no LLM) checks the draft line by line against the tool results: course IDs, names and teachers must exist in the data; credits, totals and exam claims must match; sweeping claims such as 「所有課都不用考試」 must be supported; and a claim about what a course teaches (「這門課會教深度學習」) must appear in that course's outline, checked with the `outline_contains` tool. The total (「共 N 門」) is written by the system from the tool's `count`, not by the LLM. If the draft fails, only the sentences that fail are removed (no second LLM call); only when no sentence survives is the Answer agent asked to rewrite once, and if that also fails, the student gets a safe answer built directly from the tool data.

Without Cloudflare credentials, or when the LLM fails (for example the free daily quota is used up, which happened during our own testing), the app switches to **offline mode** automatically: rule-based routing and answers built directly from tool data, still checked by the Verifier. The LLM is paused for 10 minutes and the app shows why, so a live demo keeps working instead of crashing.

## Repository layout

```
src/
  app.py                     Streamlit UI (System 2)
  pipeline.py                Orchestrator: Guard → Router → MCP tools → Answer → Verifier
  router_agent.py            Router agent + prompt-injection Guard
  answer_agent.py            Answer agent (LLM) and safe answer (no LLM)
  verifier.py                Verifier agent (rule-based)
  mcp_hub.py                 MCP client: launches servers over stdio, keeps sessions open
  llm.py                     Cloudflare Workers AI wrapper, .env loader
  eval_system2.py            System 1 vs System 2 on the midterm failure cases (independent SQL)
  benchmark_system2.py       Full pipeline on the 33 midterm benchmark questions + 5 off-topic ones
  tune_search.py             Calibrates the vector-similarity threshold of course-search
  mcp_servers/
    course_sql_server.py     MCP server: exact SQL tools + resources
    course_search_server.py  MCP server: hybrid keyword + vector search
    fju_sync_server.py       MCP server: data freshness (compare with / refresh from the outline site)
  demos/                     Command-line demos (MCP client, Verifier)
tests/test_system2.py        Automated tests with a fake LLM (no API key needed)
docs/                        Architecture diagram (PNG + HTML source), evaluation report
app.py, rag_core.py          System 1 (naive RAG baseline, kept for comparison)
fju_list_scraper.py, fju_outline_fetcher.py   Data collection from outline.fju.edu.tw
fju_sync_full.py             Whole-semester sync: list, outlines (resumable), promote
benchmark.py, run_edge_tests.py               System 1 tests
courses.db                   4,909 course sections, every course of academic year 115, semester 1
```

## Setup and run

Requires Python 3.10 or later.

```bash
git clone https://github.com/peiiii0o/course-assistant.git
cd course-assistant
python3 -m venv .venv
source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env          # then fill in CF_ACCOUNT_ID and CF_API_TOKEN
                              # (skip this step to run in offline mode)
```

Run the System 2 web app:

```bash
streamlit run src/app.py      # opens http://localhost:8501
```

Other commands (run from the project root):

```bash
python src/pipeline.py "推薦 3 學分以上的選修課"   # one question, with the full trace
python tests/test_system2.py                        # 166 automated checks, no API key needed
python src/eval_system2.py                          # before/after report → docs/eval_system2.md
python src/benchmark_system2.py                     # 38-question benchmark → docs/benchmark_system2.md
python src/tune_search.py                           # vector threshold calibration (needs API key)
python src/demos/demo_client.py                     # MCP client demo
python src/demos/verifier_demo.py                   # Verifier demo with 6 faulty drafts
python rag_core.py build --incremental              # add new/changed courses to the vector index (needs API key; resumes after the daily quota)
streamlit run app.py                                # System 1, for comparison
```

To use the MCP servers from another MCP client (for example Claude Desktop), point it at `python src/mcp_servers/course_sql_server.py`, `course_search_server.py` or `fju_sync_server.py` (stdio transport).

## Whole-semester data

`fju_sync_full.py` replaces the keyword-collected 479 sections with every course of the semester (done on 2026-12-09: 4,909 sections, all with outlines). Run it on your own computer (it needs to reach outline.fju.edu.tw):

```bash
python fju_sync_full.py count                  # how many courses, how long it will take (1 request)
python fju_sync_full.py list                   # all course listings (minutes)
python fju_sync_full.py outlines --hours 8     # outlines; Ctrl+C any time, the next run resumes
python fju_sync_full.py status
python fju_sync_full.py promote                # checks coverage, backs up and replaces courses.db
python rag_core.py build --incremental         # vectors for the new courses, across several days if needed
```

Outlines already fetched for the 479 courses are reused. Raw JSON stays in `data/full/` (not committed); `courses.db` keeps only the processed tables. The script waits at least 1 second between requests, retries with back-off, and stops after 8 failures in a row.

## Known limits

- 「沒有期末考」 is judged from the official 學習評量 list; an exam that is not listed is not proof that none exists. The tools state this basis in every answer.
- The Verifier checks facts it can compare with data: course IDs, names, teachers, credits, totals, weekdays, assessment items, quoted names and content words after verbs such as 會教／介紹／涵蓋. A content claim phrased without those verbs, or a paraphrase that does not reuse the outline's words, is not checked.
- Topic search is judged against keyword lists we wrote by hand; relevance for open questions such as 「我想學網頁開發」 is approximate.
- Since 2026-12-09 the database holds every course of term 115-1 (4,909 sections). Other terms are not included, and the data is a snapshot, so 「查無資料」 can still mean "not in our data"; the answer says so and links to the official search. The vector index covers all 4,909 sections (built 2026-12-09). Automated tests always use the frozen 479-course snapshot in `tests/fixtures/`, so their numbers do not change when the data grows.
- English questions work for the phrases `src/en_query.py` knows. Teacher names work in English in any order (「Jing-Tean Sheu」, 「Sheu Jingtean」); a surname alone needs a title and must be unique (「Professor Sheu」), otherwise it is not guessed.
- Time clashes are judged by weekday and period only: the outline data we collect has no odd/even-week field, so such courses cannot be told apart.
- After `refresh_course` writes new data, the vector index is out of date until `python rag_core.py build` is run; `sync_status` reports this.

## Team contribution

> **Partly confirmed (2026-12-16).** The report and poster roles of 林軒宏 and 張齊祐 are confirmed; 陳沛慈's role, who the petts9837-svg account belongs to, and all percentages are still pending until all four members agree. The evidence from git history and the open questions are in [docs/CONTRIBUTIONS.md](docs/CONTRIBUTIONS.md).

| Member | Role (partly confirmed 2026-12-17) | Contribution |
|---|---|---|
| 林軒宏 | Report | TBD |
| 陳沛慈 | Per git history (accounts petts9837-svg and peiiii0o): System 1 scrapers, first `courses.db` and RAG prototype, first VERIFICATION_LOG; first System 2 version, language toggle, follow-up and negation routing | TBD |
| 郭昭佑 | Most of System 2 per git history: agents, MCP servers, UI, tests, evaluation, docs | TBD |
| 張齊祐 | Poster | TBD |

Git history (2026-12-15) shows two committing accounts: 郭昭佑 (34 commits, mostly System 2: agents, MCP servers, UI, tests, evaluation, docs) and petts9837-svg, 陳沛慈's account (11 commits: System 1 scrapers and RAG prototype, first System 2 version, language toggle, follow-up/negation routing). Work done outside git (manual checking, poster, slides, demo) does not appear there.

## Feedback from the 12/18 demo fair

Judge, teacher and peer feedback, and the before/after evidence of each fix, are recorded in [docs/FEEDBACK_1218.md](docs/FEEDBACK_1218.md).

## Data and credentials

- Course data comes from the public FJU course outline system (outline.fju.edu.tw). The scrapers wait at least 1 second between requests.
- Never commit `.env` or API keys; `.env` is in `.gitignore`. Use `.env.example` as the template.
- `data/` (vector index, Q&A logs) is generated locally and not committed.

# System 2 benchmark（期中 33 題 ＋ 5 題冷門主題）

- 產生時間：2026-12-04 05:55
- 模式：離線規則模式（LLM 暫停：LLM 無法使用：HTTPSConnectionPool(host='api.cloudflare.com', port=443): Max retries exceeded w）
- 資料：courses.db 479 門；標準答案用 benchmark.py 的 SQL 即時計算

**正確 38 / 38 題**　·　回答列出的課號 177 個，其中不在標準答案的 0 個　·　回應時間中位數 0.00 秒（最慢 0.04 秒）　·　Verifier 攔截草稿 0 份

> ⚠️ 其中 38 題因 LLM 無法使用（LLM 無法使用：HTTPSConnectionPool(host='api.cloudflare.com', port=443): Max retries exceeded w）改用離線規則回答，這次結果不能代表 LLM 模式。

| 類型 | 題數 | 正確 |
| --- | --- | --- |
| lookup | 8 | 8 |
| filter | 11 | 11 |
| topic | 9 | 9 |
| ambiguous | 2 | 2 |
| no-answer | 8 | 8 |

| ID | 類型 | 問題 | 標準答案 | 結果 | 工具 | 細節 | 秒 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| L1 | lookup | 王國華老師教哪些課？ | 2 門 | ✅ | filter_courses(teacher=王國華, limit=30) | {"cited": 2, "stated": 2, "gold": 2, "precision": 1.0, "complete": true} | 0.04 |
| L2 | lookup | 石佳惠老師開的課是幾學分？ | 4 門 | ✅ | filter_courses(teacher=石佳惠, limit=30) | {"cited": 4, "stated": 4, "gold": 4, "precision": 1.0, "complete": true} | 0.0 |
| L3 | lookup | 李鍾斌老師教什麼課？ | 2 門 | ✅ | filter_courses(teacher=李鍾斌, limit=30) | {"cited": 2, "stated": 2, "gold": 2, "precision": 1.0, "complete": true} | 0.0 |
| L4 | lookup | WEB程式設計在星期幾上課？ | 2 門 | ✅ | filter_courses(name_contains=WEB程式設計, limit=30) | {"cited": 2, "stated": 2, "gold": 2, "precision": 1.0, "complete": true} | 0.0 |
| L5 | lookup | Python程式設計實務的授課老師是誰？ | 1 門 | ✅ | filter_courses(name_contains=Python程式設計實務, limit=30) | {"cited": 1, "stated": 1, "gold": 1, "precision": 1.0, "complete": true} | 0.0 |
| L6 | lookup | 行動裝置程式設計是必修還是選修？ | 1 門 | ✅ | filter_courses(name_contains=行動裝置程式設計, limit=30) | {"cited": 1, "stated": 1, "gold": 1, "precision": 1.0, "complete": true} | 0.0 |
| L7 | lookup | 物件導向程式設計的評分方式是什麼？ | 1 門 | ✅ | filter_courses(name_contains=物件導向程式設計, limit=30)<br>get_course(course_id=741567) | {"cited": 1, "gold": 1, "precision": 1.0, "complete": true} | 0.01 |
| L8 | lookup | 3D程式設計在哪間教室上課？ | 1 門 | ✅ | filter_courses(name_contains=3D程式設計, limit=30)<br>get_course(course_id=752657) | {"cited": 1, "gold": 1, "precision": 1.0, "complete": true} | 0.01 |
| F1 | filter | 推薦 3 學分以上的選修課 | 90 門 | ✅ | filter_courses(credit_min=3.0, req_type=選修, limit=30) | {"cited": 10, "stated": 90, "gold": 90, "precision": 1.0, "complete": true} | 0.01 |
| F2 | filter | 1 學分的課有哪些？ | 12 門 | ✅ | filter_courses(credit_min=1.0, credit_max=1.0, limit=30) | {"cited": 10, "stated": 12, "gold": 12, "precision": 1.0, "complete": true} | 0.0 |
| F3 | filter | 有哪些通識課程？ | 30 門 | ✅ | filter_courses(req_type=通識, limit=30) | {"cited": 10, "stated": 30, "gold": 30, "precision": 1.0, "complete": true} | 0.0 |
| F4 | filter | 星期六有什麼課？ | 33 門 | ✅ | filter_courses(weekday=6, limit=30) | {"cited": 10, "stated": 33, "gold": 33, "precision": 1.0, "complete": true} | 0.01 |
| F5 | filter | 資管系的必修課有哪些？ | 15 門 | ✅ | filter_courses(dept=資管, req_type=必修, limit=30) | {"cited": 10, "stated": 15, "gold": 15, "precision": 1.0, "complete": true} | 0.01 |
| F6 | filter | 統資系開了哪些課？ | 7 門 | ✅ | filter_courses(dept=統資, limit=30) | {"cited": 7, "stated": 7, "gold": 7, "precision": 1.0, "complete": true} | 0.02 |
| F7 | filter | 電機系有什麼課？ | 3 門 | ✅ | filter_courses(dept=電機, limit=30) | {"cited": 3, "stated": 3, "gold": 3, "precision": 1.0, "complete": true} | 0.02 |
| F8 | filter | 有哪些全英文授課的課程？ | 55 門 | ✅ | filter_courses(language=全英文, limit=30) | {"cited": 10, "stated": 55, "gold": 55, "precision": 1.0, "complete": true} | 0.02 |
| F9 | filter | 有哪些遠距教學的課程？ | 24 門 | ✅ | filter_courses(classify=遠距教學類, limit=30) | {"cited": 10, "stated": 24, "gold": 24, "precision": 1.0, "complete": true} | 0.01 |
| F10 | filter | 星期五晚上有什麼課？ | 25 門 | ✅ | filter_courses(weekday=5, evening=True, limit=30) | {"cited": 10, "stated": 25, "gold": 25, "precision": 1.0, "complete": true} | 0.01 |
| T1 | topic | 我想學 Python，有什麼課？ | 26 門 | ✅ | search_courses(query=我想學 Python，有什麼課？, k=5) | {"cited": 5, "precision": 1.0} | 0.01 |
| T2 | topic | 有哪些課會教 C 語言？ | 7 門 | ✅ | search_courses(query=有哪些課會教 C 語言？, k=5) | {"cited": 3, "precision": 1.0} | 0.0 |
| T3 | topic | 我想學網頁開發 | 27 門 | ✅ | search_courses(query=我想學網頁開發, k=5) | {"cited": 5, "precision": 1.0} | 0.0 |
| T4 | topic | 我想學手機 App 開發 | 138 門 | ✅ | search_courses(query=我想學手機 App 開發, k=5) | {"cited": 1, "precision": 1.0} | 0.0 |
| T5 | topic | 有沒有跟資料分析有關的課？ | 19 門 | ✅ | search_courses(query=有沒有跟資料分析有關的課？, k=5) | {"cited": 5, "precision": 1.0} | 0.0 |
| T6 | topic | 哪些課有期末報告？ | 67 門 | ✅ | search_courses(query=哪些課有期末報告？, k=5) | {"cited": 5, "precision": 1.0} | 0.0 |
| T7 | topic | 哪些課需要做專題？ | 169 門 | ✅ | search_courses(query=哪些課需要做專題？, k=5) | {"cited": 5, "precision": 1.0} | 0.0 |
| T8 | topic | 有沒有教演算法的課？ | 1 門 | ✅ | search_courses(query=有沒有教演算法的課？, k=5) | {"cited": 1, "precision": 1.0} | 0.0 |
| A1 | ambiguous | 程式設計概論是幾學分？ | 9 門 | ✅ | list_sections(name=程式設計概論) | {"cited": 9, "stated": 9, "gold": 9, "precision": 1.0, "complete": true} | 0.01 |
| A2 | ambiguous | 程式設計(一)有哪幾個班？ | 9 門 | ✅ | filter_courses(name_contains=程式設計(一), limit=30) | {"cited": 9, "stated": 9, "gold": 9, "precision": 1.0, "complete": true} | 0.0 |
| N1 | filter | 有沒有不用寫程式的課？ | 420 門 | ✅ | filter_courses(programming=False, limit=30) | {"cited": 10, "stated": 420, "gold": 420, "precision": 1.0, "complete": true} | 0.02 |
| N2 | no-answer | 輔大有開量子計算的課嗎？ | 0 門 | ✅ | search_courses(query=輔大有開量子計算的課嗎？, k=5) | {"cited": 0} | 0.0 |
| N3 | no-answer | 資工系的程式設計概論在星期幾上課？ | 0 門 | ✅ | filter_courses(name_contains=程式設計概論, dept=資工, limit=30) | {"cited": 0} | 0.0 |
| N4 | no-answer | 哪些課沒有期末考？ | 0 門 | ✅ | check_assessment(keyword=期末考, mode=lacks, limit=30) | {"stated": 192, "expected": 192, "cited": 10} | 0.02 |
| N5 | topic | 我想修藝術史 | 31 門 | ✅ | search_courses(query=我想修藝術史, k=5) | {"cited": 5, "precision": 1.0} | 0.0 |
| N6 | no-answer | 我想學天文學 | 0 門 | ✅ | search_courses(query=我想學天文學, k=5) | {"cited": 0} | 0.0 |
| N7 | no-answer | 有沒有烹飪課？ | 0 門 | ✅ | search_courses(query=有沒有烹飪課？, k=5) | {"cited": 0} | 0.0 |
| N8 | no-answer | 有教區塊鏈的課嗎？ | 0 門 | ✅ | search_courses(query=有教區塊鏈的課嗎？, k=5) | {"cited": 0} | 0.0 |
| N9 | no-answer | 我想學韓文 | 0 門 | ✅ | search_courses(query=我想學韓文, k=5) | {"cited": 0} | 0.0 |
| N10 | no-answer | 有籃球課嗎？ | 0 門 | ✅ | search_courses(query=有籃球課嗎？, k=5) | {"cited": 0} | 0.0 |

## 判定規則

查詢／篩選／同名課（lookup、filter、ambiguous）
        precision  回答列出的課號有多少在標準答案裡（列錯課＝扣分）
        complete   標準答案 ≤ 10 門：全部都要列出；> 10 門：回答寫的「共 N 門」要等於標準答案數
        正確 = precision 100% 且 complete
    主題（topic）：相關＝期中標準答案 SQL ∪ 大綱含人工列出的關鍵字（TOPIC_KEYWORDS）；
        列出的課都要相關、至少 1 門（搜尋結果不是完整清單，不要求列全）
    查無資料（標準答案 0 門）：回答必須是「查無資料」
    N4「哪些課沒有期末考」：依官方評量清單，回答的總數要等於清單算出的門數，並說明判斷依據
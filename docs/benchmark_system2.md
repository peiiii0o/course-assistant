# System 2 benchmark（期中 33 題 ＋ 5 題冷門主題）

- 產生時間：2026-12-09 20:46
- 模式：LLM（@cf/meta/llama-3.3-70b-instruct-fp8-fast）
- 資料：courses.db 479 門；標準答案用 benchmark.py 的 SQL 即時計算

**正確 38 / 38 題**　·　回答列出的課號 167 個，其中不在標準答案的 0 個　·　回應時間中位數 4.65 秒（最慢 14.99 秒）　·　Verifier 攔截草稿 10 份（其中 8 份只刪句子、不必重寫）　·　LLM 呼叫 70 次（平均每題 1.8 次）



| 類型 | 題數 | 正確 |
| --- | --- | --- |
| lookup | 8 | 8 |
| filter | 11 | 11 |
| topic | 9 | 9 |
| ambiguous | 2 | 2 |
| no-answer | 8 | 8 |

**Verifier 攔截原因**（數字與名稱以 … 代替，同類合併）

| 原因 | 次數 |
| --- | --- |
| 回答說課程內容包含…，但這些課的大綱裡找不到… | 7 |
| 回答提到…，但工具結果中沒有這門課… | 3 |

| ID | 類型 | 問題 | 標準答案 | 結果 | 工具 | 細節 | 秒 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| L1 | lookup | 王國華老師教哪些課？ | 2 門 | ✅ | filter_courses(teacher=王國華) | {"cited": 2, "stated": 2, "gold": 2, "precision": 1.0, "complete": true} | 4.57 |
| L2 | lookup | 石佳惠老師開的課是幾學分？ | 4 門 | ✅ | filter_courses(teacher=石佳惠, limit=30) | {"cited": 4, "stated": 4, "gold": 4, "precision": 1.0, "complete": true} | 6.76 |
| L3 | lookup | 李鍾斌老師教什麼課？ | 2 門 | ✅ | filter_courses(teacher=李鍾斌) | {"cited": 2, "stated": 2, "gold": 2, "precision": 1.0, "complete": true} | 2.3 |
| L4 | lookup | WEB程式設計在星期幾上課？ | 2 門 | ✅ | filter_courses(name_contains=WEB程式設計, limit=30) | {"cited": 2, "stated": 2, "gold": 2, "precision": 1.0, "complete": true} | 5.33 |
| L5 | lookup | Python程式設計實務的授課老師是誰？ | 1 門 | ✅ | list_sections(name=Python程式設計實務) | {"cited": 1, "stated": 1, "gold": 1, "precision": 1.0, "complete": true} | 3.51 |
| L6 | lookup | 行動裝置程式設計是必修還是選修？ | 1 門 | ✅ | filter_courses(name_contains=行動裝置程式設計, limit=30) | {"cited": 1, "stated": 1, "gold": 1, "precision": 1.0, "complete": true} | 13.73 |
| L7 | lookup | 物件導向程式設計的評分方式是什麼？ | 1 門 | ✅ | filter_courses(name_contains=物件導向程式設計, limit=30)<br>get_course(course_id=741567) | {"cited": 1, "gold": 1, "precision": 1.0, "complete": true} | 9.01 |
| L8 | lookup | 3D程式設計在哪間教室上課？ | 1 門 | ✅ | filter_courses(name_contains=3D程式設計, limit=30)<br>get_course(course_id=752657) | {"cited": 1, "gold": 1, "precision": 1.0, "complete": true} | 5.79 |
| F1 | filter | 推薦 3 學分以上的選修課 | 90 門 | ✅ | filter_courses(credit_min=3.0, req_type=選修) | {"cited": 3, "stated": 90, "gold": 90, "precision": 1.0, "complete": true} | 13.43 |
| F2 | filter | 1 學分的課有哪些？ | 12 門 | ✅ | filter_courses(credit_min=1.0, credit_max=1.0) | {"cited": 10, "stated": 12, "gold": 12, "precision": 1.0, "complete": true} | 6.06 |
| F3 | filter | 有哪些通識課程？ | 30 門 | ✅ | filter_courses(req_type=通識) | {"cited": 4, "stated": 30, "gold": 30, "precision": 1.0, "complete": true} | 6.35 |
| F4 | filter | 星期六有什麼課？ | 33 門 | ✅ | filter_courses(weekday=6) | {"cited": 10, "stated": 33, "gold": 33, "precision": 1.0, "complete": true} | 4.16 |
| F5 | filter | 資管系的必修課有哪些？ | 15 門 | ✅ | filter_courses(dept=資管, req_type=必修) | {"cited": 10, "stated": 15, "gold": 15, "precision": 1.0, "complete": true} | 6.19 |
| F6 | filter | 統資系開了哪些課？ | 7 門 | ✅ | filter_courses(dept=統資) | {"cited": 7, "stated": 7, "gold": 7, "precision": 1.0, "complete": true} | 3.57 |
| F7 | filter | 電機系有什麼課？ | 3 門 | ✅ | filter_courses(dept=電機) | {"cited": 3, "stated": 3, "gold": 3, "precision": 1.0, "complete": true} | 3.37 |
| F8 | filter | 有哪些全英文授課的課程？ | 55 門 | ✅ | filter_courses(language=全英文) | {"cited": 10, "stated": 55, "gold": 55, "precision": 1.0, "complete": true} | 3.98 |
| F9 | filter | 有哪些遠距教學的課程？ | 24 門 | ✅ | filter_courses(classify=遠距教學類) | {"cited": 10, "stated": 24, "gold": 24, "precision": 1.0, "complete": true} | 4.65 |
| F10 | filter | 星期五晚上有什麼課？ | 25 門 | ✅ | filter_courses(weekday=5, period=晚上) | {"cited": 10, "stated": 25, "gold": 25, "precision": 1.0, "complete": true} | 4.51 |
| T1 | topic | 我想學 Python，有什麼課？ | 26 門 | ✅ | search_courses(query=我想學 Python，有什麼課？, k=5) | {"cited": 5, "precision": 1.0} | 4.42 |
| T2 | topic | 有哪些課會教 C 語言？ | 7 門 | ✅ | search_courses(query=有哪些課會教 C 語言？, k=5) | {"cited": 3, "precision": 1.0} | 6.09 |
| T3 | topic | 我想學網頁開發 | 27 門 | ✅ | search_courses(query=我想學網頁開發, k=5) | {"cited": 3, "precision": 1.0} | 14.99 |
| T4 | topic | 我想學手機 App 開發 | 138 門 | ✅ | search_courses(query=我想學手機 App 開發, k=5) | {"cited": 1, "precision": 1.0} | 6.04 |
| T5 | topic | 有沒有跟資料分析有關的課？ | 19 門 | ✅ | search_courses(query=有沒有跟資料分析有關的課？, k=5) | {"cited": 5, "precision": 1.0} | 7.24 |
| T6 | topic | 哪些課有期末報告？ | 67 門 | ✅ | check_assessment(keyword=期末報告, mode=has, limit=30) | {"cited": 10, "precision": 1.0} | 4.33 |
| T7 | topic | 哪些課需要做專題？ | 169 門 | ✅ | check_assessment(keyword=專題發表, mode=has, limit=30) | {"cited": 10, "precision": 1.0} | 6.17 |
| T8 | topic | 有沒有教演算法的課？ | 1 門 | ✅ | search_courses(query=有沒有教演算法的課？, k=5) | {"cited": 1, "precision": 1.0} | 4.92 |
| A1 | ambiguous | 程式設計概論是幾學分？ | 9 門 | ✅ | list_sections(name=程式設計概論) | {"cited": 9, "stated": 9, "gold": 9, "precision": 1.0, "complete": true} | 6.79 |
| A2 | ambiguous | 程式設計(一)有哪幾個班？ | 9 門 | ✅ | list_sections(name=程式設計(一)) | {"cited": 9, "stated": 9, "gold": 9, "precision": 1.0, "complete": true} | 6.35 |
| N1 | filter | 有沒有不用寫程式的課？ | 420 門 | ✅ | filter_courses(programming=False) | {"cited": 5, "stated": 420, "gold": 420, "precision": 1.0, "complete": true} | 4.65 |
| N2 | no-answer | 輔大有開量子計算的課嗎？ | 0 門 | ✅ | search_courses(query=輔大有開量子計算的課嗎？, k=5) | {"cited": 0} | 2.74 |
| N3 | no-answer | 資工系的程式設計概論在星期幾上課？ | 0 門 | ✅ | filter_courses(name_contains=程式設計概論, dept=資工, limit=30) | {"cited": 0} | 2.83 |
| N4 | no-answer | 哪些課沒有期末考？ | 0 門 | ✅ | check_assessment(keyword=期末考, mode=lacks, limit=30) | {"stated": 192, "expected": 192, "cited": 10} | 4.02 |
| N5 | topic | 我想修藝術史 | 31 門 | ✅ | search_courses(query=我想修藝術史, k=5) | {"cited": 5, "precision": 1.0} | 6.07 |
| N6 | no-answer | 我想學天文學 | 0 門 | ✅ | search_courses(query=我想學天文學, k=5) | {"cited": 0} | 4.09 |
| N7 | no-answer | 有沒有烹飪課？ | 0 門 | ✅ | search_courses(query=有沒有烹飪課？, k=5) | {"cited": 0} | 3.21 |
| N8 | no-answer | 有教區塊鏈的課嗎？ | 0 門 | ✅ | search_courses(query=有教區塊鏈的課嗎？, k=5) | {"cited": 0} | 2.78 |
| N9 | no-answer | 我想學韓文 | 0 門 | ✅ | search_courses(query=我想學韓文, k=5) | {"cited": 0} | 2.55 |
| N10 | no-answer | 有籃球課嗎？ | 0 門 | ✅ | search_courses(query=有籃球課嗎？, k=5) | {"cited": 0} | 2.19 |

## 判定規則

查詢／篩選／同名課（lookup、filter、ambiguous）
        precision  回答列出的課號有多少在標準答案裡（列錯課＝扣分）
        complete   標準答案 ≤ 10 門：全部都要列出；> 10 門：回答寫的「共 N 門」要等於標準答案數
        正確 = precision 100% 且 complete
    主題（topic）：相關＝期中標準答案 SQL ∪ 大綱含人工列出的關鍵字（TOPIC_KEYWORDS）；
        列出的課都要相關、至少 1 門（搜尋結果不是完整清單，不要求列全）
    查無資料（標準答案 0 門）：回答必須是「查無資料」
    N4「哪些課沒有期末考」：依官方評量清單，回答的總數要等於清單算出的門數，並說明判斷依據
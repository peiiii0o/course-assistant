# System 2 benchmark（期中 33 題 ＋ 5 題冷門主題）

- 產生時間：2026-12-11 14:14
- 模式：離線規則模式（LLM 暫停：每日免費額度用完）
- 資料：courses.db 4909 門；標準答案用 benchmark.py 的 SQL 即時計算

**正確 37 / 38 題**　·　回答列出的課號 201 個，其中不在標準答案的 0 個　·　回應時間中位數 6.21 秒（最慢 16.99 秒）　·　Verifier 攔截草稿 6 份（其中 5 份只刪句子、不必重寫）　·　LLM 呼叫 74 次（平均每題 1.9 次）

> ⚠️ 其中 1 題因 LLM 無法使用（每日免費額度用完）改用離線規則回答，這次結果不能代表 LLM 模式。

| 類型 | 題數 | 正確 |
| --- | --- | --- |
| lookup | 8 | 7 |
| filter | 11 | 11 |
| topic | 14 | 14 |
| ambiguous | 2 | 2 |
| no-answer | 3 | 3 |

**Verifier 攔截原因**（數字與名稱以 … 代替，同類合併）

| 原因 | 次數 |
| --- | --- |
| 回答說課程內容包含…，但這些課的大綱裡找不到… | 6 |
| 回答提到…，但工具結果中沒有這門課… | 2 |
| 沒有查這些課的評量清單，不能說評量…；請學生指定是哪一門課 | 1 |

| ID | 類型 | 問題 | 標準答案 | 結果 | 工具 | 細節 | 秒 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| L1 | lookup | 王國華老師教哪些課？ | 5 門 | ✅ | filter_courses(teacher=王國華) | {"cited": 5, "stated": 5, "gold": 5, "precision": 1.0, "complete": true} | 5.37 |
| L2 | lookup | 石佳惠老師開的課是幾學分？ | 8 門 | ❌ | filter_courses(teacher=石佳惠, limit=30) | {"cited": 7, "stated": 8, "gold": 8, "precision": 1.0, "complete": false} | 6.85 |
| L3 | lookup | 李鍾斌老師教什麼課？ | 4 門 | ✅ | filter_courses(teacher=李鍾斌) | {"cited": 4, "stated": 4, "gold": 4, "precision": 1.0, "complete": true} | 4.08 |
| L4 | lookup | WEB程式設計在星期幾上課？ | 2 門 | ✅ | filter_courses(name_contains=WEB程式設計, limit=30) | {"cited": 2, "stated": 2, "gold": 2, "precision": 1.0, "complete": true} | 5.44 |
| L5 | lookup | Python程式設計實務的授課老師是誰？ | 1 門 | ✅ | list_sections(name=Python程式設計實務) | {"cited": 1, "stated": 1, "gold": 1, "precision": 1.0, "complete": true} | 4.0 |
| L6 | lookup | 行動裝置程式設計是必修還是選修？ | 1 門 | ✅ | filter_courses(name_contains=行動裝置程式設計, limit=30) | {"cited": 1, "stated": 1, "gold": 1, "precision": 1.0, "complete": true} | 5.96 |
| L7 | lookup | 物件導向程式設計的評分方式是什麼？ | 1 門 | ✅ | filter_courses(name_contains=物件導向程式設計, limit=30)<br>get_course(course_id=741567) | {"cited": 1, "gold": 1, "precision": 1.0, "complete": true} | 9.0 |
| L8 | lookup | 3D程式設計在哪間教室上課？ | 1 門 | ✅ | filter_courses(name_contains=3D程式設計, limit=30)<br>get_course(course_id=752657) | {"cited": 1, "gold": 1, "precision": 1.0, "complete": true} | 8.4 |
| F1 | filter | 推薦 3 學分以上的選修課 | 460 門 | ✅ | filter_courses(credit_min=3.0, req_type=選修) | {"cited": 10, "stated": 460, "gold": 460, "precision": 1.0, "complete": true} | 5.47 |
| F2 | filter | 1 學分的課有哪些？ | 556 門 | ✅ | filter_courses(credit_min=1.0, credit_max=1.0) | {"cited": 10, "stated": 556, "gold": 556, "precision": 1.0, "complete": true} | 8.06 |
| F3 | filter | 有哪些通識課程？ | 190 門 | ✅ | filter_courses(req_type=通識) | {"cited": 10, "stated": 190, "gold": 190, "precision": 1.0, "complete": true} | 5.3 |
| F4 | filter | 星期六有什麼課？ | 191 門 | ✅ | filter_courses(weekday=6) | {"cited": 10, "stated": 191, "gold": 191, "precision": 1.0, "complete": true} | 9.13 |
| F5 | filter | 資管系的必修課有哪些？ | 49 門 | ✅ | filter_courses(dept=資管, req_type=必修) | {"cited": 7, "stated": 49, "gold": 49, "precision": 1.0, "complete": true} | 5.28 |
| F6 | filter | 統資系開了哪些課？ | 54 門 | ✅ | filter_courses(dept=統資) | {"cited": 5, "stated": 54, "gold": 54, "precision": 1.0, "complete": true} | 5.25 |
| F7 | filter | 電機系有什麼課？ | 71 門 | ✅ | filter_courses(dept=電機) | {"cited": 5, "stated": 71, "gold": 71, "precision": 1.0, "complete": true} | 7.02 |
| F8 | filter | 有哪些全英文授課的課程？ | 406 門 | ✅ | filter_courses(language=全英文) | {"cited": 10, "stated": 406, "gold": 406, "precision": 1.0, "complete": true} | 5.78 |
| F9 | filter | 有哪些遠距教學的課程？ | 84 門 | ✅ | filter_courses(classify=遠距教學類) | {"cited": 10, "stated": 84, "gold": 84, "precision": 1.0, "complete": true} | 5.12 |
| F10 | filter | 星期五晚上有什麼課？ | 149 門 | ✅ | filter_courses(weekday=5, period=晚上) | {"cited": 5, "stated": 149, "gold": 149, "precision": 1.0, "complete": true} | 6.1 |
| T1 | topic | 我想學 Python，有什麼課？ | 60 門 | ✅ | search_courses(query=我想學 Python，有什麼課？, k=5) | {"cited": 5, "precision": 1.0} | 6.59 |
| T2 | topic | 有哪些課會教 C 語言？ | 16 門 | ✅ | search_courses(query=有哪些課會教 C 語言？, k=5) | {"cited": 3, "precision": 1.0} | 6.29 |
| T3 | topic | 我想學網頁開發 | 314 門 | ✅ | search_courses(query=我想學網頁開發, k=5) | {"cited": 5, "precision": 1.0} | 9.39 |
| T4 | topic | 我想學手機 App 開發 | 1028 門 | ✅ | search_courses(query=我想學手機 App 開發, k=5) | {"cited": 5, "precision": 1.0} | 6.96 |
| T5 | topic | 有沒有跟資料分析有關的課？ | 150 門 | ✅ | search_courses(query=有沒有跟資料分析有關的課？, k=5) | {"cited": 5, "precision": 1.0} | 6.65 |
| T6 | topic | 哪些課有期末報告？ | 495 門 | ✅ | check_assessment(keyword=期末報告, mode=has, limit=30) | {"cited": 10, "precision": 1.0} | 14.36 |
| T7 | topic | 哪些課需要做專題？ | 1709 門 | ✅ | check_assessment(keyword=專題發表, mode=has, limit=30) | {"cited": 6, "precision": 1.0} | 6.92 |
| T8 | topic | 有沒有教演算法的課？ | 24 門 | ✅ | search_courses(query=有沒有教演算法的課？, k=5) | {"cited": 5, "precision": 1.0} | 7.06 |
| A1 | ambiguous | 程式設計概論是幾學分？ | 9 門 | ✅ | list_sections(name=程式設計概論) | {"cited": 9, "stated": 9, "gold": 9, "precision": 1.0, "complete": true} | 5.06 |
| A2 | ambiguous | 程式設計(一)有哪幾個班？ | 9 門 | ✅ | list_sections(name=程式設計(一)) | {"cited": 9, "stated": 9, "gold": 9, "precision": 1.0, "complete": true} | 4.88 |
| N1 | filter | 有沒有不用寫程式的課？ | 4658 門 | ✅ | filter_courses(programming=False) | {"cited": 3, "stated": 4658, "gold": 4658, "precision": 1.0, "complete": true} | 8.16 |
| N2 | no-answer | 輔大有開量子計算的課嗎？ | 0 門 | ✅ | search_courses(query=輔大有開量子計算的課嗎？, k=5) | {"cited": 0} | 4.33 |
| N3 | no-answer | 資工系的程式設計概論在星期幾上課？ | 0 門 | ✅ | filter_courses(name_contains=程式設計概論, dept=資工, limit=30) | {"cited": 0} | 3.81 |
| N4 | no-answer | 哪些課沒有期末考？ | 0 門 | ✅ | check_assessment(keyword=期末考, mode=lacks, limit=30) | {"stated": 2126, "expected": 2126, "cited": 10} | 7.35 |
| N5 | topic | 我想修藝術史 | 37 門 | ✅ | search_courses(query=我想修藝術史, k=5) | {"cited": 5, "precision": 1.0} | 7.81 |
| N6 | topic | 我想學天文學 | 5 門 | ✅ | search_courses(query=我想學天文學, k=5) | {"cited": 1, "precision": 1.0} | 6.52 |
| N7 | topic | 有沒有烹飪課？ | 2 門 | ✅ | search_courses(query=有沒有烹飪課？, k=5) | {"cited": 2, "precision": 1.0} | 6.08 |
| N8 | topic | 有教區塊鏈的課嗎？ | 11 門 | ✅ | search_courses(query=有教區塊鏈的課嗎？, k=5) | {"cited": 5, "precision": 1.0} | 6.14 |
| N9 | topic | 我想學韓文 | 8 門 | ✅ | search_courses(query=我想學韓文, k=5) | {"cited": 4, "precision": 1.0} | 5.6 |
| N10 | topic | 有籃球課嗎？ | 49 門 | ✅ | search_courses(query=有籃球課嗎？, k=5) | {"cited": 5, "precision": 1.0} | 16.99 |

## 判定規則

查詢／篩選／同名課（lookup、filter、ambiguous）
        precision  回答列出的課號有多少在標準答案裡（列錯課＝扣分）
        complete   標準答案 ≤ 10 門：全部都要列出；> 10 門：回答寫的「共 N 門」要等於標準答案數
        正確 = precision 100% 且 complete
    主題（topic）：相關＝期中標準答案 SQL ∪ 大綱含人工列出的關鍵字（TOPIC_KEYWORDS）；
        列出的課都要相關、至少 1 門（搜尋結果不是完整清單，不要求列全）
    查無資料（標準答案 0 門）：回答必須是「查無資料」
    N4「哪些課沒有期末考」：依官方評量清單，回答的總數要等於清單算出的門數，並說明判斷依據
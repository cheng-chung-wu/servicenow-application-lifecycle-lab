# CRM Application Lifecycle Lab — 12-Minute Interview Demo Rehearsal

## 1. Demo Objective

以 Application Manager 的角度，示範如何從 CRM Baseline 建立技術與測試證據，透過 ServiceNow PDI 演練 Integration 與 Incident/Problem/Change Management，再以 UAT、Release Governance 和 Application Operations 管理上線風險及後續改善。

以 [README](../README.md) 的 Phase 01–06 為導覽，並以 [Demo Supporting Document](CRM_Application_Lifecycle_Demo_Support.md) 為目前生命週期狀態與演練證據的主要參考。Local CRM API 與 SQLite 是已實作功能。ServiceNow PDI、Postman Mock Server 與 NO-GO 決策用於演練。PDI 畫面須於彩排前確認。

## 2. Timeline

| 時間 | Phase | 畫面切換 |
| --- | --- | --- |
| 0:00–1:00 | 01 CRM Baseline | VS Code README → Swagger UI |
| 1:00–3:00 | 02 ServiceNow Integration | ServiceNow REST Message → Postman local CRM requests |
| 3:00–6:00 | 03 Incident/Problem/Change | ServiceNow Incident → Problem → Change |
| 6:00–8:00 | 04 UAT & Release | VS Code UAT v1 Report → Demo Supporting Document |
| 8:00–10:00 | 05 Application Operations | Postman live liveness → Postman Mock Server → ServiceNow Incident |
| 10:00–12:00 | 06 Interview Summary | VS Code Continuous Improvement Register → Q&A |

## 3. Detailed Rehearsal Checklist

### Phase 01 — CRM Baseline (0:00–1:00)

- [ ] 在 VS Code 開啟 README 的 **Lab phases** 與 **Testing**，用一句話交代本機 FastAPI、SQLite 與既有 regression 結果。
- [ ] 切到瀏覽器的本機 Swagger UI（`/docs`），執行 `GET /customers/{customer_id}`，以預先準備的 synthetic customer 顯示 HTTP 200、UUID 與 external ID。
- [ ] **Application Manager 重點**　先建立可重複驗證的 API baseline，再以相同識別值追蹤後續同步與回歸結果。

> “I start with a known CRM baseline: a local FastAPI service backed by SQLite. I can retrieve this synthetic customer by UUID. The recorded regression result was 58 passed with one warning.”

### Phase 02 — ServiceNow Integration (1:00–3:00)

- [ ] 在 ServiceNow PDI 以 Navigator 搜尋 **REST Message**，開啟彩排前已確認的 record 與 **HTTP Methods** 設定頁。只展示已核對且可公開的 method 與 endpoint 說明，避免開啟 Authentication 或 credential 欄位。若未確認 record，改用 VS Code README 的 **API usage** 說明流程。
- [ ] 切到 Postman 的 **Local CRM API** requests。先以 `GET /customers/{customer_id}` 顯示既有資料，再執行 `PATCH /erp/customers/{external_id}` 更新 synthetic company。以 GET 回查 UUID，並用 `GET /customers` 比對更新前後筆數。
- [ ] **Application Manager 重點**　驗證介面契約及資料完整性，明確說明 HTTP 呼叫的來源。此段以 Postman 模擬 ERP caller，沒有已實作的 live ServiceNow 或 ERP connector。

> “The REST Message screen illustrates where an outbound request would be configured. Here, Postman acts as the ERP caller. I verify that the company changes, the customer UUID stays the same, and no duplicate customer is created.”

### Phase 03 — Incident/Problem/Change (3:00–6:00)

- [ ] **3:00–4:00**　在 ServiceNow **Incidents** 清單搜尋 `INC0010002`。若已核對，開啟 record 與 **Activity / Work notes**，說明影響、調查與恢復驗證。依當下畫面描述狀態。
- [ ] **4:00–5:00**　在 **Problems** 清單搜尋 `PRB0040001`。若已核對，開啟 record，展示已確認的關聯與調查內容，區分已知事實與 root cause hypothesis。
- [ ] **5:00–6:00**　在 **Changes** 清單搜尋 `CHG0030001`。若已核對，開啟 record，展示可見的 scope、risk、validation 與 rollback 欄位。若任一 record 無法驗證，切到 Demo Supporting Document 的 **Continuous Improvement Register**，明示該 ID 為演練參考。
- [ ] **Application Manager 重點**　Incident 著重恢復服務，Problem 著重調查成因與降低復發，Change 著重受控的風險、驗證及回復安排。

> “The incident tracks service impact and restoration. The problem tracks the investigation and how to prevent recurrence. The change defines how to introduce the correction safely, including validation and rollback. These are lab workflow examples.”

### Phase 04 — UAT & Release (6:00–8:00)

- [ ] 在 VS Code 開啟 [UAT v1 Report](uat/CRM_API_UAT_Report_v1.md) 的 **Test case summary table**，指出原始 `UAT-001`–`UAT-006` 的六項手動測試均回報 PASS。
- [ ] 切到 Demo Supporting Document 的 **UAT v2 — Test Execution Summary** 與 **Simulated Release Decision**。指出歷史 6/6 僅涵蓋 v1，並說明已記錄的 automated regression 為 **58 passed, 1 warning**。
- [ ] 指出 `UAT-V2-006` 尚缺手動 persistence 證據、`UAT-DEF-001` 仍為 Open、Business UAT sign-off 尚未取得。說明取得證據、處置 gap、完成 sign-off 後，須重新評估並記錄決策。
- [ ] **Application Manager 重點**　技術 regression、業務驗收及 release decision 各有自己的證據與責任。

> “My simulated decision is no-go. The six manual passes belong to the original v1 test set. The v2 persistence case still needs individual manual restart evidence, the verification gap is open, and formal Business UAT sign-off is pending.”

### Phase 05 — Application Operations (8:00–10:00)

- [ ] 在 Postman 開啟 **Local CRM API** 的 `GET /health`，確認本機 URL 與實際 HTTP 200、`{"status":"ok"}`。指出這是 liveness check，應另行驗證 SQLite-backed requests 與受影響的業務功能。
- [ ] 切到獨立的 **Postman Mock Server** request，展示已核對的 scripted 503，再切回 scripted 200。畫面保留明確的 mock 標籤。若 mock 未就緒，改用 VS Code runbook 解說，並說明略過 live mock。
- [ ] 在 ServiceNow **Incidents** 清單開啟已核對的 `INC0010005`，或改用 Demo Supporting Document 的 **Operational Runbook v1**。依序說明 Detect、Assess、Record、Escalate、Validate、Close，並指出 operational backup/restore procedures 尚未完成。
- [ ] **Application Manager 重點**　分別驗證 API 是否回應與業務是否恢復。以 runbook 記錄影響、恢復證據和 follow-up。

> “The live endpoint tells me the API is responding. It does not check SQLite availability or business functionality. Postman Mock Server supplied the 503 for this exercise. During recovery, I would verify the affected business requests separately.”

### Phase 06 — Interview Summary (10:00–12:00)

- [ ] 在 VS Code 停留於 Demo Supporting Document 的 **Continuous Improvement Register**，用第一分鐘說明 `CSI-001` 本機 ERP 修正、`CSI-002` persistence UAT 待補，以及 `CSI-003` monitoring and alerting 提案。
- [ ] 保留最後一分鐘作 Q&A。若未收到提問，用下節的 NO-GO 答案收尾，並交代下一個 release readiness 的驗證步驟。
- [ ] **Application Manager 重點**　以證據支持決策，明確交代未結項目與重新評估條件。

> “This lab connects technical evidence with service restoration, release decisions, and operational follow-up. My next steps would be to collect restart UAT evidence, rehearse backup and restore, and obtain business sign-off before reconsidering release.”

## 4. Pre-demo Environment Checklist

- [ ] **FastAPI**　在 VS Code Terminal 確認專案 virtual environment、依賴與 Python 版本。README 最低要求為 Python 3.11，已記錄的 regression 使用 Python 3.14.2。依 README 啟動 FastAPI，使用專用 synthetic lab database，確認 `/docs`、`GET /health`、customer lookup 及 ERP PATCH。
- [ ] **ServiceNow PDI**　登入 PDI，逐一搜尋 `INC0010002`、`PRB0040001`、`CHG0030001`、`INC0010005`。核對 record type、ID、狀態及可見關聯。將找不到或無法核對的項目標為待確認，預先準備對應的文件畫面。
- [ ] **REST Message**　在 PDI 找到預定展示的 record 與 HTTP Methods，確認可安全展示的設定與用途。若無法核對，使用 README 說明本機模擬，避免從 PDI 發出未確認的 request。
- [ ] **Postman Mock Server**　分別預開本機與 mock request tabs，預驗 mock 200/503 responses，並核對各 tab 的 URL 及 environment。畫面需清楚區分實際 FastAPI 回應與 mock responses。
- [ ] **UAT 文件**　預開 v1 report、Demo Supporting Document 的 UAT 與 NO-GO 章節，以及 [IMP-002 requirements and evidence](IMP-002_SQLite_Persistence_Requirements.md)。核對 v1/v2 IDs、regression 結果及未完成項目。
- [ ] **畫面順序與隱私**　依 Timeline 排好 VS Code、Swagger UI、PDI 與 Postman tabs。關閉通知及私人視窗，確認 terminal history、Authorization、headers、environment variables、credentials、tokens 與個人資料不會出現在分享畫面。只用 synthetic records 或已去識別的畫面。
- [ ] **備援**　若 PDI、Postman Mock Server 或本機 API 無法展示，立即切到對應的 repository 文件。說明證據是已記錄結果、演練參考或待驗證項目，並維持原定時間。

## 5. Interview Questions

**Why did you recommend NO-GO?**

> “We had 58 automated passes with one warning and six historical manual passes for v1. The v2 persistence case, UAT-V2-006, still lacks manual restart evidence. UAT-DEF-001 is open and Business UAT sign-off is pending. I would collect the evidence, formally disposition the gap, obtain sign-off, and document a new decision.”

**What is the difference between an Incident, a Problem, and a Change?**

> “An Incident focuses on restoring service and managing impact. A Problem investigates the cause and how to prevent recurrence. A Change controls how a correction is introduced, including risk assessment, validation, and rollback.”

**Why is this lab not production-ready?**

> “The evidence comes from a local lab with simulated ITSM workflows. Formal Business UAT sign-off and production approval are outstanding. Operational backup and restore procedures still need to be completed and rehearsed. The liveness endpoint does not verify the database, and automated production monitoring has not been implemented.”

## 6. Readiness Criteria

### 已完成 — Git 與文件整合

- [x] 生命週期文件整合 commit `8d521ce` 已 fast-forward 至 `main`。
- [x] README 已索引六個 Phase，Demo Supporting Document 已記錄 UAT、模擬 release decision、runbook 與 improvement register。
- [x] 已區分本機實作、歷史測試證據與模擬管理流程。

### 待完成 — Live-demo 驗證與計時彩排

- [ ] 完成環境 checklist 並逐一驗證預定畫面，對無法核對的 PDI records 或 mock requests 使用文件備援。
- [ ] 至少完整計時一次，按六個 Phase 的切點切換畫面，包含最後一分鐘 Q&A，於 12:00 內結束。
- [ ] 彩排時能清楚說明仍開啟的 `UAT-DEF-001`、`UAT-V2-006` 缺少的證據、待取得的 Business UAT sign-off，以及 operational backup/restore 缺口。彩排完成與 Release Readiness 分開記錄。

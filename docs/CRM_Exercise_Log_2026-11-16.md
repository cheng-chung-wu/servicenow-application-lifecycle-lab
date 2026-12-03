# CRM_Exercise_StepByStep

**Project:** ServiceNow Application Lifecycle Lab\
**Purpose:** End-to-end learning, execution, troubleshooting and evidence log for an Application Manager interview portfolio\
**Document version:** 1.2\
**Last updated:** 16 November 2026\
**Status:** Week 1 completed; Week 2 Incident INC0010002 created; CRM API baseline verified; investigation ongoing\
**Language:** Traditional Chinese (technical terminology in English)

> **紀錄原則：**「已完成」代表使用者在對話中回報完成；未提供的命令輸出、截圖、時間與錯誤訊息不補造。每完成一個步驟，補上實際操作、結果、證據及後續行動。密碼、API token 與敏感資料不得記入此文件。

## 0. 專案目標與工作流程

**目標：** 建立可在面試展示的 CRM Application Lifecycle 案例，從 CRM API 基礎、測試與 UAT，延伸至 CRM–ERP 同步失敗的 Incident、Problem、Change、Release 與驗證流程。

**預定流程：** Requirements → Implementation → Automated Testing → Manual UAT → Git Baseline → Incident → Root Cause Analysis / Problem → Change → Regression/UAT → Release Verification。

**專案位置（本機）：** `~/Projects/servicenow-application-lab`\
**開發工具：** VS Code (Apple Silicon/ARM64)、Codex、Python、FastAPI、pytest、Git、ServiceNow PDI。\
**機器環境（使用者先前回報）：** MacBook Air M2、macOS、Python 3.14 ARM64 虛擬環境 `.venv`。

### 0.1 執行總覽

| 階段 | 步驟 | 狀態 | 主要結果 / 證據 |
|---|---|---|---|
| Week 1 | 開發環境與 Git 初始化 | 已完成（回報） | VS Code ARM64 與 Codex 可用；Git repository 已建立 |
| Week 1 | CRM API v1 | 已完成（回報） | 客戶建立、查詢、更新與輸入驗證 |
| Week 1 | Automated Tests | 已完成（回報） | `31 passed`，1 項 dependency deprecation warning |
| Week 1 | Manual UAT-001 至 UAT-006 | 已完成（回報） | 6/6 PASS |
| Week 1 | UAT Test Report | 已建立（Codex 回報） | `docs/uat/CRM_API_UAT_Report_v1.md` |
| Week 1 | Git Baseline | 已完成（使用者提供 Git 輸出） | `5f665c2`；working tree clean |
| Week 2 | ServiceNow PDI | 已登入操作介面（截圖） | Brazil release；可見 All / Favorites / Workspaces |
| Week 2 | Incident List | 已可操作（依 Incident 建立結果推定） | 未單獨提供 Incident List 畫面證據 |
| Week 2 | Incident 建立 | 已完成（使用者回報） | `INC0010002`；PASS；無問題回報 |
| Week 2 | Incident Investigation / Problem / Change / Release | 待進行 | 待逐步記錄 |

---

## 1. Week 1 — 開發環境與專案建立

### Step 1 — VS Code / Codex / Python 環境

- **目標：** 建立可執行與測試 CRM API 的本機環境。
- **已執行（先前回報）：** 使用 Apple Silicon 版本 VS Code；設定 Python `.venv`；登入 Codex；處理 Python 套件架構不相容問題。
- **曾遇到的問題：** 初期 VS Code x64 版本不穩定；`pydantic_core` 曾出現 x86_64 與 ARM64 不相容。
- **解決方式（回報）：** 改用 ARM64 VS Code 與 ARM64 Python/套件環境。
- **結果：** VS Code 與 Codex 可正常使用，pytest 可原生執行。
- **證據：** 早期執行日誌未附於本文件；可日後補上截圖或終端輸出。
- **Lessons learned：** Apple Silicon 環境應核對 Python interpreter 與 binary wheels 的 CPU architecture。

### Step 2 — Git 初始化與初始專案

- **目標：** 以 Git 追蹤程式碼與文件變更。
- **已知初始提交：** `25525f1 Initial project setup`、`94677de Initial project setup`。
- **結果：** `main` 分支可正常提交。
- **待補充：** 初始檔案結構及各次設定的具體命令。

### Step 3 — CRM API v1

- **目標：** 建立可供後續 CRM–ERP 整合情境使用的客戶資料 API。
- **主要檔案（先前回報）：** `crm_api/main.py`、`crm_api/models.py`、`crm_api/__init__.py`、`tests/test_customers.py`、`requirements.txt`、`README.md`。
- **已驗證功能：** Create、Retrieve、Update、Duplicate Email Handling、Invalid Email Validation、Not Found Handling。
- **資料儲存：** In-memory，重啟服務後不保證保留資料。
- **待補充：** API endpoint 的最新完整清單（應以 repository 中實際程式碼為準）。

### Step 4 — Automated Tests

- **測試命令：** `python -m pytest -q`
- **使用者回報結果：** `31 passed`，1 項 deprecation warning。
- **結論：** 本次自動化測試通過；warning 未阻擋測試，但可於後續依賴更新時追蹤。
- **待補充：** 測試執行輸出截圖或保存的 log。

---

## 2. Week 1 — Manual UAT

**工具：** 本機 FastAPI Swagger UI，通常為 `http://127.0.0.1:8000/docs`。\
**執行依據：** 使用者逐項回報的測試結果，非本文件作者獨立重跑。

| Test ID | Scenario | Expected | Actual | Status | 主要觀察 |
|---|---|---:|---:|---|---|
| UAT-001 | Create Customer | 201 | 201 | PASS | 回傳客戶欄位、ID 與建立時間 |
| UAT-002 | Retrieve Customer | 200 | 200 | PASS | 欄位符合，時間戳未變 |
| UAT-003 | Update Customer | 200 | 200 | PASS | 公司名稱更新，其他欄位不變；GET 確認持久於當前執行中的資料儲存 |
| UAT-004 | Duplicate Email | 409 | 409 | PASS | 大小寫不敏感重複 Email 被拒絕；原資料不變 |
| UAT-005 | Invalid Email | 422 | 422 | PASS | 不合法 Email 被拒絕；未新增資料 |
| UAT-006 | Customer Not Found | 404 | 404 | PASS | 清楚的 not-found 訊息、未回傳其他客戶資料、API 仍可用 |

### Step 5 — UAT-001：Create Customer
- **輸入摘要：** Anna Müller / `anna.mueller@example.com` / Alpine Trading AG / `ERP-1001`。
- **預期：** 201 Created，產生新客戶 ID。
- **實際：** 使用者回報 PASS（201）。
- **證據位置：** 待補充。

### Step 6 — UAT-002：Retrieve Customer
- **預期：** 200 OK，回傳先前建立的客戶資料。
- **實際：** 使用者回報 PASS（200），資料相符，timestamps 未變。
- **證據位置：** 待補充。

### Step 7 — UAT-003：Update Customer
- **操作摘要：** 將公司名稱改為 `Swiss Alpine Solutions AG`，再以 GET 驗證。
- **預期：** 200 OK，目標欄位更新，其他欄位不變，`updated_at` 增加。
- **實際：** 使用者回報 PASS（200）。
- **證據位置：** 待補充。

### Step 8 — UAT-004：Duplicate Email
- **操作摘要：** 以 `ANNA.MUELLER@example.com` 嘗試新增客戶。
- **預期：** 409 Conflict，不新增重複資料。
- **實際：** 使用者回報 PASS（409）；原資料不變。
- **證據位置：** 待補充。

### Step 9 — UAT-005：Invalid Email
- **操作摘要：** 使用 `peter.meier.example.com`（缺少 `@`）嘗試新增客戶。
- **預期：** 422 Unprocessable Entity，不新增資料。
- **實際：** 使用者回報 PASS（422）。
- **證據位置：** 待補充。

### Step 10 — UAT-006：Customer Not Found
- **操作摘要：** GET 不存在的 UUID `00000000-0000-4000-8000-000000000999`。
- **預期：** 404 Not Found，沒有其他客戶資料外洩，API 持續正常。
- **實際（使用者 2026-11-15 回報）：** PASS；HTTP 404；not-found message = Yes；no unrelated customer data = Yes；API remains available = Yes；無新增資料。
- **證據位置：** 待補充。

### Step 11 — UAT Test Report
- **目標：** 形成可審查的正式驗收文件。
- **檔案：** `docs/uat/CRM_API_UAT_Report_v1.md`。
- **Codex 回報：** 含九章節、6 項 PASS、31 項 automated tests passed + 1 warning、已知限制；本輪未回報缺陷；建議 lab acceptance，不代表 production authorisation。
- **狀態：** 已建立；如需正式文件內容驗證，應開啟檔案逐節審查。

### Step 12 — Git Commit 與 Baseline
- **Commit：** `5f665c2 Implement CRM API v1 with automated tests and UAT report`
- **使用者提供的 Git log：**

```text
5f665c2 (HEAD -> main) Implement CRM API v1 with automated tests and UAT report
25525f1 Initial project setup
94677de Initial project setup
```

- **使用者提供的 Git status：**

```text
On branch main
nothing to commit, working tree clean
```

- **結論：** Week 1 變更已提交，工作目錄乾淨，可作為下一階段的版本基準。

---

## 3. Week 2 — ServiceNow PDI 與 Incident Management

### Step 13 — 建立並登入 ServiceNow PDI
- **目標：** 取得 ServiceNow ITSM 練習環境。
- **入口：** `https://developer.servicenow.com/dev.do`。
- **執行過程（使用者截圖及回報）：** 登入 Developer Portal → 看見 `Request Instance` → 在 Brazil / Australia 兩個版本中選擇 Brazil（畫面標示 `LATEST`）→ 進入 ServiceNow 主操作介面。
- **結果：** 已看到 ServiceNow 頂部導覽 `All`、`Favorites`、`History`、`Workspaces`、`Admin`。
- **狀態：** 登入操作介面成功；Instance URL、角色權限及 Incident 模組存取尚待補充。
- **證據：** 2026-11-15 對話中版本選擇與登入畫面截圖；如需加入 repository，請自行保存去識別化圖片。
- **注意：** PDI 僅供開發／練習，不應存放真實客戶敏感資料。

### Step 14 — 開啟 Incident List
- **目標：** 找到 ServiceNow 的 Incidents 模組。
- **指導操作：** 點擊 `All` → 搜尋 `Incident` → 開啟 `Incidents`。
- **執行結果：** 使用者已成功建立 Incident，顯示具備相關操作能力；但未單獨回報 Incident List 的畫面及欄位。
- **狀態：** 可視為已完成建立 Incident 所需的導覽，清單畫面證據待補。
- **證據：** 待補充去識別化截圖。

### Step 15 — 建立 CRM–ERP Synchronisation Incident（已完成）
- **目標：** 在 ServiceNow 建立第一筆模擬 CRM–ERP 同步異常 Incident，作為後續調查與 Change 流程的案例。
- **Business scenario（模擬）：** ERP 客戶資料更新後未同步至 CRM，造成資料不一致；尚未在實際 CRM API 中重現故障。
- **指導操作：** 開啟 `Incidents` → `New` → 輸入測試用 Caller、Category、Impact、Urgency、Short description、Description → `Submit`。
- **預定 Short description：** `CRM customer data not synchronised with ERP system`。
- **實際結果（使用者 2026-11-15 回報）：** `PASS`；Incident Number：`INC0010002`；Notes：無。
- **驗證範圍：** 已確認使用者回報 Incident 建立成功；尚未獨立檢查表單儲存欄位、Priority、State、Assignment 或 Work notes。
- **遇到問題／處理方式：** 本步驟未回報問題，因此無故障排除紀錄。
- **證據：** Incident Number `INC0010002`；建議後續補充 ServiceNow 表單去識別化截圖。
- **後續行動：** Step 16 開啟 `INC0010002`，確認欄位並新增第一筆 Investigation Work note；勿在未驗證前宣稱已找出根因。

### Step 16 — Problem / Root Cause Analysis（預定）
- **目標：** 調查同步失敗根因並提出修正方向。
- **預定紀錄：** Problem number、症狀、log、假設、根因證據、workaround、永久修正。
- **實際執行／結果：** 待填。

### Step 17 — Change Management（預定）
- **目標：** 記錄變更需求、風險、測試、回復計畫及核准狀態。
- **預定紀錄：** Change number、scope、risk/impact、implementation plan、test plan、backout plan。
- **實際執行／結果：** 待填。

### Step 18 — Regression / UAT / Release Verification（預定）
- **目標：** 驗證修正是否解決同步問題且未破壞原有功能。
- **預定紀錄：** 測試案例、expected/actual、defects、release evidence、post-release verification。
- **實際執行／結果：** 待填。

---

## 4. 每一步通用紀錄範本（複製使用）

```markdown
### Step XX — [步驟名稱]
- **日期 / 時間：** YYYY-MM-DD HH:MM (Europe/Zurich)
- **目標 / Business requirement：**
- **開始狀態 / Preconditions：**
- **操作步驟 / Commands：**
  1.
  2.
  3.
- **預期結果 / Expected result：**
- **實際結果 / Actual result：**
- **狀態：** Not started / In progress / PASS / FAIL / Blocked
- **遇到的問題 / Error：**
- **原因分析 / Root cause：**
- **解決方式 / Resolution：**
- **驗證方式 / Verification：**
- **證據 / Evidence（檔案路徑、截圖、測試輸出）：**
- **Git commit / ServiceNow record ID：**
- **學習重點 / Lessons learned：**
- **下一步 / Next action：**
```

## 5. Issue / Troubleshooting Log

| Issue ID | 日期 | 問題 | 原因 / 分析 | 解決方式 | 驗證 | 狀態 |
|---|---|---|---|---|---|---|
| ISS-001 | 待補 | VS Code x64 不穩定 | Intel build 與 Apple Silicon 環境不匹配可能相關 | 改用 ARM64 build | 使用者回報穩定 | Resolved |
| ISS-002 | 待補 | `pydantic_core` binary architecture mismatch | x86_64 / ARM64 不一致 | 調整 Python / dependencies 至 ARM64 | 31 項 pytest 通過 | Resolved |
| ISS-003 | 待補 | TestClient dependency deprecation warning | 相依套件 API 變動（待確認） | 尚未處理；列入技術債 | 測試仍通過 | Open / Low priority |

## 6. Evidence Index

| Evidence ID | 類型 | 說明 | 檔案路徑 / 位置 |
|---|---|---|---|
| EV-001 | Test report | CRM API UAT Report v1 | `docs/uat/CRM_API_UAT_Report_v1.md` |
| EV-002 | Git | Week 1 baseline commit | `5f665c2` |
| EV-003 | Screenshot | ServiceNow Brazil / Australia release selection | 對話截圖；尚未存入 repo |
| EV-004 | Screenshot | ServiceNow PDI main UI | 對話截圖；尚未存入 repo |
| EV-005 | Test output | 31 pytest passed / 1 warning | 使用者先前回報；原始輸出待存 |

## 7. 後續維護規則

1. **每做完一步就更新**：操作內容、Expected / Actual、PASS / FAIL、問題與解決方式。
2. **證據與結論分開**：截圖、log、record ID 是證據；判斷與心得放在結論欄。
3. **失敗也要保留**：記錄錯誤、根因與修正，這些對 Application Manager 面試尤其有價值。
4. **避免機密資料**：不寫密碼、token、cookie、真實客戶資料或敏感設定。
5. **階段性 Git commit**：每完成一個有意義的 milestone 再提交文件。
6. **持續核對**：ServiceNow 表單名稱、欄位與可用功能以實際 PDI 畫面為準。

## 8. 下一個待辦事項

- [ ] 在 PDI 中點擊 `All`，搜尋並開啟 `Incidents`。
- [ ] 記錄 Step 14 的實際畫面與操作結果。
- [ ] 在確認 Incident List 後，逐步建立第一筆 CRM–ERP 同步故障 Incident。
- [ ] 將本文件加入本機 repository 並建立獨立的 documentation commit。

---

## 9. 最新執行紀錄 — Week 2（2026-11-16 更新）

### Step 15 — 建立 ServiceNow Incident
- **狀態：** PASS（使用者回報）
- **Incident Number：** `INC0010002`
- **情境：** CRM customer data not synchronised with ERP system（模擬）
- **結果：** 使用者確認 Incident 已建立，無異常備註；欄位內容尚待逐項核對。
- **PDI：** `https://servicenow-pdi.example.com/`（使用者提供）

### Step 16.3.1 — CRM API Health Check
- **日期：** 2026-11-16（確切執行時間未記錄）
- **目標：** 確認本機 CRM API 的健康檢查端點可正常回應。
- **操作：** 在本機 Swagger UI 執行 `GET /health`。
- **預期結果：** HTTP `200 OK`。
- **實際結果：** 使用者回報 HTTP `200`；Response Body 未記錄；無其他備註。
- **狀態：** **PASS**（依使用者回報的 HTTP 狀態判定）。
- **限制：** 僅確認健康檢查端點可回應，尚未證明客戶資料讀取或 ERP–CRM 同步功能正常。
- **問題／解決方式：** 本步未回報問題；不需修正。
- **證據：** 使用者提供的測試結果；原始 Swagger Response Body 與截圖尚未保存。
- **下一步：** Step 16.3.2 執行 `GET /customers`，記錄 HTTP 狀態、回應是否為空清單及客戶筆數。

### Step 16.3.2 — Retrieve Customer Data
- **日期：** 2026-11-16（確切執行時間未記錄）
- **目標：** 確認 CRM API 能成功回應客戶清單查詢，建立同步調查的資料基準。
- **操作：** 本機 Swagger UI → `GET /customers` → Try it out → Execute。
- **預期結果：** HTTP `200 OK`；回傳客戶清單（可能為空）。
- **實際結果：** 使用者回報 HTTP `200`，Response 為空清單；無其他備註。
- **狀態：** **PASS**（依使用者回報）。
- **分析：** 查詢端點可正常回應，目前沒有可供比較的客戶紀錄。由於 API 使用 in-memory storage，伺服器重啟可能導致先前 UAT 測試資料消失；目前不能認定為 ERP–CRM 同步故障。
- **問題／解決方式：** 未回報程式錯誤；下一步建立新的測試客戶以取得可重現的資料基準。
- **證據限制：** 僅有使用者提供的 HTTP 狀態與空清單描述，未保存完整 JSON 或截圖。

### Step 16.3.3 — Create Baseline Test Customer
- **日期：** 2026-11-16（確切執行時間未記錄）
- **目標：** 建立可供 CRM–ERP 同步問題調查使用的客戶基準資料。
- **操作：** 在本機 Swagger UI 執行 `POST /customers`，使用練習資料 Anna Müller、`anna.mueller@example.com`、`Alpine Trading AG`、`ERP-1001`；再執行 `GET /customers`。
- **預期結果：** `POST` 回傳 HTTP `201 Created`，含客戶欄位與時間戳記；`GET /customers` 可查到新增的客戶。
- **實際結果：** 使用者回報 HTTP `201 Created`，回應包含客戶欄位與時間戳記；`GET /customers` 顯示一筆紀錄。
- **狀態：** **PASS**（依使用者回報）。
- **問題／解決方式：** 未回報異常；無需修正。
- **證據限制：** 尚未提供產生的 Customer ID、完整 JSON 回應或截圖；尚未獨立確認各欄位的實際值。
- **下一步：** Step 16.3.4 使用 `GET /customers/{customer_id}` 驗證該筆客戶的完整基準資料，並保留 ID 供後續調查。

### Step 16.3.4 — Verify Customer Baseline
- **日期：** 2026-11-16（確切執行時間未記錄）
- **目標：** 以單筆客戶查詢確認 CRM 的資料基準，供後續同步情境比對。
- **操作：** 從客戶清單取得 UUID，於 Swagger UI 執行 `GET /customers/{customer_id}`。
- **Customer ID：** `a705820f-9490-4cd5-834e-df169d00cb04`。
- **預期結果：** HTTP `200 OK`；客戶欄位與先前建立的基準一致。
- **實際結果：** 使用者回報 HTTP `200`，Customer fields match baseline = Yes，Notes = None。
- **狀態：** **PASS**（依使用者回報）。
- **問題／解決方式：** 未回報問題；無需修正。
- **證據限制：** 未提供完整 JSON、時間戳記內容或截圖，故不聲稱已獨立驗證回應內容。
- **結論：** CRM 單筆客戶查詢正常，已有可供後續比對的客戶基準；尚未驗證 ERP 整合或重現同步故障。

### Step 16.3.5 — Define ERP-to-CRM Synchronisation Scenario（待執行）
- **目標：** 定義 ERP 資料更新與 CRM 既有資料的預期差異，為後續可重現的同步測試準備測試案例。
- **既有 CRM 基準（使用者回報已吻合）：** Anna Müller / `ERP-1001` / `Alpine Trading AG`。
- **模擬 ERP 新值（尚未送出或同步）：** Company = `Swiss Alpine Solutions AG`。
- **預期同步行為：** 同一 `external_id` 的 CRM 客戶應更新 Company，且不產生重複客戶。
- **目前限制：** 尚無 ERP 系統或同步程序的實際執行證據，不將預期差異當作已發生的技術故障。
- **狀態：** Pending；待定義測試資料與重現方式。

> **紀錄原則：** Step 16.1–16.2 的 Incident 欄位核對及 Work Note 是否已儲存，尚未收到使用者確認，不標示為 PASS。

## 10. Week 2 後續紀錄 — Step 16.3.5 至 Step 17.4（2026-11-16）

### Step 16.3.5 — 確認 ERP→CRM 同步業務規則
- **狀態：** **CONFIRMED**（使用者明確同意）。
- **業務規則：** ERP 以 `external_id = ERP-1001` 更新既有 CRM 客戶，Company 從 `Alpine Trading AG` 變更為 `Swiss Alpine Solutions AG`，不得新增重複客戶。
- **限制：** 僅確認模擬情境與預期需求，尚未實作整合端點。

### Step 17.2 — Codex 故障重現設計
- **提案：** 以 `POST /customers` 錯誤模擬 ERP 更新，預期 CRM 回傳 HTTP `409 Conflict`，原客戶資料不變。
- **評估：** 可用於示範「API 驗證正確，但整合流程無法完成更新」的情境。
- **根因假設：** 更新請求被導向建立客戶端點；尚未檢查實際 ERP connector 設定，不能將此假設寫成已證實根因。
- **限制：** 目前收到的是 Codex 故障重現建議摘錄，並非完整程式碼分析報告；Git 分支建立與否尚未確認。

### Step 17.3 — 重建基準客戶並重現模擬同步失敗
- **日期：** 2026-11-16（確切測試時間未記錄）。
- **背景：** 本機應用程式重新載入後，因 in-memory storage 清空，需重建測試客戶。先前 UUID `a705820f-9490-4cd5-834e-df169d00cb04` 已不再作為本次測試基準。
- **新 Customer UUID：** `4a83de81-970a-474c-a07e-1d9772ea1717`（使用者提供）。
- **基準資料：** Anna Müller / `anna.mueller@example.com` / `Alpine Trading AG` / `ERP-1001`。
- **測試動作：** 將 Company 改為 `Swiss Alpine Solutions AG`，透過 `POST /customers` 模擬錯誤映射的 ERP 更新；再檢查原客戶 Company 與客戶總數。
- **預期結果：** HTTP `409 Conflict`；原 Company 維持 `Alpine Trading AG`；客戶總數為 1。
- **實際結果（使用者回報）：** HTTP `409`；Company 仍為 `Alpine Trading AG`；客戶總數為 `1`。
- **狀態：** **PASS — 模擬整合故障成功重現**（依使用者回報）；CRM 建立客戶 API 的重複資料防護運作正常。
- **分析：** 在此模擬流程中，ERP 的預期更新未寫入 CRM。這不代表已驗證真實 ERP→CRM 整合故障或實際 root cause。
- **證據限制：** 尚未附上完整 HTTP request/response、截圖或執行日誌；重建客戶的 `201` 回應亦未單獨回報。
- **關聯 Incident：** `INC0010002`。

### Step 17.4 — ServiceNow Incident Work Note（待確認）
- **目標：** 將 Step 17.3 的測試操作、HTTP `409`、更新前後 Company、客戶數量、根因假設與下一步記錄到 Incident `INC0010002` 的 Work notes。
- **目前狀態：** **PENDING**；已提供英文 Work Note 草稿，尚未收到使用者確認已儲存並出現在 Activity history。
- **下一步：** 使用者儲存 Work Note 並確認後，再檢視更新-by-external-ID 的最小設計、測試與實作；Incident 保持開啟。

## 11. Week 2 最新進度 — Step 17.4 完成與 Step 18 規劃（2026-11-16）

### Step 17.4 — ServiceNow Incident Work Note（狀態更新）
- **關聯紀錄：** `INC0010002`。
- **使用者回報：** `Step 17.4 PASS`，表示已完成先前指示的 Work Note 儲存與 Activity history 確認。
- **狀態：** **PASS（依使用者回報）**；取代第 10 節中此步驟的 PENDING 狀態。
- **紀錄內容：** 模擬 ERP 更新透過 `POST /customers` 回傳 HTTP `409`；CRM Company 維持 `Alpine Trading AG`，客戶數量維持 1；將錯誤映射至建立端點列為待驗證的根因假設。
- **證據限制：** 未直接存取 ServiceNow 或取得 Activity history 截圖，僅根據使用者確認記錄完成。
- **Incident 狀態：** 尚未回報關閉；後續應維持開啟直到修正與驗證完成。

### Step 18 — 規劃修正方案與自動化測試（待執行）
- **目標：** 使用 `external_id` 尋找既有 CRM 客戶並更新 Company，不建立重複紀錄，保留原有 UUID。
- **預期測試：** (1) 已有 `ERP-1001` 時更新 Company；(2) UUID 與客戶數量不變；(3) 重送相同資料具有冪等性；(4) 未知 `external_id` 的處理規則須先確認；(5) 無效資料遭拒絕；(6) 原有 CRM API 測試仍通過。
- **目前狀態：** **PENDING**。尚未確認 Git feature branch 是否建立，也未確認 Codex 對現有程式碼的完整分析；不假設程式已修改。
- **建議下一步：** 先確認 `git status` 與目前分支，再檢視 Codex 的現有程式碼分析與測試設計，決定最小可行的更新-by-external-ID 介面。先寫失敗測試，之後才實作。

## 12. Week 2 最新進度 — Step 18.1 Git 確認與 Step 18.2 TDD（2026-11-16）

### Step 18.1 — Git 分支與工作目錄確認
- **使用者執行：** `git status`、`git branch --show-current`。
- **實際輸出：** `On branch feature/erp-crm-sync`、`nothing to commit, working tree clean`、`feature/erp-crm-sync`。
- **Python 環境：** 終端機顯示 `(.venv)`。
- **狀態：** **PASS（依使用者提供的終端機輸出）**；已確認在功能分支，且沒有未提交變更。此結果取代第 11 節「尚未確認 Git feature branch」的舊狀態。

### Step 18.2 — TDD RED：先建立一個同步更新失敗測試（待執行）
- **目標：** 先檢視現有 FastAPI 路由、資料模型、測試 fixture 與儲存方式，再選擇最小且一致的更新-by-`external_id` API 設計。
- **第一個測試案例：** 先建立 `ERP-1001` 客戶，再模擬 ERP 將 Company 更新為 `Swiss Alpine Solutions AG`；期望沿用原 UUID，客戶總數不變。
- **執行規範：** 本階段僅允許 Codex 新增一個自動化測試，不修改產品程式碼、不提交 Git；單獨執行該測試，確認因功能尚未實作而失敗（RED）。
- **目前狀態：** **PENDING**；尚未收到測試檔案、測試名稱、pytest 輸出或 API 設計的實際檢視結果。
- **下一步：** 使用者執行 Codex 指令，回報測試路徑、建議端點與單一測試的 pytest 失敗輸出；再決定 GREEN 實作。

## 13. Week 2 最新進度 — Step 18.2 TDD RED 完成（2026-11-16）

### Step 18.2 — ERP 客戶更新自動化測試（RED）
- **狀態：** **PASS（TDD RED 階段，依使用者提供的 Codex／pytest 輸出）**；此 PASS 表示測試依預期失敗，**不表示功能已完成**。取代第 12 節的 PENDING 狀態。
- **測試檔案：** `tests/test_erp_sync.py`。
- **測試名稱：** `test_erp_sync_updates_existing_customer_without_duplicate`。
- **建議端點：** `PATCH /erp/customers/{external_id}`，以 `external_id` 尋找既有客戶並更新 Company。
- **測試資料：** `ERP-1001`、Anna Müller；原公司 `Alpine Trading AG`，目標公司 `Swiss Alpine Solutions AG`。
- **實際 pytest 結果：** `1 failed, 1 warning in 0.29s`；`tests/test_erp_sync.py:40` 的 `assert response.status_code == 200` 失敗，實際為 `404 Not Found`。
- **已知證據：** Codex 回報原客戶建立成功；更新請求因端點不存在而回傳 404。後續對 Company、UUID、持久化結果及客戶數量的斷言尚未執行，**不可記為已通過**。
- **警告：** 另有既存 TestClient 相依套件警告，與本次 404 失敗不同。
- **下一步（Step 18.3，PENDING）：** 僅實作使此測試通過的最小更新端點；執行單一測試確認 GREEN，再執行完整回歸測試。先不提交 Git、不修改 ServiceNow Incident 狀態。
- **範圍說明：** 本案為模擬 ERP→CRM 更新流程，尚未連接真實 ERP；先前 `INC0010002` 的根因仍屬實驗假設。

## 14. Week 2 最新進度 — Step 18.3 TDD GREEN 完成（2026-11-16）

### Step 18.3 — ERP→CRM 同步更新端點實作（GREEN）
- **狀態：** **PASS（依使用者提供的 Codex 與 pytest 結果）**；取代第 13 節 Step 18.3 的 PENDING。
- **新端點：** `PATCH /erp/customers/{external_id}`；透過完全相符的外部 ID 尋找客戶，更新 Company 並回傳原有 `Customer` 回應模型。
- **修改檔案：** `crm_api/main.py`（外部 ID 查找、更新 Company、沿用 UUID 與建立時間、依現有 UTC 慣例更新 `updated_at`）；`crm_api/models.py`（新增僅接受 Company 的請求模型，含驗證與拒絕未知欄位）。
- **單一測試：** `tests/test_erp_sync.py::test_erp_sync_updates_existing_customer_without_duplicate`，結果 `1 passed, 1 warning in 0.23s`。
- **完整測試：** `.venv/bin/python -m pytest -q`，結果 **`32 passed, 1 warning in 0.26s`**；空白格式檢查亦通過。
- **異常處理：** 未知 `external_id` 回傳 HTTP `404`；多筆相同外部 ID 導致歧義時回傳 HTTP `409`，兩者均不建立客戶。
- **已知限制：** (1) 客戶資料仍儲存在記憶體，重啟即清空；(2) `external_id` 未全面強制唯一；(3) 重送相同更新仍會推進 `updated_at`，因此尚未證實完整資源狀態的嚴格冪等性；(4) 既有 `StarletteDeprecationWarning`（TestClient/httpx）仍存在。
- **證據範圍：** 上述結果來自使用者貼上的 Codex／pytest 輸出；未直接存取本機原始碼或執行測試。雖然自動化測試通過，仍未以 Swagger UI 手動驗證修正後的流程，也未連接實際 ERP。
- **下一步（Step 18.4，PENDING）：** 使用 Swagger UI 建立或確認 `ERP-1001` 基準客戶，記錄 UUID 與客戶數量；呼叫新 PATCH 端點更新公司名稱；再以 GET 驗證 UUID 不變、Company 更新且客戶數量維持 1。將結果回填 Incident `INC0010002`，但在確認前不宣稱已解決。

## 15. Week 2 最新進度 — Step 18.4 手動 UAT（2026-11-16）

### Step 18.4.1 — 重建修正前基準客戶
- **背景：** FastAPI 重啟後，`GET /customers` 顯示空清單；此版本使用記憶體儲存，重啟後舊客戶資料不保留。
- **操作：** 使用 `POST /customers` 重建 Anna Müller，Email `anna.mueller@example.com`、Company `Alpine Trading AG`、`external_id` 為 `ERP-1001`。
- **使用者回報的新 UUID：** `cb4e7c4f-8754-448d-a0c0-d04321eb9566`。
- **證據限制：** 使用者提供新 UUID，但未另外提供重建 POST 的實際 HTTP 狀態碼或完整回應；不將該狀態碼視為已獨立驗證。

### Step 18.4.2 — ERP 同步修正 PATCH 手動驗收
- **狀態：** **PASS（依使用者回報）**。
- **測試端點：** `PATCH /erp/customers/ERP-1001`。
- **送出資料：** `{"company": "Swiss Alpine Solutions AG"}`。
- **實際 HTTP 狀態：** `200 OK`。
- **UUID：** `cb4e7c4f-8754-448d-a0c0-d04321eb9566`，使用者確認更新前後相同。
- **Company：** 使用者確認已更新為 `Swiss Alpine Solutions AG`。
- **更新後客戶數量：** `1`，未新增重複客戶。
- **判定：** 新的依 `external_id` 更新端點，已通過本次手動驗收案例；與 Step 17.3 透過建立端點得到 HTTP 409、公司未更新的模擬失敗形成修正前後對照。
- **限制：** 本次是實驗室模擬，尚未測試真實 ERP 連線；未取得完整 HTTP 回應、時間戳或截圖；未證明重複請求在時間戳層面的嚴格冪等性。
- **關聯 Incident：** `INC0010002`；尚未回報已記錄修正後的 Work note，也尚未確認 Incident 已解決。

### Step 18.4.3 — 重送相同 ERP 更新（待執行）
- **目的：** 以相同 `external_id` 與 Company 重送 PATCH，驗證回傳 HTTP 200、UUID 與客戶數量不變、Company 維持更新值。
- **注意：** 目前實作在重複更新時仍會改變 `updated_at`，因此只能驗證業務資料與客戶數量不重複，不能宣稱完整狀態的嚴格冪等性。
- **狀態：** **PENDING**。
- **後續：** 取得重送測試結果後，再更新 ServiceNow `INC0010002` 的修正驗證紀錄；維持 Incident 開啟，直到後續驗證與處置決策完成。

## 16. Week 2 最新進度 — Step 18.4.3 重複更新驗收（2026-11-16）

### Step 18.4.3 — 重送相同 ERP 更新
- **狀態：PASS（業務層級重複操作驗證；依使用者回報）**。此紀錄取代第 15 節 Step 18.4.3 的 PENDING 狀態。
- **端點：** `PATCH /erp/customers/ERP-1001`。
- **重送內容：** `{"company": "Swiss Alpine Solutions AG"}`。
- **實際 HTTP 狀態：** `200 OK`。
- **客戶 UUID：** `cb4e7c4f-8754-448d-a0c0-d04321eb9566`，使用者確認未改變。
- **Company：** 維持 `Swiss Alpine Solutions AG`。
- **客戶數量：** `1`，未產生重複客戶。
- **額外觀察：** 使用者明確回報重送相同內容後，`updated_at` 時間戳已改變。
- **判定：** 業務欄位與客戶識別之重複操作驗證 **PASS**；完整資源狀態的嚴格冪等性 **尚未達成**，因 `updated_at` 會變動。這是已知設計限制／待評估改善項目，不應記為整體無條件冪等。
- **證據來源與限制：** 以上為使用者透過 Swagger UI 執行後回報，未直接取得原始回應、截圖或精確時間戳數值；尚未測試真實 ERP 連線。
- **下一步（Step 18.5，PENDING）：** 將修正後驗證與時間戳觀察寫入 ServiceNow Incident `INC0010002` 的 Work notes；確認 Activity history 顯示新紀錄。保留 Incident 開啟，不先宣稱真實 ERP 整合已修復或根因已證實。

## 17. Week 2 最新進度 — Step 18.5 與 Step 19（2026-11-16）

### Step 18.5 — ServiceNow 修正措施與驗收證據紀錄
- **狀態：PASS（依使用者確認）**。本節取代第 16 節中 Step 18.5 的 PENDING 狀態。
- **關聯 Incident：** `INC0010002`。
- **執行內容：** 使用者確認已將修正措施、32 項自動化測試通過、手動 PATCH 驗收、重複更新測試與 `updated_at` 變動觀察記錄於 ServiceNow Work notes。
- **證據限制：** 未直接讀取 ServiceNow Activity history 或原始 Work note；狀態依使用者回報。
- **Incident 狀態：** 尚未收到已解決或已關閉的確認；不記錄為 Resolved／Closed。

### Step 19 — Incident 解決前審查（待執行）
- **狀態：PENDING**。
- **已驗證的實驗室結果：** 以 `external_id=ERP-1001` 更新現有客戶，HTTP 200、公司名稱更新、UUID 不變、客戶數量維持 1；重複相同更新不產生重複客戶。
- **尚存限制：** 重複相同 PATCH 會更新 `updated_at`；`external_id` 尚未全面保證唯一；資料僅存在記憶體；未驗證真實 ERP 連線。
- **下一步：** 確認模擬 Incident 的驗收標準，執行最後一次自動化回歸測試，評估是否可標示 Resolved；不直接宣稱真實 ERP 整合故障已排除。

## 18. Week 2 最新進度 — Step 19.1 最終回歸測試（2026-11-16）

### Step 19.1 — 最終自動化回歸驗證
- **狀態：PASS（依使用者提供的終端機輸出）**。
- **執行指令：** `.venv/bin/python -m pytest -q`。
- **實際結果：** `32 passed, 1 warning in 0.34s`；未出現失敗測試。
- **警告：** `StarletteDeprecationWarning`，來自 FastAPI／Starlette TestClient 使用 `httpx` 的相容性提醒；本次不影響測試通過，列為後續依賴套件檢視項目。
- **判定：** 現有自動化測試套件通過，支持本次 CRM–ERP 模擬修正的回歸驗證；不等同真實 ERP 整合或正式環境已驗證。
- **尚待確認：** 本次未提供 `git status` 輸出，故尚未確認工作目錄是否有未提交修改。

### Step 19.2 — Incident 解決條件審查（進行中）
- **關聯 Incident：** `INC0010002`。
- **已完成：** 模擬故障重現、修正端點實作、32 項自動化測試、PATCH 手動驗收、重複更新驗收、ServiceNow Work notes 紀錄（依使用者回報）。
- **待決事項：** 是否將此模擬 Incident 標記為 Resolved，須先確認驗收範圍僅限實驗室情境，並保留未完成事項於改善清單。
- **已知限制：** 重複 PATCH 會改變 `updated_at`、外部 ID 未全面保證唯一、記憶體儲存不持久、尚無真實 ERP 連線驗證。
- **下一步：** 檢查 `git status`，並確認模擬 Incident 的解決範圍，再撰寫 ServiceNow Resolution notes；目前不記為 Resolved 或 Closed。

## 19. Week 2 最新進度 — Step 19.2 Git 檢查與 Step 19.3 提交準備（2026-11-16）

### Step 19.2 — Git 工作目錄狀態檢查
- **狀態：PASS（依使用者提供之 `git status` 輸出）**。
- **目前分支：** `feature/erp-crm-sync`。
- **已修改、尚未暫存：** `crm_api/main.py`、`crm_api/models.py`。
- **尚未追蹤：** `tests/test_erp_sync.py`。
- **尚未提交：** `no changes added to commit`；未提供任何新提交紀錄。
- **評估：** 三個檔案與 ERP 同步功能的實作、驗證模型及自動化測試一致；須檢查暫存差異後才提交。此前最終回歸測試結果為 `32 passed, 1 warning in 0.34s`。

### Step 19.3 — 提交 ERP 同步功能
- **狀態：PENDING（尚未收到執行結果）**。
- **建議操作：**
  1. `git add crm_api/main.py crm_api/models.py tests/test_erp_sync.py`
  2. `git diff --cached --stat`
  3. `git diff --cached --check`
  4. 確認僅包含預期變更且無空白字元錯誤後，執行 `git commit -m "Implement ERP customer sync by external ID"`
  5. `git status` 與 `git log -1 --oneline` 驗證提交與工作目錄狀態。
- **注意：** 目前不合併至 `main`，也不將 ServiceNow Incident `INC0010002` 標示為已解決或已關閉。

## Step 22 — ERP–CRM Synchronisation Release Verification

- **狀態：PASS（依使用者提供的已驗證結果）**。
- **證據來源：** 以下為使用者提供的 release verification evidence；本次文件更新未重新執行 Git merge、pytest 或查詢 ServiceNow。

### 合併與版本驗證

| 項目 | 已驗證結果 |
| --- | --- |
| Feature branch | `feature/erp-crm-sync` |
| Target branch | `main` |
| Merge method | fast-forward（`--ff-only`） |
| Previous main commit | `982353e` |
| Final merged commit | `f4cfb75` |
| Files changed | 5 |
| Changes | 826 insertions, 1 deletion |
| Merge conflicts | none |
| Post-merge regression | `32 passed, 1 warning in 0.35s` |
| Git working tree | clean（驗證當時） |
| Release scope | 僅限 local `main` branch |

### Incident 與改善項目狀態

- **ServiceNow Incident：** `INC0010002`，狀態為 **Resolved**；此最新回報取代前文尚待確認是否解決的紀錄，不代表 Closed。
- **Improvement backlog：** `IMP-001` 至 `IMP-004` 均維持 **Open**。本次合併與 Incident 解決不代表改善項目已完成。
- **已知限制：** 尚未測試 real ERP integration 或 production deployment；不得將本次結果解讀為正式環境發佈授權。

### 驗證結論與後續行動

ERP–CRM synchronisation 功能已透過 fast-forward 合併至 local `main`，合併後 regression tests 為 `32 passed, 1 warning in 0.35s`，且驗證當時 Git working tree 為 clean。此結論僅適用於已回報的本機實驗室範圍；本次新增 learning log 後的工作目錄狀態不包含在該 clean 證據內。

後續依 `docs/ERP_CRM_Improvement_Backlog.md` 追蹤四項 Open 改善，並分別規劃 real ERP integration validation 與 production deployment 驗證。本節僅記錄既有結果，未執行新的合併、部署、Git commit 或 ServiceNow 狀態變更。

## Step 24 — IMP-001 ERP External ID Uniqueness

- **紀錄日期：** 2026-11-19。
- **狀態：** 實作與測試驗證完成；**尚未 released**。
- **關聯改善：** `IMP-001`；關聯 Incident：`INC0010002`。
- **證據來源：** TDD、boundary tests 與下列 TestClient UAT 為先前對話中直接執行並取得的結果；完整 regression 結果依本次使用者提供的數據記錄。本次文件更新未重新執行測試。

### Problem — 資料完整性風險

- 修正前，`POST /customers` 與 `PATCH /customers/{customer_id}` 均接受已由其他客戶使用的 non-null ERP external ID。
- 不同 CRM UUID 因此可能對應同一 ERP external ID，造成 CRM–ERP synchronisation 的識別歧義與 data-integrity 風險。

### Solution — 建立與更新時檢查唯一性

- `POST /customers` 對重複 non-null external ID 回傳 HTTP `409 Conflict`，不建立新客戶。
- `PATCH /customers/{customer_id}` 採用相同規則，於修改紀錄前拒絕與其他客戶衝突的 external ID，避免 partial update。
- 保留 exact、case-sensitive matching；`ERP-1001` 與 `erp-1001` 視為不同識別值。
- 允許多位客戶的 `external_id` 為 `null`，亦允許客戶保留自己的既有 external ID。
- 原有 case-insensitive email uniqueness validation 維持不變。
- 相關實作位於 `crm_api/main.py`；新增測試位於 `tests/test_erp_sync.py`，未因此變更 API response models。

### TDD Evidence — RED → GREEN

| Scenario | Test | RED 證據 | GREEN 證據 |
| --- | --- | --- | --- |
| Create duplicate | `test_create_customer_rejects_duplicate_external_id` | 預期 HTTP 409，實際 HTTP 201；`1 failed, 1 warning in 0.25s` | 加入建立檢查後，`1 passed, 1 warning in 0.19s` |
| Update duplicate | `test_update_customer_rejects_duplicate_external_id` | 預期 HTTP 409，實際 HTTP 200；`1 failed, 1 warning in 0.24s` | 加入更新檢查後，`1 passed, 1 warning in 0.23s` |

RED 階段確認缺少 uniqueness enforcement；斷言失敗後的資料保留檢查當時未執行。GREEN 階段維持原測試期望，透過最小 application-code change 讓測試通過。

### Boundary Tests

| 邊界條件 | Test | 結果 |
| --- | --- | --- |
| 多位客戶可使用 null external ID，保留不同 UUID 與兩筆紀錄 | `test_multiple_customers_can_have_null_external_id` | PASS；`1 passed, 1 warning in 0.22s` |
| 更新姓名時可保留自己的 external ID，UUID 不變且仍僅一筆紀錄 | `test_update_customer_can_retain_own_external_id` | PASS；`1 passed, 1 warning in 0.26s` |
| 不同大小寫 external ID 可分別使用，保留原值與不同 UUID | `test_external_id_uniqueness_is_case_sensitive` | PASS；`1 passed, 1 warning in 0.23s` |

### Regression Testing

- **完整 regression 結果（使用者提供）：** `37 passed, 1 warning in 0.42s`。
- **判定：** 無 test failures；現有測試套件與 IMP-001 新增案例均通過。
- **證據限制：** 本次未重新執行完整 suite，不將使用者提供的執行時間記為本次獨立量測結果。

### UAT Results

以下 UAT 使用 FastAPI TestClient 對實際 API endpoints 執行，各自在 isolated process 中以空的 in-memory store 開始，結束後清除資料；未使用真實 ERP connector。

#### UAT-IMP001-01 — 建立時拒絕重複 external ID

- **狀態：PASS**。
- **實際結果：** 建立 customer A（`ERP-UAT-1001`）回傳 HTTP `201`；以不同 email、相同 external ID 建立 customer B，回傳 HTTP `409`；`GET /customers` 回傳 HTTP `200`。
- **驗證：** 僅 customer A 存在，其原 UUID、external ID 與完整紀錄保持不變；customer B 未建立。
- **Customer A UUID：** `6176dd61-7c41-468a-98db-ae5090998876`。

#### UAT-IMP001-02 — 更新時拒絕重複 external ID

- **狀態：PASS**。
- **實際結果：** 建立 customer A（`ERP-UAT-2001`）與 customer B（`ERP-UAT-2002`）均回傳 HTTP `201`；PATCH customer B 使用 A 的 external ID，回傳 HTTP `409`；`GET /customers` 回傳 HTTP `200`。
- **驗證：** 恰有兩筆紀錄；兩位客戶的原 UUID、external ID、所有欄位及 timestamps 均不變，**未發生 partial update**。
- **Customer A UUID：** `1406dd47-4ca4-4e2f-8380-6a0fd06c678b`。
- **Customer B UUID：** `1654ea5e-3f9a-4151-8f2f-d73b7214236c`。

### Known Warning

- 既有 `StarletteDeprecationWarning` 涉及 TestClient 使用 `httpx` 的 deprecation 提醒。
- 該 warning 對本次變更為 non-blocking，未造成測試失敗；仍須獨立追蹤 dependency maintenance，不能記為已修復。

### Application Manager Learning

- **Data integrity 與 uniqueness constraints：** 在建立與更新兩條寫入路徑一致保護識別值，並明確定義 null、大小寫及保留自身值的規則。
- **TDD RED–GREEN：** 先以失敗測試證明缺陷，再以最小修正滿足原 acceptance criteria，保留修正前後證據。
- **Regression testing：** 單一測試確認修正方向，完整 suite 檢查既有 API 行為，區分 failure 與 non-blocking warning。
- **UAT acceptance criteria：** 除 HTTP status 外，同時驗證紀錄數量、UUID、欄位與 timestamps，確認拒絕操作沒有 partial update。
- **Safe change and release management：** 測試通過與 release 分開記錄；本節不代表已提交、合併、部署或取得 production authorisation。

### 範圍與下一步

本節僅記錄 IMP-001 的實作及驗證成果，未變更 backlog 狀態，亦未將 IMP-001 標記為 released。後續 commit、review 與 release 須另行執行並保存證據；本次不進行 Git commit 或 release。Real ERP integration 與 production deployment 仍未驗證。

### Final Release and Closure — 最終發佈與結案

- **證據來源與狀態更新：** 以下 merge、完整 regression 與 working tree 結果依使用者提供的已驗證資料記錄，本次未重新執行。此最新紀錄取代 Step 24 前文「尚未 released」與待辦 release 的歷史狀態；原紀錄保留以呈現流程。
- **Code review：** 兩項 Minor findings 均已處理：README 已更正 non-null external ID uniqueness 文件；PATCH atomicity regression test 已加入有效 name change 與衝突 external ID，並比較兩位客戶完整的 before/after records，確認 UUIDs、所有欄位及 timestamps 均未改變。
- **Final regression（before merge）：** `37 passed, 1 warning in 0.41s`；無 test failures。
- **Final regression（after merge）：** `37 passed, 1 warning in 0.42s`；無 test failures。兩次均為既有 non-blocking TestClient/httpx `StarletteDeprecationWarning`。
- **Git release：** Feature branch 為 `feature/erp-external-id-uniqueness`，feature commit 為 `b5b5b6a`；target branch 為 `main`，採用 **Fast-forward** merge，無 merge conflicts。
- **Working tree：** 驗證完成當時為 clean；此證據不涵蓋本次 learning log 編輯後的狀態。
- **Closure：** `IMP-001` 狀態為 **Completed**，`docs/ERP_CRM_Improvement_Backlog.md` 已更新。
- **Release scope：** 僅限 **Local main branch**；remote deployment 與 production deployment 均未驗證，不代表 production authorisation。
- **Remaining improvement backlog：** `IMP-002` — Persistent storage；`IMP-003` — ERP PATCH idempotency；`IMP-004` — Actual ERP integration。

本次僅補充 learning log，未執行新的 Git commit、merge、push 或 deployment。

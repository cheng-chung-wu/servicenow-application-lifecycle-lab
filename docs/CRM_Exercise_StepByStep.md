# CRM_Exercise_StepByStep

**Project:** ServiceNow Application Lifecycle Lab\
**Purpose:** End-to-end learning, execution, troubleshooting and evidence log for an Application Manager interview portfolio\
**Document version:** 1.0\
**Last updated:** 15 November 2026\
**Status:** Week 1 completed; Week 2 ServiceNow setup underway\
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
| Week 2 | Incident List | 待確認 | 尚未回報是否已進入 Incidents |
| Week 2 | Incident / Problem / Change / Release | 未開始 | 待逐步記錄 |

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
- **預定操作：** 點擊 `All` → 搜尋 `Incident` → 開啟 `Incidents` → 檢查清單。
- **執行日期：** 待填。
- **實際操作：** 待填。
- **畫面／結果：** 待填。
- **狀態：** 待確認，尚未回報完成。
- **證據：** 待填。

### Step 15 — 建立 CRM–ERP Synchronisation Incident（預定）
- **Business scenario：** ERP 客戶資料未正確同步至 CRM，造成資料不一致。
- **預定 Short description：** `CRM customer data not synchronised with ERP system`
- **預定紀錄：** Incident number、影響範圍、重現步驟、Priority 判斷、Assignment、Work notes、State、Resolution。
- **實際執行：** 待填。
- **結果與證據：** 待填。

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

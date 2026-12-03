# Step 25.3.10 — IMP-002 SQLite Persistence Requirements and Evidence

| 項目 | 內容 |
| --- | --- |
| Project | ServiceNow Application Lifecycle Lab |
| Document version | 1.2 |
| 原始設計日期 | 2026-11-23 |
| 證據更新日期 | 2026-12-01 |
| Implementation baseline | `main` at `66afb5c` |
| IMP-001 | Completed in the local lab |
| IMP-002 | SQLite 已實作，manual UAT 與 operational recovery 尚待驗證 |
| Historical regression baseline | 37 passing tests（導入 SQLite 前） |
| Verified automated regression | 58 passed, 1 TestClient deprecation warning（2026-12-01，Python 3.14.2） |

本文件保留 Step 25.3.10 的設計基線，並記錄本機實作與測試證據。
`UAT-V2-006` 的手動 stop/start 驗證尚未完成，`UAT-DEF-001` 仍開啟，
正式 Business UAT sign-off 尚未取得。發佈決策為模擬 NO-GO。詳見
[Demo Supporting Document](CRM_Application_Lifecycle_Demo_Support.md)。

## 1. Business Problem and Objective

導入 SQLite 前，CRM customer records 儲存在 process-local dictionary，application restart
或 development reload 後會消失。這使 lab 資料無法持續使用，亦可能因重新建立
customer 而改變 UUID，影響 CRM–ERP synchronisation 的追蹤與驗證。

IMP-002 目標是以 SQLite file 提供持久儲存，在保持既有 API contracts、validation
與 IMP-001 uniqueness rules 的前提下，讓已成功寫入的 customer records 在 restart
後仍可讀取。本 baseline 僅適用於 local lab，不代表 production readiness。

## 2. Scope and Out of Scope

### In Scope

- 使用 Python `sqlite3` standard library 與獨立、最小的 storage module。
- 使用新的空 database；default path 為 `data/crm.sqlite3`，支援 `CRM_DB_PATH`。
- 將既有 customer creation、listing、retrieval、UUID PATCH 及 ERP PATCH 改接 SQLite。
- 明確管理 schema initialisation、connections、transactions、rollback 與 error mapping。
- 保留資料完整性規則，新增 persistence tests，調整 fixture 以隔離 test databases。
- 定義 WAL、手動 backup／restore procedures 與 recovery verification。

### Out of Scope

- 不搬移既有 in-memory customer data；不新增 data import 或 migration workflow。
- 不實作 IMP-003：相同 PATCH 仍依現有行為更新 `updated_at`。
- 不新增 DELETE endpoint、authentication、真實 ERP connector 或 background synchronisation。
- 不新增 scheduled backups 或 backup／restore API endpoints。
- 不進行 remote deployment、production deployment 或 production release authorisation。
- 本文件不建立或初始化 database，不執行 schema migration，也不變更 application/tests。

## 3. Historical and Implemented Architecture

### Historical In-Memory Architecture

- `crm_api/main.py` 同時包含 routes、dictionary storage、查找與 uniqueness checks。
- Store 為 `dict[UUID, Customer]`，以 process-local `Lock` 保護讀寫。
- `crm_api/models.py` 負責 Pydantic request validation 與 response models。
- Tests 使用 TestClient；fixture 直接清除 dictionary。
- UUID 在建立時產生；timestamps 使用 timezone-aware UTC datetime。

### Implemented SQLite Architecture

```text
FastAPI routes / Pydantic models
              |
      minimal storage module
              |
       sqlite3 / SQLite file
```

Routes 保留 HTTP contract；storage module 管理 SQL、row mapping、connections
與 transactions。不得在 database 與 dictionary 之間維持兩份獨立的 authoritative data。
已確認使用 `crm_api/storage.py` 的 concrete `CustomerStorage` class；不引入 ORM、
generic repository 或 abstract framework。五個 customer business operations 為：

- `create_customer(payload: CustomerCreate) -> Customer`
- `list_customers() -> list[Customer]`
- `get_customer(customer_id: UUID) -> Customer`
- `update_customer(customer_id: UUID, payload: CustomerUpdate) -> Customer`
- `update_erp_customer(external_id: str, payload: ERPCompanyUpdate) -> Customer`

另提供 `initialise() -> None`，在 startup 建立新 schema 或驗證既有 schema。
Storage instance 保存 database path，不保存跨 operation 共用的 connection。
Routes 保留 HTTP mapping；storage 不直接拋出 FastAPI `HTTPException`。

Application 採用 `create_app(db_path=...)` factory 與 FastAPI lifespan，透過 app-local
storage instance 供 routes 使用。Lifespan 在接受 requests 前完成 schema initialisation
及 validation；不相容 schema 或任何 initialisation error 均使 startup 失敗。
Module import 與 factory 建構不得建立 database。不得自動刪除資料、修補不相容 schema
或執行 migration。

既有 endpoints 為 `GET /health`、`POST /customers`、`GET /customers`、
`GET /customers/{customer_id}`、`PATCH /customers/{customer_id}` 及
`PATCH /erp/customers/{external_id}`。不存在 DELETE endpoint；ERP PATCH 是本機 API
能力，不代表已存在或驗證真實 ERP integration。

## 4. Confirmed Design Decisions

以下均為 Step 25.3.10 已核准、確認的設計，不再列為待決事項：

| 決策 | 已確認內容 |
| --- | --- |
| Database access | Python `sqlite3` standard library |
| Initial data | 新的空 database；不搬移既有 in-memory data |
| Path precedence | explicit `create_app(db_path=...)` > `CRM_DB_PATH` > `data/crm.sqlite3` |
| Relative paths | 所有 relative database paths 由 project root 解析，不依 process working directory |
| Storage | `crm_api/storage.py`；一個 concrete `CustomerStorage`、五個 customer operations、一個 `initialise()` |
| Schema | 第 6 節九欄位；初版無額外 CHECK constraints |
| Ordering | `ORDER BY sequence ASC`；更新保留 sequence |
| Lifecycle | App factory + lifespan；startup 初始化及驗證 schema，失敗即停止 startup；import 不建立 database |
| Transactions | 每個 storage operation 一個 connection；writes 使用 `BEGIN IMMEDIATE`；5-second connection timeout；atomic commit/rollback |
| Retry | 無 automatic retry；SQLite 最多等待設定的 lock timeout 不等於額外 application retry |
| Error mapping | 保留 404/409/422；暫時 database unavailability 為 503，unexpected storage failure 為 500 |
| Diagnostics | Safe public messages；internal diagnostic logging；initialisation error 使 startup 失敗 |
| Journal | WAL；database、WAL、SHM files 不納入 Git |
| Backup（操作方案待完成） | `sqlite3.Connection.backup()`；獨立 SQLite backup files；不覆寫最後已驗證 backup |
| Restore（操作方案待完成） | Application 停止時才 restore；完成後驗證 schema 與 data integrity；文件化手動程序 |
| Compatibility | 保留 API contracts、Python email.casefold()、原始 email、case-sensitive external ID、UUID／UTC round-trip、PATCH omitted/null behaviour |
| IMP-003 | 不實作；保留既有 `updated_at` behaviour |

新的 database 起初沒有舊紀錄，因此「保留 UUID 與 timestamps」是指寫入新 database
後的持續保留，並非承諾保留未搬移的舊 process 資料。第 7 節列出已驗證的實作證據與範圍。

## 5. Functional Requirements

- 成功 creation 或 PATCH 必須完成 commit 才回傳成功；restart 使用相同 database 時
  應可取得已提交結果。
- 保留 `Customer` response fields：`id`、`name`、`email`、`company`、`external_id`、
  `created_at`、`updated_at`；內部 database 欄位不得出現在 API response。
- 保留 generated UUID、UTC timestamp precision、email display casing 與 Unicode data。
- PATCH 使用 supplied fields；omitted fields 不變。UUID PATCH 仍可將 company 或
  external ID 清為 null，但 name/email 不可為 null。ERP PATCH 仍只接受有效 company。
- 保留 HTTP 201/200、404/409/422 及既有 `detail` 內容與 validation rules。
- `GET /health` 維持現有 response；本項不增加 database-readiness contract。
- Database path、初始化方式及測試設定必須可重現並文件化；正常 startup 不得清空既有資料。

## 6. Data Integrity and Transaction Requirements

### Logical Data Design

以下九欄位 schema 已確認；`sequence` 與 `email_key` 不出現在 API response：

| 欄位 | 已確認 SQLite representation | 必須維持的規則 |
| --- | --- | --- |
| `sequence` | `INTEGER PRIMARY KEY` | 內部插入順序，更新時不改變 |
| `id` | `TEXT NOT NULL UNIQUE` | Canonical UUID string，更新時不重新產生 |
| `name` | `TEXT NOT NULL` | 保留現有 Pydantic validation |
| `email` | `TEXT NOT NULL` | 保留原始顯示值 |
| `email_key` | `TEXT COLLATE BINARY NOT NULL UNIQUE` | 由 Python `email.casefold()` 產生，僅供內部 uniqueness |
| `company` | Nullable `TEXT` | 保留 null semantics |
| `external_id` | Nullable `TEXT COLLATE BINARY UNIQUE` | exact、case-sensitive；允許多個 NULL |
| `created_at` | `TEXT NOT NULL` | 明確 UTC ISO 8601，保留 precision |
| `updated_at` | `TEXT NOT NULL` | 明確 UTC ISO 8601，僅依現有寫入規則變更 |

初版不加入額外 CHECK constraints；既有格式與長度驗證保留於 Pydantic。List query 必須
使用 `ORDER BY sequence ASC`，不以 UUID 或 timestamp 代替插入順序。

不可用 SQLite `NOCASE` 或 `lower()` 默默取代 Python `casefold()`。使用 `email_key`，
每次 email 寫入必須在同一 transaction 更新其 key。空字串 external ID 目前屬 non-null
值；不得在 IMP-002 擅自加入 trimming、case conversion 或新 validation。

### Transaction Boundaries

- 每個 storage operation 開啟一個 connection，設定 5-second connection timeout，
  並在同一同步執行範圍可靠關閉；不跨 request threads 共用 connection。
- 每次 POST 或 PATCH 使用 `BEGIN IMMEDIATE` 啟動 atomic write transaction，涵蓋必要的 customer lookup、
  uniqueness checks、寫入及最終紀錄讀取；完成 commit 後才回傳成功。
- UUID PATCH 與 ERP PATCH 的 read–modify–write 必須避免 stale read 導致 lost update；
  不得在未受保護的讀取後覆寫其他 concurrent request 的修改。
- GET 使用短暫 read operation，完整讀取結果後結束 connection／transaction，不修改 timestamps。
- Schema initialisation 是獨立 lifecycle 操作，不得於每次 request 重建或清空資料。
- Application checks 與 database constraints 必須共同保護唯一性；process-local Lock
  不能取代跨 connection 的 database constraints。
- 使用 parameterised SQL；不得以 `INSERT OR REPLACE` 規避 duplicate conflicts。
- 不進行 automatic retry；transaction 失敗時 rollback，commit 成功前不得回傳 success。
- 使用 WAL journal mode；初始化時設定並驗證，不能默默以其他 mode 繼續啟動。

### Error Handling and Rollback

- Duplicate email：HTTP 409，`Email already belongs to a customer`。
- Duplicate external ID：HTTP 409，`External ID already belongs to a customer`。
- Unknown customer：HTTP 404，`Customer not found`。
- ERP ambiguous match 的既有 HTTP 409 detail 為 `External ID matches multiple customers`；
  UNIQUE constraint 導入後正常資料不應出現該狀態，不得改為任意挑選第一筆。
- Invalid request 仍由 Pydantic/FastAPI 回傳 HTTP 422。
- Database constraint failure 必須 rollback，並依實際 conflict 映射既有 detail；保留現有
  email-first validation precedence，不得將所有 `IntegrityError` 一律視為 external ID conflict。
- Write、commit 或其他 transaction failure 必須 rollback；所有欄位與 timestamps 保留原值，
  並可靠關閉 connection。不得在失敗時回傳 success 或洩露 raw SQL/database path。
- Request-time temporary database unavailability 回傳 HTTP 503；unexpected storage failure
  回傳 HTTP 500。依原因分類，不以單一 `OperationalError` 類別一律判定為暫時故障。
- Public detail 使用固定、安全訊息，不暴露 SQL、檔案路徑、stack trace 或 customer data；
  internal diagnostic logging 保留故障原因與必要 exception context，避免記錄 credentials／敏感 payload。
- Initialisation errors 一律使 startup 失敗並記錄 diagnostics，不以 HTTP response 取代啟動失敗，
  不靜默改回 in-memory storage。實作透過 `StorageUnavailable` 回傳 503（`Database temporarily unavailable`），
  其他未另行對應的 storage error 回傳 500（`Customer storage operation failed`）。

## 7. Acceptance Criteria AC-01 through AC-08

勾選表示 repository 證據支持該項在 local lab 的技術驗收。Restart 測試會結束
第一個 TestClient lifespan，再以相同暫存 database 啟動新的 app instance。
手動 stop/start UAT 另行記錄。

- [x] **AC-01 — Restart persistence：** 建立 customer 後關閉 app，再以相同 database file
  啟動新的 app instance／process；GET 可取得該紀錄，UUID、external ID、所有欄位及
  timestamps 不變。
- [x] **AC-02 — Update persistence：** UUID PATCH 與 ERP PATCH 的成功更新均可在 restart
  後取得；不建立 duplicate customer，UUID 與 `created_at` 保持不變。
- [x] **AC-03 — Email integrity：** Creation/update 保留 Python `casefold()` uniqueness
  與原始 email display value；包括 Unicode casefold 情境，衝突仍回傳既有 HTTP 409 detail。
- [x] **AC-04 — External ID integrity：** Creation/update 拒絕重複 non-null external ID，
  回傳既有 HTTP 409 detail；exact case-sensitive matching、多個 NULL 及保留自身值均通過。
- [x] **AC-05 — Atomicity：** 衝突 PATCH 同時帶入有效 business field change 時，rollback
  保留兩位 customer 的完整紀錄、UUIDs 與 timestamps；受控 write failure 亦不留下部分更新。
- [x] **AC-06 — API compatibility：** 既有 37 個 regression cases 的驗證目的全部保留並通過；
  response models、status/detail、PATCH null/omitted semantics 及現有 timestamp behaviour 不變。
- [x] **AC-07 — Test isolation：** 每個 test 使用獨立 temporary database；需驗證跨 app instance 持久性時，
  同一測試內刻意共用暫存 file；測試不接觸 `data/crm.sqlite3` 或使用者指定的 lab file。
- [x] **AC-08 — Configuration and operation：** Default path 與 `CRM_DB_PATH` override 經驗證；
  初始化不清除既有資料，database／connections 可正確關閉；README 記錄 startup、database
  location、test setup、restart verification 與 rollback limitations，runtime database files 不納入 Git。

| 驗收項目 | Repository evidence |
| --- | --- |
| AC-01–02 | [Persistence tests](../tests/test_persistence.py) 驗證 creation、UUID PATCH 與 ERP PATCH 在新 app instance 啟動後保留資料與識別值。 |
| AC-03–05 | [Persistence tests](../tests/test_persistence.py)、[ERP tests](../tests/test_erp_sync.py) 與 [storage tests](../tests/test_storage.py) 驗證 Unicode email、external ID 邊界、衝突前後資料一致，以及 SQL 寫入後發生轉換失敗時的 rollback。 |
| AC-06 | [Customer tests](../tests/test_customers.py) 與 [ERP tests](../tests/test_erp_sync.py) 保留原有 37 個 regression cases 的 assertions，fixtures 改用 SQLite。完整 suite 共 58 項通過。 |
| AC-07–08 | Tests 使用 `tmp_path` 隔離 database。Persistence tests 驗證 explicit／environment／default path 及 startup 保留資料。[Storage implementation](../crm_api/storage.py) 關閉 operation connections，[README](../README.md) 說明操作方式，[Git exclusions](../.gitignore) 涵蓋 runtime database 與 sidecar files。 |

## 8. Original Test Strategy and Verified Results

以下保留原始測試計畫。已確認的結果列於本節末及第 7 節。

1. **TDD RED：** 先新增 restart persistence test，證明同一暫存 file 在新 app instance
   中保留紀錄；不得只讀取同一 process 的殘留 dictionary 或同一 connection。
2. **Fixture isolation：** 使用 pytest `tmp_path` 與明確 app configuration／dependency
   injection；fixture 不再依賴 `customers.clear()`，且在 teardown 關閉資源。
3. **Regression：** 保留既有 37 cases 的 assertions 與 business expectations；fixture
   因 storage 替換而調整，不代表可以放寬 acceptance criteria。
4. **Integrity：** 測試 database constraints、Python casefold、display values、case-sensitive
   external IDs、多個 NULL、own-ID update、null clearing 與完整 rollback。
5. **Concurrency／failure：** 使用獨立 connections 驗證衝突時至多一筆成功寫入；驗證受控
   transaction failure 不產生 partial changes，驗證 5-second timeout、503/500 分類與無 automatic retry。
6. **Ordering／schema：** 驗證 `sequence` insertion ordering、更新不改變排序、startup schema
   validation、不相容 schema 拒絕啟動，以及 import 不建立 database。
7. **Backup／recovery：** 在 isolated temporary paths 使用 backup API，停止測試 app 後 restore；
   驗證 schema、integrity、完整 records 與 API responses，且不覆寫最後已驗證 backup。
8. **Configuration／WAL：** 驗證 explicit path 優先、environment override、project-root relative
   resolution、WAL mode 與 test database 不接觸 lab file。
9. **UAT：** 實際 stop/start local application，比對 UUID、external ID 與 timestamps；
   記錄 expected/actual results。TestClient 與人工 ERP request 均標為 simulated testing。

原有 baseline 為 37 項。2026-12-01 完整 suite 為 **58 passed, 1 warning**。
測試驗證實際 SQLite write lock 會回傳安全的 503，解除鎖定後寫入可恢復。
[Backup/restore tests](../tests/test_backup_restore.py) 使用暫存 database 驗證
WAL 中已提交的資料、備份完整性及還原後的 API 啟動。
[Snapshot experiment](../tests/test_backup_snapshot.py) 驗證同一 connection 上的讀取快照。
正式操作程序、保留策略與失敗復原演練仍待完成。

## 9. Migration and Rollback Considerations

- **Initial transition：** 使用新的空 database；不搬移 in-memory records。停止舊 process
  後其資料可能消失，不能宣稱 SQLite 自動保留了該資料；所需 synthetic data 必須重新建立。
- **Schema lifecycle：** 新 database 建立核准 schema；既有 database 必須先驗證相容性。
  不相容時 fail startup，不自動補欄位、DROP／重建 table、刪除資料或 migration。
- **Rollback：** 回復舊 application code 不會讓舊版 dictionary 自動讀取 SQLite。
  Rollback 前應停止寫入並透過 backup API 保留一致 snapshot；不得直接刪除 database 當作回復。
- **Data after rollback：** 新增或更新於 SQLite 的紀錄不會自動出現在舊版 API 中。
  後續恢復 SQLite 版本時須明確選擇 database 及相容 schema，避免遺漏或覆寫資料。
- **Backup procedure：** 手動使用 `sqlite3.Connection.backup()` 將 source snapshot 寫至獨立、
  新的 SQLite file；驗證 schema 與 data integrity 後才標為 verified。保留最後 verified backup，
  新備份失敗不得覆寫或刪除它；不以直接複製運行中的 WAL database file 代替 backup API。
- **Restore procedure：** 先停止 application 並關閉所有 connections，保存目前 database 的可回復
  狀態，再從選定 backup restore。妥善處理舊 WAL／SHM，避免套用到 restored database。
  Restore 後驗證 schema、SQLite integrity、uniqueness、email keys 及 UUID／timestamps，
  再執行 startup／API verification；驗證失敗不得視為 recovery 成功。
- **Operational documentation：** 後續文件須列出可重現的 manual backup／restore commands、
  驗證與失敗處理步驟；不新增 scheduled backups 或 API endpoints。
- **Git exclusions：** `.gitignore` 已排除 `*.sqlite3`、`*.db` 及相應的 WAL／SHM sidecars。
- **Release evidence：** Commit、merge、regression、restart UAT 與 backup／rollback 操作
  須另外記錄；本 requirements baseline 不等同 release approval。

## 10. Remaining Verification and Operational Risks

- 完成 `UAT-V2-006`，以同一 database file 實際停止並重啟本機 server，記錄 UUID、external ID、欄位及 timestamps 的 expected/actual results。
- 完成並演練 operational backup／restore 程序，包括 backup 命名與保留、sidecar 處理、失敗復原、integrity check 及 API 驗證。
- Schema validation、path handling、storage errors、UTC serialisation 與 logging 已實作於 `crm_api/storage.py` 及 `crm_api/main.py`。Crash recovery、多 worker、高負載及 remote storage 仍未驗證。

SQLite 適合此單機小型 lab，WAL 下寫入仍可能出現 lock contention。
IMP-003 與 IMP-004 維持獨立範圍。Production deployment 與 readiness 不在已驗證範圍內。

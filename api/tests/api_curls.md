# API Curl Commands for Manual Testing (Apifox Import)

## 1. Stocks Endpoints

### 1.1 Batch Refresh Stocks (批量刷新股票数据)
Triggers an asynchronous Celery task to refresh stock data for a specific market.

**Curl Command (Full Refresh with Options):**
```bash
curl --location --request POST 'http://localhost:8000/api/v1/stocks/refresh-batch' \
--header 'Content-Type: application/json' \
--data-raw '{
    "market": "cn",
    "mode": "full",
    "days_back": 60,
    "slow_refresh": true
}'
```

**Curl Command (Range Refresh):**
```bash
curl --location --request POST 'http://localhost:8000/api/v1/stocks/refresh-batch' \
--header 'Content-Type: application/json' \
--data-raw '{
    "market": "us",
    "mode": "range",
    "start_date": "2023-01-01",
    "end_date": "2023-12-31"
}'
```

### 1.2 Get Stocks List (获取股票列表)
Retrieves a paginated list of stocks with filters.

**Method:** GET
**URL:** `http://localhost:8000/api/v1/stocks`

**Curl Command (Default - CN Market, Page 1):**
```bash
curl --location --request GET 'http://localhost:8000/api/v1/stocks?market=cn&page=1&per_page=20'
```

**Curl Command (US Market with Tag Filter):**
```bash
curl --location --request GET 'http://localhost:8000/api/v1/stocks?market=us&page=1&per_page=20&tag=tech'
```

**Curl Command (With Rating Filter):**
```bash
curl --location --request GET 'http://localhost:8000/api/v1/stocks?market=cn&rating_min=3'
```

### 1.3 Get Stock Detail (获取股票详情)
Retrieves detailed information for a specific stock, including tags and latest price.

**Method:** GET
**URL:** `http://localhost:8000/api/v1/stocks/{market}/{code}`

**Curl Command:**
```bash
curl --location --request GET 'http://localhost:8000/api/v1/stocks/cn/600519'
```

### 1.4 Update Stock Info (更新股票基本信息)
Update basic information and tags for a stock.

**Method:** PUT
**URL:** `http://localhost:8000/api/v1/stocks/{market}/{code}`

**Curl Command (Update Name and Tags):**
```bash
curl --location --request PUT 'http://localhost:8000/api/v1/stocks/cn/600519' \
--header 'Content-Type: application/json' \
--data-raw '{
    "name": "贵州茅台(Updated)",
    "remark": "白酒龙头",
    "tags": ["核心资产", "白酒"]
}'
```

### 1.5 Get Stock History (获取股票K线历史数据)
Retrieves historical price data for a specific stock.

**Method:** GET
**URL:** `http://localhost:8000/api/v1/stocks/{market}/{code}/history`

**Curl Command (Default - Last 365 Days):**
```bash
curl --location --request GET 'http://localhost:8000/api/v1/stocks/cn/000001.SS/history'
```

**Curl Command (Custom Date Range):**
```bash
curl --location --request GET 'http://localhost:8000/api/v1/stocks/history/us/AAPL?start_date=2023-01-01&end_date=2023-12-31'
```

## 5. Scans Endpoints (扫描管理)

### 5.1 Scan Stocks Near MA (均线附近股票扫描)
Triggers an asynchronous Celery task to scan for stocks near a Moving Average.

**Method:** POST
**URL:** `http://localhost:8000/api/v1/scans/near-ma`

**Curl Command (Default Scan - Watchlist, 20 SMA, 3% tolerance):**
```bash
curl --location --request POST 'http://localhost:8000/api/v1/scans/near-ma' \
--header 'Content-Type: application/json' \
--data-raw '{
    "scan_scope": "watchlist",
    "ma_period": 20,
    "ma_type": "SMA",
    "tolerance_pct": 3.0
}'
```

**Curl Command (All Market Scan - CN, 50 EMA, Below):**
```bash
curl --location --request POST 'http://localhost:8000/api/v1/scans/near-ma' \
--header 'Content-Type: application/json' \
--data-raw '{
    "scan_scope": "all",
    "market": "cn",
    "ma_period": 50,
    "ma_type": "EMA",
    "direction": "below",
    "tolerance_pct": 5.0
}'
```

### 5.2 Scan Stocks for TD9 Signals (TD9信号扫描)
Triggers an asynchronous Celery task to scan for stocks with TD9 buy/sell signals.

**Method:** POST
**URL:** `http://localhost:8000/api/v1/scans/td9`

**Curl Command (Default Scan - Watchlist, Daily/Weekly/Monthly, Buy/Sell):**
```bash
curl --location --request POST 'http://localhost:8000/api/v1/scans/td9' \
--header 'Content-Type: application/json' \
--data-raw '{
    "scan_scope": "watchlist"
}'
```

**Curl Command (Custom Scan - CN Market, Daily only, Buy signals only):**
```bash
curl --location --request POST 'http://localhost:8000/api/v1/scans/td9' \
--header 'Content-Type: application/json' \
--data-raw '{
    "scan_scope": "all",
    "market": "cn",
    "timeframes": ["daily"],
    "signal_types": ["buy"],
    "days_back": 10
}'
```

### 5.3 Get Scan Configuration (获取扫描配置表单)
Retrieves the JSON schema for generating frontend forms for specific scan types.

**Method:** GET
**URL:** `http://localhost:8000/api/v1/scans/config/{scan_type}`

**Curl Command (Near MA Scan Config):**
```bash
curl --location --request GET 'http://localhost:8000/api/v1/scans/config/near_ma'
```

**Curl Command (TD9 Scan Config):**
```bash
curl --location --request GET 'http://localhost:8000/api/v1/scans/config/td9'
```

**Curl Command (Limit Up Scan Config):**
```bash
curl --location --request GET 'http://localhost:8000/api/v1/scans/config/limit_up'
```

### 5.4 Scan Stocks for Limit Up (涨停板扫描)
Triggers an asynchronous Celery task to scan for stocks that are hitting or near limit up.

**Method:** POST  
**URL:** `http://localhost:8000/api/v1/scans/limit-up`

**Curl Command (Default Parameters - All Markets, 9.5%–11% Range):**
```bash
curl --location --request POST 'http://localhost:8000/api/v1/scans/limit-up' \
--header 'Content-Type: application/json' \
--data-raw '{
    "scan_scope": "all",
    "min_gain_pct": 9.5,
    "max_gain_pct": 11.0,
    "min_price": 0.5,
    "max_price": 1000.0,
    "exclude_st": true,
    "target_gain_pct": 10.0
}'
```

**Curl Command (Watchlist Only, CN Market):**
```bash
curl --location --request POST 'http://localhost:8000/api/v1/scans/limit-up' \
--header 'Content-Type: application/json' \
--data-raw '{
    "scan_scope": "watchlist",
    "market": "cn",
    "no_refresh": true
}'
```

### 5.5 List Scan Results (扫描结果列表)
Lists persisted scan task records from the `scan_results` table, with optional filters.

**Method:** GET  
**URL:** `http://localhost:8000/api/v1/scans/results`

**Curl Command (List All):**
```bash
curl --location --request GET 'http://localhost:8000/api/v1/scans/results?page=1&per_page=20'
```

**Curl Command (Filter by Strategy and Status):**
```bash
curl --location --request GET 'http://localhost:8000/api/v1/scans/results?strategy_name=near_ma&status=SUCCESS&page=1&per_page=20'
```

### 5.6 Get Scan Result Detail (扫描结果详情)
Fetches a single scan result record by ID.

**Method:** GET  
**URL:** `http://localhost:8000/api/v1/scans/results/{id}`

**Curl Command:**
```bash
curl --location --request GET 'http://localhost:8000/api/v1/scans/results/1'
```

### 5.7 Delete Scan Result (删除扫描结果记录)
Deletes a single scan result record by ID.

**Method:** DELETE  
**URL:** `http://localhost:8000/api/v1/scans/results/{id}`

**Curl Command:**
```bash
curl --location --request DELETE 'http://localhost:8000/api/v1/scans/results/1'
```

---

## 2. Tags Endpoints (标签管理)

### 2.1 Get All Tags (获取所有标签)
Retrieves a list of all existing tags, optionally filtered by keyword.

**Method:** GET
**URL:** `http://localhost:8000/api/v1/tags`

**Curl Command (Get All):**
```bash
curl --location --request GET 'http://localhost:8000/api/v1/tags'
```

**Curl Command (Search by Keyword):**
```bash
curl --location --request GET 'http://localhost:8000/api/v1/tags?keyword=WhiteLiquor'
```

### 2.2 Create Tag (创建标签)
Create a new tag.

**Method:** POST
**URL:** `http://localhost:8000/api/v1/tags`

**Curl Command:**
```bash
curl --location --request POST 'http://localhost:8000/api/v1/tags' \
--header 'Content-Type: application/json' \
--data-raw '{
    "name": "NewTag",
}'
```

### 2.3 Update Tag (更新标签)
Update an existing tag.

**Method:** PUT
**URL:** `http://localhost:8000/api/v1/tags/{tag_id}`

**Curl Command:**
```bash
curl --location --request PUT 'http://localhost:8000/api/v1/tags/1' \
--header 'Content-Type: application/json' \
--data-raw '{
    "name": "UpdatedTag",
    "color": "#00FF00"
}'
```

### 2.4 Delete Tag (删除标签)
Delete a tag and its associations.

**Method:** DELETE
**URL:** `http://localhost:8000/api/v1/tags/{tag_id}`

**Curl Command:**
```bash
curl --location --request DELETE 'http://localhost:8000/api/v1/tags/1'
```

### 2.5 Get Stocks by Tag (获取指定标签的股票)
Get all stocks associated with a specific tag.

**Method:** GET
**URL:** `http://localhost:8000/api/v1/tags/stocks/{tag_name}`

**Curl Command:**
```bash
curl --location --request GET 'http://localhost:8000/api/v1/tags/stocks/Watchlist'
```

### 2.6 Add Tag to Stock (给股票添加标签 - 快捷方式)
Add a tag to a specific stock.

**Method:** POST
**URL:** `http://localhost:8000/api/v1/tags/stocks`

**Curl Command:**
```bash
curl --location --request POST 'http://localhost:8000/api/v1/tags/stocks' \
--header 'Content-Type: application/json' \
--data-raw '{
    "symbol": "600519",
    "market": "cn",
    "tag": "Watchlist"
}'
```

### 2.7 Remove Tag from Stock (从股票移除标签 - 快捷方式)
Remove a tag from a specific stock.

**Method:** DELETE
**URL:** `http://localhost:8000/api/v1/tags/stocks`

**Curl Command:**
```bash
curl --location --request DELETE 'http://localhost:8000/api/v1/tags/stocks' \
--header 'Content-Type: application/json' \
--data-raw '{
    "symbol": "600519",
    "market": "cn",
    "tag": "Watchlist"
}'
```

---

## 3. Notes Endpoints (笔记管理)

### 3.1 Create Note (创建笔记)
Create a new note for a specific stock.

**Method:** POST
**URL:** `http://localhost:8000/api/v1/notes`

**Curl Command:**
```bash
curl --location --request POST 'http://localhost:8000/api/v1/notes' \
--header 'Content-Type: application/json' \
--data-raw '{
    "symbol": "600519",
    "market": "cn",
    "title": "Q3 Analysis",
    "content": "Strong growth in direct sales channel.",
    "rating": 5
}'
```

### 3.2 Get Notes (获取笔记列表)
Get a list of notes, optionally filtered by stock.

**Method:** GET
**URL:** `http://localhost:8000/api/v1/notes`

**Curl Command (Filter by Stock):**
```bash
curl --location --request GET 'http://localhost:8000/api/v1/notes?symbol=600519&market=cn'
```

### 3.3 Get Stock Notes (获取特定股票的笔记)
Alternative endpoint nested under stock resource.

**Method:** GET
**URL:** `http://localhost:8000/api/v1/stocks/{market}/{code}/notes`

**Curl Command:**
```bash
curl --location --request GET 'http://localhost:8000/api/v1/stocks/notes/cn/600519'
```

### 3.4 Update Note (更新笔记)
Update an existing note.

**Method:** PUT
**URL:** `http://localhost:8000/api/v1/notes/{note_id}`

**Curl Command:**
```bash
curl --location --request PUT 'http://localhost:8000/api/v1/notes/1' \
--header 'Content-Type: application/json' \
--data-raw '{
    "title": "test",
    "content": "Updated analysis: Growth slowed slightly in Q4.",
    "rating": 4
}'
```

### 3.5 Delete Note (删除笔记)
Delete a note by ID.

**Method:** DELETE
**URL:** `http://localhost:8000/api/v1/notes/{note_id}`

**Curl Command:**
```bash
curl --location --request DELETE 'http://localhost:8000/api/v1/notes/1'
```

---

## 4. Tasks Endpoints

### 4.1 Get Task Status (获取任务状态)
Check the status and progress of an asynchronous task.

**Method:** GET
**URL:** `http://localhost:8000/api/v1/tasks/{task_id}`

**Curl Command:**
> Replace `{task_id}` with the actual ID returned from the refresh-batch or scan endpoint.

```bash
curl --location --request GET 'http://localhost:8000/api/v1/tasks/YOUR_TASK_ID_HERE'
```

### 4.2 Persist Task Result (持久化任务结果到数据库)
Persist the finished task result from Redis into the `scan_results` table.

**Method:** POST  
**URL:** `http://localhost:8000/api/v1/tasks/persist/YOUR_TASK_ID_HERE`

```bash
curl --location --request POST 'http://localhost:8000/api/v1/tasks/persist/YOUR_TASK_ID_HERE'
```

### 4.3 Cancel Task (强制停止任务)
Forcefully cancel an asynchronous Celery task.

**Method:** POST  
**URL:** `http://localhost:8000/api/v1/tasks/cancel/{task_id}`

**Curl Command:**
> Replace `{task_id}` with the actual ID returned from a task-creating endpoint.

```bash
curl --location --request POST 'http://localhost:8000/api/v1/tasks/cancel/YOUR_TASK_ID_HERE'
```

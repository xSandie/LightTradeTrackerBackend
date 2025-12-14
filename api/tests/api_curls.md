# API Curl Commands for Manual Testing (Apifox Import)

## 1. Stocks Endpoints

### 1.1 Batch Refresh Stocks (批量刷新股票数据)
Triggers an asynchronous Celery task to refresh stock data for a specific market.

**Curl Command (Full Refresh with Options):**
```bash
curl --location --request POST 'http://localhost:5000/api/v1/stocks/refresh-batch' \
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
curl --location --request POST 'http://localhost:5000/api/v1/stocks/refresh-batch' \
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
**URL:** `http://localhost:5000/api/v1/stocks`

**Curl Command (Default - CN Market, Page 1):**
```bash
curl --location --request GET 'http://localhost:5000/api/v1/stocks?market=cn&page=1&per_page=20'
```

**Curl Command (US Market with Tag Filter):**
```bash
curl --location --request GET 'http://localhost:5000/api/v1/stocks?market=us&page=1&per_page=20&tag=tech'
```

**Curl Command (With Rating Filter):**
```bash
curl --location --request GET 'http://localhost:5000/api/v1/stocks?market=cn&rating_min=3'
```

### 1.3 Get Stock History (获取股票K线历史数据)
Retrieves historical price data for a specific stock.

**Method:** GET
**URL:** `http://localhost:5000/api/v1/stocks/{market}/{code}/history`

**Curl Command (Default - Last 365 Days):**
```bash
curl --location --request GET 'http://localhost:5000/api/v1/stocks/cn/000001.SS/history'
```

**Curl Command (Custom Date Range):**
```bash
curl --location --request GET 'http://localhost:5000/api/v1/stocks/history/us/AAPL?start_date=2023-01-01&end_date=2023-12-31'
```

### 1.4 Scan Stocks Near MA (均线附近股票扫描)
Triggers an asynchronous Celery task to scan for stocks near a Moving Average.

**Method:** POST
**URL:** `http://localhost:5000/api/v1/scans/near-ma`

**Curl Command (Default Scan - Watchlist, 20 SMA, 3% tolerance):**
```bash
curl --location --request POST 'http://localhost:5000/api/v1/scans/near-ma' \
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
curl --location --request POST 'http://localhost:5000/api/v1/scans/near-ma' \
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

### 1.5 Scan Stocks for TD9 Signals (TD9信号扫描)
Triggers an asynchronous Celery task to scan for stocks with TD9 buy/sell signals.

**Method:** POST
**URL:** `http://localhost:5000/api/v1/scans/td9`

**Curl Command (Default Scan - Watchlist, Daily/Weekly/Monthly, Buy/Sell):**
```bash
curl --location --request POST 'http://localhost:5000/api/v1/scans/td9' \
--header 'Content-Type: application/json' \
--data-raw '{
    "scan_scope": "watchlist"
}'
```

**Curl Command (Custom Scan - CN Market, Daily only, Buy signals only):**
```bash
curl --location --request POST 'http://localhost:5000/api/v1/scans/td9' \
--header 'Content-Type: application/json' \
--data-raw '{
    "scan_scope": "all",
    "market": "cn",
    "timeframes": ["daily"],
    "signal_types": ["buy"],
    "days_back": 10
}'
```

### 1.6 Get Scan Configuration (获取扫描配置表单)
Retrieves the JSON schema for generating frontend forms for specific scan types.

**Method:** GET
**URL:** `http://localhost:5000/api/v1/scans/config/{scan_type}`

**Curl Command (Near MA Scan Config):**
```bash
curl --location --request GET 'http://localhost:5000/api/v1/scans/config/near_ma'
```

**Curl Command (TD9 Scan Config):**
```bash
curl --location --request GET 'http://localhost:5000/api/v1/scans/config/td9'
```

---

## 2. Notes Endpoints (笔记管理)

### 2.1 Create Note (创建笔记)
Create a new note for a specific stock.

**Method:** POST
**URL:** `http://localhost:5000/api/v1/notes`

**Curl Command:**
```bash
curl --location --request POST 'http://localhost:5000/api/v1/notes' \
--header 'Content-Type: application/json' \
--data-raw '{
    "symbol": "600519",
    "market": "cn",
    "title": "Q3 Analysis",
    "content": "Strong growth in direct sales channel.",
    "rating": 5
}'
```

### 2.2 Get Notes (获取笔记列表)
Get a list of notes, optionally filtered by stock.

**Method:** GET
**URL:** `http://localhost:5000/api/v1/notes`

**Curl Command (Filter by Stock):**
```bash
curl --location --request GET 'http://localhost:5000/api/v1/notes?symbol=600519&market=cn'
```

### 2.3 Get Stock Notes (获取特定股票的笔记)
Alternative endpoint nested under stock resource.

**Method:** GET
**URL:** `http://localhost:5000/api/v1/stocks/{market}/{code}/notes`

**Curl Command:**
```bash
curl --location --request GET 'http://localhost:5000/api/v1/stocks/cn/600519/notes'
```

### 2.4 Update Note (更新笔记)
Update an existing note.

**Method:** PUT
**URL:** `http://localhost:5000/api/v1/notes/{note_id}`

**Curl Command:**
```bash
curl --location --request PUT 'http://localhost:5000/api/v1/notes/1' \
--header 'Content-Type: application/json' \
--data-raw '{
    "content": "Updated analysis: Growth slowed slightly in Q4.",
    "rating": 4
}'
```

### 2.5 Delete Note (删除笔记)
Delete a note by ID.

**Method:** DELETE
**URL:** `http://localhost:5000/api/v1/notes/{note_id}`

**Curl Command:**
```bash
curl --location --request DELETE 'http://localhost:5000/api/v1/notes/1'
```

---

## 3. Tasks Endpoints

### 3.1 Get Task Status (获取任务状态)
Check the status and progress of an asynchronous task.

**Method:** GET
**URL:** `http://localhost:5000/api/v1/tasks/{task_id}`

**Curl Command:**
> Replace `{task_id}` with the actual ID returned from the refresh-batch or scan endpoint.

```bash
curl --location --request GET 'http://localhost:5000/api/v1/tasks/YOUR_TASK_ID_HERE'
```

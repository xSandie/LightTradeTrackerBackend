# API Curl Commands for Manual Testing (Apifox Import)

## 1. Stocks Endpoints

### 1.1 Batch Refresh Stocks (批量刷新股票数据)
Triggers an asynchronous Celery task to refresh stock data for a specific market.

**Method:** POST
**URL:** `http://localhost:5000/api/v1/stocks/refresh-batch`

**Curl Command (Incremental Refresh - Default):**
```bash
curl --location --request POST 'http://localhost:5000/api/v1/stocks/refresh-batch' \
--header 'Content-Type: application/json' \
--data-raw '{
    "market": "cn"
}'
```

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

---

## 2. Tasks Endpoints

### 2.1 Get Task Status (获取任务状态)
Check the status and progress of an asynchronous task.

**Method:** GET
**URL:** `http://localhost:5000/api/v1/tasks/{task_id}`

**Curl Command:**
> Replace `{task_id}` with the actual ID returned from the refresh-batch endpoint.

```bash
curl --location --request GET 'http://localhost:5000/api/v1/tasks/YOUR_TASK_ID_HERE'
```

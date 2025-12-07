# 投资分析系统后端架构设计方案 (Flask + Celery)

## 1. 项目概述
**目标**：在现有 Python CLI 投资分析工具基础上，增加 Web API 接口层，支持单用户个人投资管理。
**核心能力**：
- **API 服务**：提供标准化的 RESTful API。
- **数据管理**：支持股票标签、笔记、批量刷新等增强功能。
- **异步任务**：使用 Celery 处理耗时的股票扫描、数据刷新任务。

## 2. 系统架构设计

```mermaid
graph TD
    User[用户/前端] --> Web[Flask Web Server]
    CLI[命令行工具] --> Core[核心业务逻辑]
    
    subgraph "Web Layer (api/)"
        Web --> API[API Endpoints]
        API --> Tasks[Task Trigger]
    end
    
    subgraph "Async Layer"
        Tasks --> Broker[Redis Message Broker]
        Broker --> Worker[Celery Worker]
        Worker --> Core
    end
    
    subgraph "Core Layer (现有)"
        Core --> Services[Services]
        Core --> Repos[Repositories]
        Core --> Indicators[Indicators]
    end
    
    subgraph "Data Layer"
        API --> DB
        Services --> DB[(SQLite Database)]
        Repos --> DB
    end
```

## 3. 统一响应格式
所有 API 返回结果遵循以下标准 JSON 结构：

```json
{
  "code": 200,          // 业务状态码：200成功，4xx客户端错误，5xx服务端错误
  "message": "success", // 状态描述或错误信息
  "data": { ... }       // 业务数据，出错时可为 null
}
```

## 4. 数据库模型扩展

### 4.1 新增模型
1.  **Tag (标签表)**
    - `id`: Integer, PK
    - `name`: String, Unique (e.g., "龙头", "持仓", "观察")
    - `color`: String (Hex color code)
    - `created_at`: DateTime

2.  **StockTag (股票-标签关联表)**
    - `stock_symbol`: String, FK
    - `stock_market`: String, FK
    - `tag_id`: Integer, FK
    - *Primary Key*: (stock_symbol, stock_market, tag_id)

3.  **StockNote (股票笔记表)**
    - `id`: Integer, PK
    - `symbol`: String, FK
    - `market`: String, FK
    - `title`: String (笔记标题)
    - `content`: Text (笔记详情，支持 Markdown)
    - `rating`: Integer (1-5 星级，映射到 star)
    - `created_at`: DateTime
    - `updated_at`: DateTime

### 4.2 现有模型调整
- **AStockMarket / USStockMarket**:
  - 增加 `remark`: Text (简短备注，区别于详细笔记)
  - 增加 `tags`: String (可选，逗号分隔的标签名缓存，用于快速列表展示)

## 5. API 接口详细设计

### 5.1 股票管理 (Stock Management)

#### 5.1.1 综合搜索
- **Endpoint**: `GET /api/v1/search`
- **Params**: `q` (查询词), `limit`
- **Logic**: 模糊匹配 `code` (symbol), `name`, `note_title`, `tag_name`。
- **Response**:
  ```json
  {
    "code": 200,
    "data": [
      {
        "id": "1",
        "code": "PDD",
        "name": "Pinduoduo",
        "market": "US",
        "match_type": "name", // name, code, note, tag
        "tags": ["电商", "中概股"]
      }
    ]
  }
  ```

#### 5.1.2 获取股票列表
- **Endpoint**: `GET /api/v1/stocks`
- **Params**: `page`, `per_page`, `tag`,`market`,`watchlist`, `has_note`(bool), `rating_min` (int)
- **Response**:
  ```json
  {
    "code": 200,
    "data": [
       {
         "id": "1",
         "code": "PDD",
         "name": "Pinduoduo",
         "time": "2025-12-10 10:43:47", // 刷新时间
         "price": 117.400,
         "change": -0.620,
         "changePercent": -0.53,
         "market": "US",
         "isFavorite": true,
         "tags": ["电商", "中概股"]
       },
       {
         "id": "7",
         "code": "600519",
         "name": "Kweichow Moutai",
         "time": "2025-12-10 14:30:00", // 刷新时间
         "price": 1680.00,
         "change": -10.00,
         "changePercent": -0.59,
         "market": "CN",
         "isFavorite": false,
         "tags": ["白酒", "消费", "A股核心"]
       }
    ]
  }
  ```

#### 5.1.3 批量刷新数据
- **Endpoint**: `POST /api/v1/stocks/refresh-batch`
- **Body**:
  ```json
  {
    "market": "cn", // required, "cn" or "us"
    "scope": "watchlist", // optional, "all" or "watchlist", default: "watchlist"
    "mode": "incremental", // optional, "incremental", "full", "range", default: "incremental"
    "days_back": 30, // optional, used when mode="incremental" 如果没有历史数据则向前追溯的天数
    "start_date": "2023-01-01", // optional, used when mode="range"
    "end_date": "2023-12-31", // optional, used when mode="range"
    "slow_refresh": false // optional, default: false
  }
  ```
- **Response**:
  ```json
  {
    "code": 200,
    "message": "Refresh task started",
    "data": {
      "task_id": "uuid-...",
      "market": "cn",
      "params": { ... }
    }
  }
  ```


#### 5.1.4 获取K线历史数据
- **Endpoint**: `GET /api/v1/stocks/<market>/<code>/history`
- **Params**: 
  - `start_date` (可选, YYYY-MM-DD, 默认一年前)
  - `end_date` (可选, YYYY-MM-DD, 默认今天)
- **Response**:
  ```json
  {
    "code": 200,
    "data": [
      {
        "date": "2023-11-01",
        "open": 120.0,
        "close": 120.8,
        "high": 121.5,
        "low": 119.2,
        "volume": 8500,
        "ma5": 120.8,
        "ma10": 120.8
      },
      ...
    ]
  }
  ```

#### 5.1.5 均线扫描
- **Endpoint**: `POST /api/v1/stocks/scan/near-ma`
- **Body**:
  ```json
  {
      "scan_scope": "watchlist", // or "all"
      "market": "cn", // optional, required if scan_scope=all
      "ma_period": 20,
      "ma_type": "SMA", // SMA or EMA
      "tolerance_pct": 3.0,
      "direction": "both", // both, above, below
      "no_refresh": false,
      "force_refresh": 0 // 0=full, >0=days
  }
  ```
- **Response**:
  ```json
  {
    "code": 200,
    "message": "Scan task started",
    "data": {
      "task_id": "uuid-...",
      "params": { ... }
    }
  }
  ```

### 5.2 标签管理 (Tags)

- `GET /api/v1/tags`: 获取所有标签。
- `POST /api/v1/tags`: 创建新标签 `{ "name": "..." }`。
- `POST /api/v1/stocks/<market>/<code>/tags`: 给股票打标签 `{ "tag_name": "..." }` (如果标签不存在自动创建)。
- `DELETE /api/v1/stocks/<market>/<code>/tags/<tag_name>`: 移除标签。

### 5.3 笔记管理 (Notes)

- `GET /api/v1/stocks/<market>/<code>/notes`: 获取某股票的所有笔记。
  - **Response**:
    ```json
    {
      "code": 200,
      "data": [
        {
          "id": "1",
          "stockId": "1",  // 对应 Stock 表的 ID
          "title": "Q3 Earnings Analysis",
          "content": "Revenue growth exceeded expectations...",
          "rating": 5,
          "updatedAt": "2023-11-22 10:00",
          "createdAt": "2023-11-20 09:30"
        }
      ]
    }
    ```
- `POST /api/v1/notes`: 创建笔记。
  - Body: `{ "code": "...", "market": "...", "title": "...", "content": "...", "rating": 4 }`
- `PUT /api/v1/notes/<note_id>`: 更新笔记。
- `DELETE /api/v1/notes/<note_id>`: 删除笔记。

### 5.4 任务管理 (Tasks)

- `GET /api/v1/tasks/<task_id>`: 获取任务状态。
  - **Response**:
    ```json
    {
      "code": 200,
      "data": {
        "status": "success", // or STARTED, PENDING, FAILURE
        "message": "Scan completed",
        "data": {
            // Task specific result (e.g. scan results)
        }
      }
    }
    ```

### 5.5 策略与扫描 (Strategies)
  - **Response**:
    ```json
    {
      "code": 200,
      "data": [
        {
          "id": "1",
          "name": "Limit Up Scan",
          "description": "Scan for stocks hitting daily limit up.",
          "status": "COMPLETED", // COMPLETED, RUNNING, IDLE, FAILED
          "lastRunTime": "14:55:00",
          "resultCount": 12
        }
      ]
    }
    ```
- `POST /api/v1/scan`: 触发通用策略扫描 (Legacy/Generic).
  - Body: `{ "strategyId": "1" }`

## 6. 实施规划更新

### Phase 1: 基础架构与数据库
1. 创建 `requirements.txt` (Flask, Celery, Redis, SQLAlchemy)。
2. 搭建 Flask 基础结构 (`api/__init__.py`, `api/config.py`)。
3. **实现数据库迁移**：定义新的 `Tag`, `StockTag`, `StockNote` 模型，并更新数据库。

### Phase 2: 核心 API 开发
4. 实现统一响应封装 (`ApiResponse` class)。
5. 实现 Tags 和 Notes 的 CRUD 接口。
6. 实现增强版 Search 接口。

### Phase 3: 数据业务与异步任务
7. 实现批量刷新 API 与 Celery Task。
8. 集成现有的扫描策略。

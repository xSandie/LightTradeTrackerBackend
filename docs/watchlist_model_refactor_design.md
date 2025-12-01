# Watchlist 模型重构设计方案

## 1. 现状分析

目前系统中存在 `Watchlist` 表，同时近期新增了 `Tag` (标签)、`StockTag` (股票-标签关联) 和 `StockNote` (股票笔记) 表。

### 1.1 现有模型结构
- **Watchlist**: 包含 `symbol`, `name`, `market`, `source`, `category`, `notes`, `is_active`。
- **StockTag**: 关联股票和标签。
- **StockNote**: 关联股票和笔记内容。

### 1.2 存在的问题
1.  **功能重叠**:
    - `Watchlist.category` 与 `Tag` 功能重叠（都是分组/分类）。
    - `Watchlist.notes` 与 `StockNote` 功能重叠（都是备注/笔记）。
    - `Watchlist` 本身其实就是一个名为 "自选" 或 "默认分组" 的标签。
2.  **数据冗余**:
    - `Watchlist` 表存储了 `name` (股票名称)，这与 `AStockMarket`/`USStockMarket` 中的数据冗余。如果股票改名，需要同步更新，否则导致数据不一致。
    - `source` 字段在 `AStockMarket` 体系下显得多余，因为市场已经决定了数据源或交易所。
3.  **逻辑割裂**:
    - 在 `stock_tasks.py` 的刷新逻辑中，`scope='watchlist'` 目前尝试通过 `tags` 字段过滤，而不是查询 `Watchlist` 表，说明代码逻辑与数据模型已经脱节。

## 2. 重构目标

1.  **消除冗余**: 移除 `Watchlist` 表中重复的字段和功能。
2.  **统一概念**: 将 "自选股" 纳入统一的 "标签(Tag)" 体系，或者将其定义为一种特殊的关注列表。
3.  **简化维护**: 股票基础信息只在一个地方维护（Market表）。

## 3. 重构方案

建议采用 **"标签化自选"** 方案，逐步废弃独立的 `Watchlist` 表，或将其极简化。

### 方案 A：完全标签化 (推荐)

将 "自选股" 视为一种特殊的 **系统标签 (System Tag)**。

1.  **模型调整**:
    - **废弃/删除** `Watchlist` 表。
    - 确保 `Tag` 表中有预置标签：`自选` (Watchlist) 。
    - 原 `Watchlist.notes` 迁移至 `StockNote`。
    - 原 `Watchlist.category` 迁移为对应的 `Tag`。

2.  **业务逻辑调整**:
    - **添加自选**: 实际上是给股票打上 `自选` 标签。
    - **查询自选**: 查询所有打上 `自选` 标签的股票。
    - **刷新范围**: `scope='watchlist'` 逻辑修改为查询 `stock_tags` 表中 `tag_id` 对应 "自选" 的股票。

3.  **优点**:
    - 架构极其简洁，只有一套分类系统。
    - 扩展性强（用户可以创建多个自选列表，如 "科技自选", "消费自选"，本质都是标签）。

## 4. 实施步骤 (基于方案 A)

### 4.1 数据库迁移
1.  **数据迁移**:
    - 遍历现有的 `Watchlist` 记录。
    - 为对应股票创建 `StockTag` (关联 "自选" 标签)。
    - 如果 `Watchlist` 有 `notes`，创建 `StockNote`。
    - 如果 `Watchlist` 有 `category` 且不是 default，创建对应新 `Tag` 并关联。
2.  **删除表**: 备份后删除 `Watchlist` 表。

### 4.2 代码修改
1.  **API (`api/endpoints/stocks.py`)**:
    - 修改 "添加到自选" 接口 -> 调用 `add_tag(symbol, 'Watchlist')`。
    - 修改 "获取自选列表" 接口 -> 调用 `get_stocks_by_tag('Watchlist')`。
2.  **Task (`api/tasks/stock_tasks.py`)**:
    - 修改 `refresh_market_data_task`:
        - 当 `scope='watchlist'` 时，查询 `StockTag` 表找到所有关联 "Watchlist" (或所有用户定义的关注标签) 的股票列表。

## 5. 刷新逻辑修正 (针对当前 Task)

无论采用哪种方案，`stock_tasks.py` 中的逻辑都需要修正。

**修正后逻辑 (基于方案 A)**:
```python
# 伪代码
subquery = session.query(StockTag.stock_symbol).join(Tag).filter(Tag.name == 'Watchlist').subquery()
query = session.query(AStockMarket).filter(AStockMarket.symbol.in_(subquery))
```

## 6. 关联模块重构分析

除了 API 和 Task，以下模块也依赖 `Watchlist` 模型，需要进行相应的重构。

### 6.1 Services 模块 (`services/`)

- **`services/init/init_watchlist_data.py`**:
  - **现状**: 该脚本使用 `WatchlistRepository` 获取自选股列表，并初始化历史数据。
  - **重构**:
    - 移除 `WatchlistRepository` 依赖。
    - 改为使用 `StockTagRepository` (需创建) 或直接查询 `StockTag`。
    - 逻辑修改为：获取所有带有 "自选" 标签（或指定标签）的股票进行初始化。
    - `show_watchlist_info` 函数需改为统计各标签下的股票数量。

- **`services/strategies/`**:
  - 检查策略回测服务是否依赖 `Watchlist`。目前看来主要依赖 `symbol` 列表，但如果未来支持 "回测自选股"，则需要适配标签系统。

### 6.2 Repositories 模块 (`repositories/`)

- **`repositories/watchlist_repository.py`**:
  - **现状**: 封装了对 `Watchlist` 表的所有 CRUD 操作。
  - **重构**:
    - **废弃/删除** 该文件。
    - 创建 **`repositories/tag_repository.py`** (如果尚未存在)，负责 `Tag` 和 `StockTag` 的管理。
    - 实现 `add_tag_to_stock`, `remove_tag_from_stock`, `get_stocks_by_tag` 等方法替代原有的 `add_to_watchlist` 等。

### 6.3 CLI 模块 (`cli/`)

- **`cli/commands/strategy/run_strategy.py`**:
  - **现状**: 支持单股、多股、文件批量回测。
  - **重构**: 建议增加 `--tag` 参数，支持 "回测指定标签下的所有股票"（例如：`--tag 自选`）。这比维护一个静态的文件列表更灵活。

- **`cli/a_stock_cli.py`**:
  - 目前主要关注全市场初始化，影响较小。但如果未来增加 "管理自选" 的 CLI 命令，应基于标签系统实现。

### 6.4 总结与执行计划

1.  **第一阶段：基础设施建设**
    - 创建 `TagRepository`。
    - 确保 `Tag` 表中有默认的 "自选" 标签。

2.  **第二阶段：数据迁移**
    - 编写迁移脚本，将 `Watchlist` 表数据迁移至 `StockTag` 和 `StockNote`。
    - 验证迁移数据的完整性。

3.  **第三阶段：代码替换**
    - 修改 `api/tasks/stock_tasks.py` 使用标签查询。
    - 修改 `services/init/init_watchlist_data.py` 使用标签查询。
    - 删除 `repositories/watchlist_repository.py`。
    - 删除 `core/models.py` 中的 `Watchlist` 类。

4.  **第四阶段：功能增强**
    - 更新 CLI 工具支持按标签操作。

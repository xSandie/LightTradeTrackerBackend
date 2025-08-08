# A股市场初始化使用指南

本文档介绍如何使用A股市场初始化功能，包括创建A股市场表、初始化股票数据和下载历史数据。

## 功能概述

### 1. 新增的数据库表

#### AStockMarket 表
存储A股市场所有股票的基本信息：

- `symbol`: 股票代码
- `name`: 股票名称
- `industry`: 所属行业
- `listing_date`: 上市日期
- `total_share`: 总股本
- `market_cap`: 市值
- `exchange`: 交易所（上交所/深交所）
- `is_active`: 是否活跃
- `created_at`: 创建时间
- `updated_at`: 更新时间

### 2. 核心功能

- **股票列表获取**: 使用 `akshare.stock_zh_a_spot_em()` 获取所有A股股票列表
- **详细信息获取**: 使用 `akshare.stock_individual_info_em()` 获取股票详细信息
- **历史数据下载**: 批量下载指定年数的日线历史数据
- **数据管理**: 提供完整的CRUD操作和查询功能

## 使用方法

### 1. 命令行工具 (推荐)

#### 初始化A股市场数据
```bash
# 初始化A股数据，下载10年历史数据
python cli/a_stock_cli.py init --years 10

# 初始化A股数据，下载5年历史数据
python cli/a_stock_cli.py init --years 5
```

#### 更新A股市场数据
```bash
# 更新股票列表（如果最近一周内已刷新过则跳过）
python cli/a_stock_cli.py update

# 强制刷新股票列表，忽略时间检查
python cli/a_stock_cli.py update --force

# 更新股票列表和历史数据
python cli/a_stock_cli.py update --update-history --years 1
```

#### 查看统计信息
```bash
# 显示A股市场统计信息
python cli/a_stock_cli.py stats
```

#### 搜索股票
```bash
# 搜索包含"平安"的股票
python cli/a_stock_cli.py search 平安

# 搜索股票代码包含"000"的股票，显示前10个
python cli/a_stock_cli.py search 000 --limit 10

# 搜索时包含停牌股票
python cli/a_stock_cli.py search 科技 --include-inactive
```

#### 下载历史数据
```bash
# 下载最近1年的历史数据
python cli/a_stock_cli.py download --years 1

# 下载最近5年的历史数据，批处理大小为30
python cli/a_stock_cli.py download --years 5 --batch-size 30
```

### 2. 编程接口

#### 使用初始化器
```python
from services.init.init_a_stock_market import AStockMarketInitializer
from config.database import db_manager

# 创建初始化器
initializer = AStockMarketInitializer()

# 完整初始化（创建表 + 初始化股票 + 下载历史数据）
success = initializer.run_full_initialization(years=10)

# 只初始化股票列表
success = initializer.init_a_stock_market_table(batch_size=100)

# 只下载历史数据
success = initializer.download_historical_data(years=5, batch_size=20)
```

#### 使用仓储类
```python
from repositories.a_stock_market_repository import AStockMarketRepository
from config.database import db_manager

# 创建仓储实例
repo = AStockMarketRepository(db_manager)

# 获取所有活跃股票
stocks = repo.get_all_stocks(is_active=True)

# 根据股票代码查询
stock = repo.get_stock_by_symbol('000001')

# 根据行业查询
industry_stocks = repo.get_stocks_by_industry('银行')

# 搜索股票
search_results = repo.search_stocks('平安')

# 获取统计信息
count = repo.get_stock_count()
industries = repo.get_industries()
exchanges = repo.get_exchanges()
industry_stats = repo.get_industry_stats()
```

### 3. 测试功能

运行测试脚本验证功能：
```bash
python test_a_stock_init.py
```

测试内容包括：
- 获取A股股票列表
- 创建数据库表
- 初始化少量股票数据
- 仓储操作测试
- 下载历史数据测试

## 注意事项

### 1. 智能刷新机制
- 股票列表刷新具有时间检查功能，如果最近一周内已刷新过则自动跳过
- 使用 `--force` 参数可以强制刷新，忽略时间检查
- 这样可以避免频繁的不必要刷新，提高效率

### 2. 网络和API限制
- 使用 `akshare` 库获取数据，需要稳定的网络连接
- API有访问频率限制，代码中已加入适当的延时
- 建议在网络状况良好时进行初始化

### 3. 数据量和时间
- A股市场约有5000+只股票
- 完整初始化（包含10年历史数据）可能需要数小时
- 建议分批进行，先初始化股票列表，再分批下载历史数据

### 4. 存储空间
- 10年历史数据约需要数百MB存储空间
- 建议确保有足够的磁盘空间

### 5. 错误处理
- 代码包含完善的错误处理和重试机制
- 如果某只股票数据获取失败，会跳过并继续处理其他股票
- 可以多次运行初始化，已存在的数据不会重复添加

## 数据库结构

### 表关系
```
AStockMarket (A股市场表)
├── symbol (主键)
├── name
├── industry
├── listing_date
├── total_share
├── market_cap
├── exchange
├── is_active
├── created_at
└── updated_at

DailyStockData (日线数据表)
├── symbol (外键关联)
├── date
├── open
├── high
├── low
├── close
├── volume
├── market
└── ...
```

### 索引优化
- `symbol` 字段建立唯一索引
- `exchange` 字段建立普通索引
- `is_active` 字段建立普通索引
- `created_at` 字段建立普通索引

## 常见问题

### Q: 初始化过程中断了怎么办？
A: 可以重新运行初始化命令，程序会自动跳过已存在的数据，继续处理未完成的部分。

### Q: 如何更新股票信息？
A: 使用 `python cli/a_stock_cli.py update` 命令更新股票列表和基本信息。

### Q: 如何只下载特定股票的历史数据？
A: 可以使用编程接口，调用 `fetch_stock_data_with_date_range` 函数下载特定股票的数据。

### Q: 数据库文件在哪里？
A: 数据库文件位于 `/Users/xiangshuhan/Documents/code/python/projects/investing/data/databases/stock_data.db`

### Q: 如何备份数据？
A: 可以直接复制数据库文件，或使用 `db_manager.backup_database()` 方法。

## 性能优化建议

1. **批处理**: 使用适当的批处理大小（建议20-50）
2. **并发控制**: 避免同时运行多个初始化进程
3. **网络优化**: 在网络状况良好时进行数据下载
4. **存储优化**: 定期清理不需要的历史数据
5. **索引维护**: 定期运行 `ANALYZE` 命令优化查询性能

## 扩展功能

可以基于现有框架扩展以下功能：
- 港股市场数据初始化
- 美股市场数据初始化
- 实时数据更新
- 数据质量检查
- 自动化定时更新

---

如有问题或建议，请查看代码注释或联系开发团队。
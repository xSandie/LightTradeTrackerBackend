# 投资分析系统

一个基于Python的股票投资分析系统，提供技术分析、数据管理和可视化功能。

## 项目特性

- **模块化架构**: 采用分层架构设计，易于维护和扩展
- **多市场支持**: 支持中国A股、美股、港股等多个市场
- **技术分析**: 提供底部抬升区域、乖离率、TD9等多种技术指标
- **数据管理**: 完整的数据存储、备份和清理功能
- **CLI工具**: 强大的命令行界面，支持批量操作
- **高性能**: 基于SQLite优化，支持大量数据处理

## 项目结构

```
investing/
├── config/                 # 配置管理
│   ├── settings.py         # 统一配置
│   ├── database.py         # 数据库配置
│   └── logging.py          # 日志配置
├── core/                   # 核心模块
│   ├── models.py           # 数据模型
│   └── exceptions.py       # 异常定义
├── repositories/           # 数据访问层
│   ├── base_repository.py  # 基础仓储
│   ├── stock_repository.py # 股票数据仓储
│   └──watchlist_repository.py # 自选股仓储
├── services/               # 业务逻辑层
├── utils/                  # 工具类
│   └── data_manager.py     # 数据管理工具
├── indicators/             # 技术指标
├── cli/                    # 命令行工具
├── api/                    # API接口
├── tests/                  # 测试代码
├── data/                   # 数据目录
│   ├── databases/          # 数据库文件
│   ├── exports/            # 导出文件
│   └── imports/            # 导入文件
└── docs/                   # 文档
```

## 安装和配置

### 环境要求

- Python 3.8+
- SQLite 3.35+

### 安装依赖

```bash
# 克隆项目
git clone <repository-url>
cd investing

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate     # Windows

# 安装依赖
pip install -r requirements.txt
```

### 初始化项目

```bash
# 初始化数据目录
python -c "from utils.data_manager import DataManager; DataManager().initialize_directories()"

# 初始化数据库
python -c "from config.database import DatabaseManager; DatabaseManager().create_tables()"
```

## 使用指南

### 配置环境变量

创建 `.env` 文件：

```env
# 环境设置
ENVIRONMENT=development

# 数据库配置
DATABASE_URL=sqlite:///data/databases/investing.db
DATABASE_POOL_SIZE=10
DATABASE_ECHO=false

# 日志配置
LOG_LEVEL=INFO
LOG_FILE=data/logs/app.log

# API配置
API_TIMEOUT=30
API_RETRY_COUNT=3
```

### 基本使用

```python
from config.settings import settings
from config.database import DatabaseManager
from repositories.stock_repository import StockRepository
from core.models import StockDataDTO

# 初始化
db_manager = DatabaseManager()
stock_repo = StockRepository(db_manager)

# 保存股票数据
stock_data = StockDataDTO(
    symbol="000001",
    market="cn",
    date="2024-01-01",
    open=10.0,
    high=10.5,
    low=9.8,
    close=10.2,
    volume=1000000
)

stock_repo.save_stock_data([stock_data])

# 查询股票数据
data = stock_repo.get_stock_data("000001", "cn", limit=100)
print(f"获取到 {len(data)} 条数据")
```

## 开发指南

### 代码规范

- 使用 Black 进行代码格式化
- 使用 isort 进行导入排序
- 使用 flake8 进行代码检查
- 使用 mypy 进行类型检查

```bash
# 代码格式化
black .
isort .

# 代码检查
flake8 .
mypy .
```

### 运行测试

```bash
# 运行所有测试
pytest

# 运行测试并生成覆盖率报告
pytest --cov=. --cov-report=html
```

### 添加新功能

1. **添加新的数据模型**: 在 `core/models.py` 中定义
2. **添加新的仓储**: 继承 `BaseRepository` 并实现具体逻辑
3. **添加新的服务**: 在 `services/` 目录下创建业务逻辑
4. **添加新的CLI命令**: 在 `cli/commands/` 目录下添加
5. **添加测试**: 在 `tests/` 目录下添加对应测试

## 性能优化

### 数据库优化

- 使用复合索引优化查询性能
- 启用 WAL 模式提高并发性能
- 合理设置缓存大小和页面大小
- 定期执行 VACUUM 和 ANALYZE

### 内存优化

- 使用生成器处理大量数据
- 及时释放不需要的对象
- 合理使用缓存机制

### 查询优化

- 使用分页查询避免一次性加载大量数据
- 使用批量操作提高插入和更新性能
- 合理使用事务减少数据库锁定时间

## 故障排除

### 常见问题

1. **数据库锁定**: 确保正确关闭数据库连接
2. **内存不足**: 使用分页查询和生成器
3. **性能问题**: 检查索引使用情况和查询计划
4. **数据不一致**: 使用事务确保数据完整性

### 日志分析

```bash
# 查看应用日志
tail -f data/logs/app.log

# 查看错误日志
tail -f data/logs/error.log

# 查看性能日志
tail -f data/logs/performance.log
```

## 贡献指南

1. Fork 项目
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开 Pull Request

## 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 联系方式

- 项目维护者: 
- 邮箱: 
- 项目链接: 

## 更新日志

### v1.0.0 (2024-01-01)

- 初始版本发布
- 基础架构搭建完成
- 核心功能实现
- 数据管理工具完成
- CLI工具基础功能

## 致谢

感谢所有为这个项目做出贡献的开发者和用户。
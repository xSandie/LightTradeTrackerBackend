# 策略回测服务

这个模块提供了基于底部抬升策略的股票回测功能，可以对单只或多只股票进行历史数据回测分析。

## 文件结构

```
strategies/
├── __init__.py              # 模块初始化
├── backtest_service.py      # 核心回测服务类
├── example_backtest.py      # 使用示例脚本
├── run_backtest.py          # 命令行回测工具
└── README.md               # 说明文档
```

## 核心功能

### BacktestService 类

主要功能包括：
- 加载指定股票的日线数据
- 运行底部抬升策略回测
- 支持单只股票和多只股票回测
- 计算详细的回测统计指标
- 提供结果打印和可视化

### 回测策略逻辑

1. **信号识别**: 使用底部抬升算法识别买入信号
2. **买入时机**: 在抬升区域结束时买入
3. **持有期**: 默认持有10个交易日
4. **仓位管理**: 可配置仓位大小（0-1）
5. **风险控制**: 基于固定持有期的简单策略

## 使用方法

### 1. 编程方式使用

```python
from services.strategies.backtest_service import BacktestService

# 创建回测服务
backtest_service = BacktestService()

# 单只股票回测
result = backtest_service.run_lifting_strategy_backtest(
    symbol="000001",
    market="cn",
    start_date="2024-01-01",
    end_date="2024-12-31",
    initial_capital=100000.0,
    position_size=0.2
)

# 打印结果
backtest_service.print_backtest_result(result)
```

### 2. 命令行工具使用

```bash
# 单只股票回测
python run_backtest.py --symbol 000001 --market cn --start 2024-01-01 --end 2024-12-31

# 多只股票回测
python run_backtest.py --symbols 000001,000002,000858 --market cn --capital 200000

# 保存结果到文件
python run_backtest.py --symbol 000858 --market cn --output result.json

# 静默模式
python run_backtest.py --symbol 000001 --market cn --quiet
```

### 3. 交互式示例

```bash
# 运行示例脚本
python example_backtest.py
```

## 参数说明

### 回测参数

- `symbol`: 股票代码
- `market`: 市场代码（cn=中国，us=美国等）
- `start_date`: 回测开始日期（YYYY-MM-DD）
- `end_date`: 回测结束日期（YYYY-MM-DD）
- `initial_capital`: 初始资金（默认100000）
- `position_size`: 仓位大小，0-1之间（默认0.1）

### 命令行参数

- `--symbol`: 单只股票代码
- `--symbols`: 多只股票代码，逗号分隔
- `--market`: 市场代码
- `--start`: 开始日期
- `--end`: 结束日期
- `--capital`: 初始资金
- `--position`: 仓位大小
- `--output`: 输出文件路径
- `--quiet`: 静默模式

## 输出结果

### 回测统计指标

- **总交易次数**: 策略触发的交易总数
- **盈利交易**: 盈利的交易次数
- **亏损交易**: 亏损的交易次数
- **胜率**: 盈利交易占比
- **平均收益**: 每笔交易的平均收益金额
- **平均收益率**: 每笔交易的平均收益率
- **最大盈利**: 单笔最大盈利
- **最大亏损**: 单笔最大亏损
- **总收益率**: 整个回测期间的总收益率
- **最终资金**: 回测结束时的资金总额

### 交易明细

每笔交易包含：
- 买入日期和价格
- 卖出日期和价格
- 持有天数
- 收益金额和收益率

### JSON输出格式

```json
{
  "symbol": "000001",
  "market": "cn",
  "period": {
    "start_date": "2024-01-01",
    "end_date": "2024-12-31",
    "total_days": 244
  },
  "lifting_analysis": {
    "regions": [...],
    "statistics": {...}
  },
  "backtest_result": {
    "trades": [...],
    "statistics": {...},
    "final_capital": 105000.0,
    "total_return": 5.0
  }
}
```

## 使用示例

### 示例1: 单只股票回测

```bash
python run_backtest.py --symbol 000858 --market cn --start 2024-01-01 --end 2024-12-31 --capital 100000 --position 0.2
```

### 示例2: 多只股票批量回测

```bash
python run_backtest.py --symbols 000001,000002,000858,002230,300033 --market cn --capital 200000 --position 0.1 --output batch_result.json
```

### 示例3: 编程方式使用

```python
# 多只股票回测
stocks = [
    ("000001", "cn"),  # 平安银行
    ("000858", "cn"),  # 五粮液
    ("002230", "cn"),  # 科大讯飞
]

result = backtest_service.run_multiple_stocks_backtest(
    stocks=stocks,
    start_date="2024-01-01",
    end_date="2024-12-31",
    initial_capital=100000.0,
    position_size=0.15
)

print(f"总收益: {result['summary_statistics']['total_profit']:.2f} 元")
```

## 注意事项

1. **数据依赖**: 需要确保股票数据已经存在于数据库中
2. **策略限制**: 当前只实现了底部抬升策略，未来可扩展其他策略
3. **交易成本**: 当前未考虑手续费和滑点成本
4. **风险提示**: 回测结果仅供参考，不构成投资建议
5. **性能考虑**: 大量股票回测可能需要较长时间

## 扩展功能

未来可以考虑添加：
- 更多技术指标策略
- 动态止损止盈
- 交易成本计算
- 更详细的风险指标
- 策略组合回测
- 可视化图表输出
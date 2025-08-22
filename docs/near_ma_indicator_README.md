# 价格接近均线指标 (NearMAIndicator)

## 概述

`NearMAIndicator` 是一个用于筛选价格在指定均线附近的股票的技术指标。该指标支持 SMA（简单移动平均）和 EMA（指数移动平均）两种均线类型，可以检测股票价格是否在均线上下指定范围内。

## 主要功能

### 1. 均线类型支持
- **SMA (Simple Moving Average)**: 简单移动平均线
- **EMA (Exponential Moving Average)**: 指数移动平均线

### 2. 时间框架支持
- **日线 (D)**: 基于日线数据计算
- **周线 (W)**: 基于周线数据计算
- **月线 (M)**: 基于月线数据计算

### 3. 方向性筛选
- **both**: 均线上下都可以（默认）
- **above**: 仅均线上方
- **below**: 仅均线下方

### 4. 灵活的参数配置
- 可自定义均线周期
- 可设置容忍范围百分比
- 支持指定目标日期分析
- 支持多周期批量分析

## 使用方法

### 基本使用

```python
from indicators.ma.near_ma import NearMAIndicator

# 创建指标实例
indicator = NearMAIndicator()

# 分析单只股票
result = indicator.analyze_stock(
    symbol='000001',
    market='cn',
    ma_period=20,           # 20日均线
    ma_type='SMA',          # 简单移动平均
    tolerance_pct=3.0,      # 3%容忍范围
    direction='both'        # 上下都可以
)

print(f"信号: {result['signal']}")
print(f"现价: {result['current_price']}")
print(f"均线值: {result['ma_value']}")
print(f"偏离程度: {result['deviation_pct']}%")
print(f"结果: {result['reason']}")
```

### EMA 分析

```python
# 使用 EMA 进行分析
result = indicator.analyze_stock(
    symbol='600036',
    market='cn',
    ma_period=10,
    ma_type='EMA',          # 指数移动平均
    tolerance_pct=2.5,
    direction='both'
)
```

### 方向性分析

```python
# 仅检测价格在均线上方的情况
result = indicator.analyze_stock(
    symbol='600519',
    market='cn',
    ma_period=50,
    ma_type='SMA',
    tolerance_pct=4.0,
    direction='above'       # 仅上方
)

# 仅检测价格在均线下方的情况
result = indicator.analyze_stock(
    symbol='000002',
    market='cn',
    ma_period=20,
    ma_type='SMA',
    tolerance_pct=3.0,
    direction='below'       # 仅下方
)
```

### 周线和月线分析

```python
# 周线分析
result = indicator.analyze_stock(
    symbol='000001',
    market='cn',
    ma_period=4,            # 4周均线
    ma_type='SMA',
    timeframe='W',          # 周线
    tolerance_pct=5.0
)

# 月线分析
result = indicator.analyze_stock(
    symbol='600036',
    market='cn',
    ma_period=6,            # 6月均线
    ma_type='SMA',
    timeframe='M',          # 月线
    tolerance_pct=4.0
)
```

### 指定日期分析

```python
# 分析指定日期的情况
result = indicator.analyze_stock(
    symbol='000001',
    market='cn',
    ma_period=20,
    ma_type='SMA',
    tolerance_pct=3.0,
    target_date='2024-06-15'  # 指定目标日期
)
```

### 多周期分析

```python
# 分析多个均线周期
result = indicator.analyze_multiple_periods(
    symbol='600519',
    market='cn',
    periods=[5, 10, 20, 50, 150],  # 多个周期
    ma_type='SMA',
    tolerance_pct=3.0,
    direction='both'
)

print(f"满足条件的周期: {result['summary']['signal_periods']}/{result['summary']['total_periods']}")
print(f"满足比例: {result['summary']['signal_ratio_pct']}%")

# 查看各周期结果
for period_name, period_result in result['periods'].items():
    if period_result['signal']:
        print(f"✓ {period_name}: 偏离 {period_result['deviation_pct']:.2f}%")
```

## 参数说明

### analyze_stock() 方法参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| symbol | str | - | 股票代码 |
| market | str | 'cn' | 市场类型 |
| ma_period | int | 20 | 均线周期 |
| ma_type | str | 'SMA' | 均线类型 ('SMA' 或 'EMA') |
| timeframe | str | 'D' | 时间框架 ('D'/'W'/'M') |
| price_type | str | 'close' | 价格类型 |
| tolerance_pct | float | 3.0 | 容忍范围百分比 |
| target_date | str | None | 目标日期 (YYYY-MM-DD) |
| direction | str | 'both' | 方向 ('both'/'above'/'below') |

### 返回结果说明

```python
{
    'signal': bool,                    # 是否满足条件
    'reason': str,                     # 结果描述
    'current_price': float,            # 当前价格
    'ma_value': float,                 # 均线值
    'deviation_pct': float,            # 偏离百分比
    'abs_deviation_pct': float,        # 绝对偏离百分比
    'ma_period': int,                  # 均线周期
    'ma_type': str,                    # 均线类型
    'timeframe': str,                  # 时间框架
    'timeframe_name': str,             # 时间框架中文名
    'price_type': str,                 # 价格类型
    'tolerance_pct': float,            # 容忍范围
    'direction': str,                  # 方向
    'data_sufficient': bool,           # 数据是否充足
    'target_date': str,                # 目标日期
    'statistics': {                    # 历史统计信息
        'in_range_count': int,         # 历史在范围内次数
        'total_valid_count': int,      # 总有效数据点
        'in_range_ratio_pct': float    # 在范围内比例
    }
}
```

## 投资建议

指标提供 `get_recommendation()` 方法来根据分析结果给出投资建议：

```python
result = indicator.analyze_stock('000001', 'cn', ma_period=20, tolerance_pct=3.0)
recommendation = indicator.get_recommendation(result)
print(f"投资建议: {recommendation}")
```

建议类型：
- **非常接近**: 偏离 ≤ 容忍范围的30%
- **接近**: 偏离 ≤ 容忍范围的60%
- **在范围内**: 偏离在容忍范围内但较大
- **接近阻力位**: 价格在均线上方接近容忍范围上限
- **接近支撑位**: 价格在均线下方接近容忍范围下限

## 应用场景

### 1. 支撑阻力位识别
```python
# 寻找接近20日均线支撑的股票
result = indicator.analyze_stock(
    symbol='000001',
    market='cn',
    ma_period=20,
    tolerance_pct=2.0,
    direction='below'  # 仅下方
)
```

### 2. 突破前的蓄势
```python
# 寻找在均线附近蓄势的股票
result = indicator.analyze_stock(
    symbol='600036',
    market='cn',
    ma_period=50,
    tolerance_pct=1.5,
    direction='both'   # 上下都可以
)
```

### 3. 多时间框架确认
```python
# 日线、周线、月线多重确认
timeframes = [('D', 20), ('W', 4), ('M', 3)]
for tf, period in timeframes:
    result = indicator.analyze_stock(
        symbol='600519',
        market='cn',
        ma_period=period,
        timeframe=tf,
        tolerance_pct=3.0
    )
    print(f"{tf}线结果: {result['signal']}")
```

### 4. 批量股票筛选
```python
# 批量筛选满足条件的股票
stocks = [('000001', 'cn'), ('000002', 'cn'), ('600036', 'cn'), ('600519', 'cn')]
matched_stocks = []

for symbol, market in stocks:
    try:
        result = indicator.analyze_stock(
            symbol=symbol,
            market=market,
            ma_period=20,
            tolerance_pct=3.0
        )
        if result['signal']:
            matched_stocks.append((symbol, market, result))
    except Exception as e:
        print(f"分析 {symbol} 失败: {e}")

print(f"找到 {len(matched_stocks)} 只满足条件的股票")
```

## 注意事项

1. **数据充足性**: 确保有足够的历史数据来计算指定周期的均线
2. **参数合理性**: 容忍范围不宜过大或过小，建议在1%-5%之间
3. **多重确认**: 建议结合多个时间框架和周期进行确认
4. **市场环境**: 在不同市场环境下，均线的有效性可能不同
5. **风险控制**: 该指标仅作为筛选工具，投资决策需结合其他分析方法

## 示例文件

- `examples/near_ma_example.py`: 完整的使用示例
- `test_near_ma.py`: 功能测试脚本

运行示例：
```bash
python examples/near_ma_example.py
python test_near_ma.py
```
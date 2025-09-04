# 两日涨幅检测指标 (TwoDayGainIndicator)

## 概述

两日涨幅检测指标用于检测传入的2日价格数据中，后一日的收盘价是否达到前一日的指定涨幅百分比。该指标可以帮助识别短期内有显著涨幅的股票。

## 功能特性

- **精确计算**: 准确计算两日价格的变化幅度
- **灵活配置**: 支持自定义目标涨幅百分比（默认9.5%）
- **信号强度**: 提供0.0-1.0的信号强度评估
- **投资建议**: 根据涨幅情况给出投资建议
- **多种使用方式**: 支持DataFrame数据和直接价格分析

## 使用方法

### 1. 基本使用

```python
from indicators.two_day_gain import TwoDayGainIndicator

# 创建指标实例
indicator = TwoDayGainIndicator()

# 分析股票（使用默认9.5%涨幅）
result = indicator.analyze_stock(
    symbol='000001',
    market='cn',
    target_gain_pct=9.5
)

print(f"是否达到目标涨幅: {result['meets_target_gain']}")
print(f"实际涨幅: {result['actual_gain_pct']:.2f}%")
print(f"信号强度: {result['signal_strength']:.2f}")
print(f"投资建议: {result['recommendation']}")
```

### 2. 使用DataFrame数据

```python
import pandas as pd
from datetime import datetime

# 创建测试数据
dates = pd.date_range(start='2025-01-20', periods=2, freq='D')
data = pd.DataFrame({
    'close': [10.00, 11.00],  # 涨幅10%
    'open': [9.95, 10.95],
    'high': [10.20, 11.20],
    'low': [9.90, 10.90],
    'volume': [1000000, 1200000]
}, index=dates)

# 计算指标
result = indicator.calculate(data, target_gain_pct=9.5)
```

### 3. 直接分析两个价格

```python
# 直接分析两个收盘价
result = indicator.analyze_two_days(
    prev_close=10.00,
    curr_close=11.00,
    target_gain_pct=9.5
)

print(f"涨幅: {result['actual_gain_pct']:.2f}%")
print(f"是否达标: {result['meets_target_gain']}")
```

## 参数说明

### calculate() 方法参数

- `data`: pandas DataFrame，必须包含'close'列
- `target_gain_pct`: 目标涨幅百分比，默认9.5%

### analyze_stock() 方法参数

- `symbol`: 股票代码
- `market`: 市场类型，默认'cn'
- `target_gain_pct`: 目标涨幅百分比，默认9.5%
- `start_date`: 开始日期（可选）
- `end_date`: 结束日期（可选）

### analyze_two_days() 方法参数

- `prev_close`: 前一日收盘价
- `curr_close`: 当前日收盘价
- `target_gain_pct`: 目标涨幅百分比，默认9.5%

## 返回结果说明

```python
{
    'signal': bool,                    # 是否产生信号（达到目标涨幅）
    'meets_target_gain': bool,         # 是否达到目标涨幅
    'target_gain_pct': float,          # 目标涨幅百分比
    'actual_gain_pct': float,          # 实际涨幅百分比
    'gain_amount': float,              # 涨幅金额
    'prev_date': str,                  # 前一日日期
    'curr_date': str,                  # 当前日日期
    'prev_close': float,               # 前一日收盘价
    'curr_close': float,               # 当前日收盘价
    'signal_strength': float,          # 信号强度 (0.0-1.0)
    'recommendation': str,             # 投资建议
    'data_sufficient': bool,           # 数据是否充足
    'calculation_time': str            # 计算时间
}
```

## 信号强度计算规则

- **下跌**: 信号强度为0.0
- **未达到目标涨幅**: 根据接近程度计算，范围0.0-0.6
- **达到目标涨幅**: 根据超出程度计算，范围0.7-1.0
- **涨幅超过目标2倍**: 信号强度为1.0

## 投资建议规则

- **观望**: 未达到目标涨幅或下跌
- **关注**: 达到目标涨幅
- **重点关注**: 涨幅超过目标1.5倍
- **强烈关注**: 涨幅超过目标2倍

## 示例场景

### 场景1: 检测涨停板前兆

```python
# 检测是否接近涨停（10%）
result = indicator.analyze_two_days(10.00, 10.95, target_gain_pct=9.5)
if result['meets_target_gain']:
    print("可能接近涨停，需要关注")
```

### 场景2: 批量筛选强势股

```python
stocks = ['000001', '000002', '000858']
strong_stocks = []

for stock in stocks:
    result = indicator.analyze_stock(stock, target_gain_pct=8.0)
    if result['meets_target_gain'] and result['signal_strength'] > 0.8:
        strong_stocks.append(stock)

print(f"强势股票: {strong_stocks}")
```

## 注意事项

1. **数据要求**: 至少需要2天的价格数据
2. **价格有效性**: 前一日收盘价必须大于0
3. **日期格式**: 自动处理日期格式转换
4. **异常处理**: 包含完整的错误处理和验证机制

## 文件位置

- 指标文件: `indicators/two_day_gain.py`
- 示例文件: `examples/two_day_gain_example.py`
- 测试文件: `test_two_day_gain.py`

## 运行示例

```bash
# 运行示例
python examples/two_day_gain_example.py

# 运行测试
python test_two_day_gain.py
```
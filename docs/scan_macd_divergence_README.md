# MACD顶底背离信号扫描工具

## 功能描述

`scan_macd_divergence.py` 是一个用于扫描自选股票MACD顶底背离信号的命令行工具。该工具能够：

- 扫描自选股票列表中的所有股票
- 检测日线、周线、月线的MACD顶底背离信号
- 支持指定回看天数和背离类型过滤
- 自动刷新股票数据（可选）
- 生成详细的扫描报告并保存为JSON文件

## 背离信号说明

### 顶背离（看跌信号）
- **定义**：价格创新高，但MACD指标未创新高
- **含义**：预示股价可能下跌，是潜在的卖出信号
- **识别**：价格走势向上，MACD走势向下或平缓

### 底背离（看多信号）
- **定义**：价格创新低，但MACD指标未创新低
- **含义**：预示股价可能上涨，是潜在的买入信号
- **识别**：价格走势向下，MACD走势向上或平缓

## 使用方法

### 基本用法

```bash
# 扫描所有自选股票的MACD背离信号（默认：日线+周线+月线，最近60天）
python cli/commands/scan_macd_divergence.py

# 扫描全部A股市场（而非自选股票）
python cli/commands/scan_macd_divergence.py --scan-scope all

# 只扫描中国A股市场的自选股票
python cli/commands/scan_macd_divergence.py --market cn

# 不刷新数据，使用现有数据扫描
python cli/commands/scan_macd_divergence.py --no-refresh
```

### 高级用法

```bash
# 只扫描日线数据，回看30天
python cli/commands/scan_macd_divergence.py --timeframes daily --lookback-days 30

# 只扫描底背离信号（看多信号）
python cli/commands/scan_macd_divergence.py --divergence-type bullish

# 只扫描顶背离信号（看跌信号）
python cli/commands/scan_macd_divergence.py --divergence-type bearish

# 强制刷新数据后扫描
python cli/commands/scan_macd_divergence.py --force-refresh

# 指定输出文件名
python cli/commands/scan_macd_divergence.py --output my_macd_scan.json

# 扫描全部A股市场，不刷新数据，回看30天
python cli/commands/scan_macd_divergence.py --scan-scope all --no-refresh --lookback-days 30

# 只显示最近1周内的背离信号
python cli/commands/scan_macd_divergence.py --recent-signals-only

# 组合使用：扫描日线数据，只显示最近1周内的底背离信号
python cli/commands/scan_macd_divergence.py --timeframes daily --divergence-type bullish --recent-signals-only
```

### 参数说明

| 参数 | 说明 | 默认值 | 示例 |
|------|------|--------|------|
| `--source` | 自选股来源过滤 | 无 | `--source tushare` |
| `--market` | 市场过滤 | 无 | `--market cn` (中国A股) |
| `--no-refresh` | 不刷新数据 | False | `--no-refresh` |
| `--force-refresh` | 强制刷新数据 | False | `--force-refresh` |
| `--output` | 输出文件名 | 自动生成 | `--output result.json` |
| `--timeframes` | 时间周期 | daily weekly monthly | `--timeframes daily weekly` |
| `--lookback-days` | 回看天数 | 60 | `--lookback-days 30` |
| `--divergence-type` | 背离类型 | both | `--divergence-type bullish` |
| `--scan-scope` | 扫描范围 | watchlist | `--scan-scope all` (全部A股) |
| `--recent-signals-only` | 仅显示最近1周内的信号 | False | `--recent-signals-only` |

### 背离类型选项

- `bullish`: 只扫描底背离（看多信号）
- `bearish`: 只扫描顶背离（看跌信号）
- `both`: 扫描所有背离信号（默认）

### 时间周期选项

- `daily`: 日线数据
- `weekly`: 周线数据
- `monthly`: 月线数据

可以组合使用，例如：`--timeframes daily weekly`

## 输出结果

### 控制台输出

扫描完成后，工具会在控制台显示：

```
============================================================
MACD顶底背离信号扫描结果
============================================================
扫描时间: 2025-08-08 01:05:34
扫描范围: 最近30天
时间周期: daily, weekly, monthly
总扫描股票: 298 只
发现背离信号: 29 只
命中率: 9.7%

发现MACD背离信号的股票:
------------------------------------------------------------------------------------------------------------------------
序号 股票                 日线背离             周线背离             月线背离             总计           
------------------------------------------------------------------------------------------------------------------------
1    东方中科(002819)      顶0/底1              -                    -                    顶0/底1        
2    华友钴业(603799)      顶1/底0              -                    -                    顶1/底0        
...
```

### JSON文件输出

详细的扫描结果会保存为JSON文件，包含：

- 每只股票的详细背离信号信息
- 背离发生的具体日期和价格
- MACD指标的具体数值
- 背离强度评分
- 扫描参数和统计信息

文件默认保存在：`data/exports/macd_divergence_scan_results_YYYYMMDD_HHMMSS.json`

## 注意事项

1. **数据要求**：MACD计算需要足够的历史数据（至少60个交易日）
2. **网络连接**：如果选择刷新数据，需要稳定的网络连接
3. **扫描时间**：扫描大量股票可能需要较长时间，建议耐心等待
4. **信号解读**：背离信号仅供参考，投资决策需结合其他技术指标和基本面分析
5. **风险提示**：股市有风险，投资需谨慎

## 技术原理

### MACD指标计算

- **快线EMA**：12日指数移动平均线
- **慢线EMA**：26日指数移动平均线
- **MACD线**：快线EMA - 慢线EMA
- **信号线**：MACD线的9日指数移动平均线
- **柱状图**：MACD线 - 信号线

### 背离检测算法

1. **峰谷识别**：使用滑动窗口方法识别价格和MACD的峰值、谷值
2. **背离匹配**：比较价格峰谷与MACD峰谷的走势方向
3. **时间过滤**：只保留指定回看期内的背离信号
4. **强度计算**：根据MACD差值计算背离强度

## 示例场景

### 场景1：日常监控
```bash
# 每日扫描，只看最近30天的信号
python cli/commands/scan_macd_divergence.py --lookback-days 30 --no-refresh
```

### 场景2：周末复盘
```bash
# 强制刷新数据，全面扫描
python cli/commands/scan_macd_divergence.py --force-refresh
```

### 场景3：寻找买入机会
```bash
# 只扫描底背离信号
python cli/commands/scan_macd_divergence.py --divergence-type bullish --market cn
```

### 场景4：风险控制
```bash
# 只扫描顶背离信号，寻找潜在卖点
python cli/commands/scan_macd_divergence.py --divergence-type bearish --timeframes daily
```

### 场景5：全市场扫描
```bash
# 扫描全部A股市场，寻找MACD背离机会
python cli/commands/scan_macd_divergence.py --scan-scope all --no-refresh --lookback-days 30

# 扫描全部A股的底背离信号，寻找买入机会
python cli/commands/scan_macd_divergence.py --scan-scope all --divergence-type bullish --timeframes daily weekly
```

### 场景6：短期信号筛选
```bash
# 只关注最近1周内出现的背离信号，适合短线交易
python cli/commands/scan_macd_divergence.py --recent-signals-only --timeframes daily

# 结合全市场扫描，寻找最近1周内的新机会
python cli/commands/scan_macd_divergence.py --scan-scope all --recent-signals-only --divergence-type bullish
```
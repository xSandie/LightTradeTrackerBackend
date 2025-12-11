# 扫描结果返回格式统一重构方案

## 1. 目标
统一各个扫描命令（Scan Command）的返回结果结构，以便前端能够使用一套通用的接口展示不同类型的扫描结果。核心目标是提取出通用的关键字段（如股票代码、名称、信号日期、信号类型、方向等），同时保留各自特有的详细数据。

## 2. 现状分析

目前系统中有以下 5 种主要的扫描命令，其返回结构各不相同：

1.  **突破扫描 (Breakout)**
    *   返回项: `BreakoutScanResultItem`
    *   特有字段: `is_breakout`, `consolidation`, `breakout`
    *   日期字段: `analysis_date`
    *   信号方向: 隐含为向上突破 (Buy)

2.  **底部抬升 (Lifting)**
    *   返回项: `dict` (在 `_scan_single_stock` 中构建)
    *   特有字段: `last_lifting_region`, `total_regions`
    *   日期字段: `last_lifting_region.end_date`
    *   信号方向: 隐含为看多 (Buy)

3.  **MACD 背离 (MACD Divergence)**
    *   返回项: `MACDDivergenceScanResultItem`
    *   特有字段: `timeframe_results`, `total_divergences`
    *   日期字段: 需从 `divergences` 中解析最新日期
    *   信号方向: `bullish` (底背离/Buy) 或 `bearish` (顶背离/Sell)

4.  **窄幅整理 (Narrow Range)**
    *   返回项: `NarrowRangeScanResultItem`
    *   特有字段: `range_pct`, `price_position`
    *   日期字段: `latest_date`
    *   信号方向: 中性 (Neutral) 或 待突破

5.  **TD9 信号 (TD9)**
    *   返回项: `TD9ScanResultItem`
    *   特有字段: `count`, `signal_strength`
    *   日期字段: `signal_date`
    *   信号方向: `signal_type` ('buy'/'sell')

6.  **均线接近 (Near MA)**
    *   返回项: `NearMAScanResultItem`
    *   特有字段: `ma_value`, `deviation_pct`
    *   日期字段: `target_date`
    *   信号方向: 取决于 `direction` 和价格位置

## 3. 建议的统一结构

建议在 API 响应层级（或 `ScanResult` 中）增加一个统一的 `items` 列表，其中每个元素都包含以下**标准字段**，并将原始的详细数据放入 `details` 字段中。

### 3.1 标准字段定义 (Standard Fields)

```json
{
  "symbol": "AAPL",                // 股票代码 (String)
  "name": "Apple Inc.",            // 股票名称 (String)
  "market": "us",                  // 市场 (String: us/hk/cn)
  "display_name": "AAPL(Apple)",   // 显示名称 (String)
  "price": 150.5,                  // 当前价格或信号触发价格 (Float)
  "signal_date": "2023-10-27",     // 最新信号出现的日期 (YYYY-MM-DD)
  "signal_type": "BUY",            // 信号类型 (Enum: BUY, SELL, NEUTRAL, WARNING)
  "signal_name": "TD9 Buy",        // 信号名称描述 (String, e.g. "日线底背离", "向上突破")
  "signal_score": 0.85,            // 信号强度/得分 (Float, 0.0-1.0, 可选)
  "details": { ... }               // 原始的完整数据结构 (Object)
}
```

### 3.2 字段映射方案

| 扫描类型 | `signal_date` | `signal_type` | `signal_name` | `price` |
| :--- | :--- | :--- | :--- | :--- |
| **Breakout** | `analysis_date` | `BUY` (通常突破为买入) | "突破整理平台" | 突破价格 |
| **Lifting** | `last_lifting_region.end_date` | `BUY` | "底部抬升" | 现价 |
| **MACD Div** | 最新背离日期 | `BUY` (底背离) / `SELL` (顶背离) | "{周期}{方向}背离" | 现价 |
| **Narrow Range** | `latest_date` | `NEUTRAL` | "窄幅整理" | `current_price` |
| **TD9** | `signal_date` | `BUY` (buy) / `SELL` (sell) | "TD9 {type}" | `price` |
| **Near MA** | `target_date` | `NEUTRAL`  | "接近 {SMA / EMA}" | `current_price` |

## 4. 重构计划

### 步骤 1: 定义基类/接口
在 `models/scan_interface.py` 或 `models/scan_result_item.py` 中定义 Mixin。

### 步骤 2: 更新各个 ScanResultItem 类
修改各个命令中的 `ResultItem` 类（如 `BreakoutScanResultItem`），修改现有的 `to_dict()` 方法以包含标准字段。

建议采用**“标准字段 + 扩展字段”**的模式：
在 `to_dict()` 返回的字典中，**顶层**必须包含标准字段，原有特有字段可以保持在顶层（兼容旧版）或移动到 `details` 中。为了保持向后兼容，建议**保持原有字段在顶层，同时确保标准字段存在**。

### 步骤 3: 统一 `ScanResultFactory`
确保 `ScanResultFactory` 创建的 `ScanResult` 对象在序列化时，能够输出统一结构的列表。

### 步骤 4: 更新 API 响应
检查 `api/tasks/stock_tasks.py`，确保 Celery 任务返回的数据结构符合前端预期。

## 5. 示例代码片段

以 `BreakoutScanResultItem` 为例：

```python
class BreakoutScanResultItem:
    # ... existing init ...
    
    def to_dict(self) -> Dict[str, Any]:
        base_dict = {
            # --- 标准统一字段 ---
            'symbol': self.stock_info.symbol,
            'name': self.stock_info.name,
            'market': self.stock_info.market,
            'display_name': self.stock_info.display_name,
            'price': self.breakout.get('price', 0.0), # 需确认取值逻辑
            'signal_date': self.analysis_date,
            'signal_type': 'BUY',
            'signal_name': '平台突破',
            # ------------------
            
            # --- 原有特有字段 (保持兼容) ---
            'is_breakout': self.is_breakout,
            'signal_strength': self.signal_strength,
            'consolidation': self.consolidation,
            # ...
        }
        return base_dict
```

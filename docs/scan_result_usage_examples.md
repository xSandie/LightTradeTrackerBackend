# 扫描结果抽象类使用示例

本文档展示如何使用新的扫描结果抽象类来处理不同类型的扫描结果。

## 基本使用

### 1. 导入模块

```python
from models.scan_interface import (
    ScanResult, ScanResultFactory,
    TD9ScanResultItem, MACDScanResultItem, LiftingScanResultItem,
    StockInfo, TD9ScanParameters, MACDScanParameters, LiftingScanParameters,
    merge_scan_results, compare_scan_results
)
from datetime import datetime
```

### 2. 创建扫描结果

#### 从现有字典数据创建

```python
# 假设你有现有的TD9扫描结果字典
td9_result_dict = {
    "stocks_with_signals": [
        {
            "symbol": "AAPL",
            "market": "us",
            "name": "苹果公司",
            "display_name": "苹果公司(AAPL)",
            "signals": {
                "daily": {
                    "buy_signals": [...],
                    "sell_signals": [...]
                }
            },
            "total_signals_count": 5
        }
    ],
    "total_scanned": 100,
    "scan_time": "2025-01-08 10:30:00",
    "scan_parameters": {
        "scan_scope": "watchlist",
        "timeframes": ["daily"],
        "signal_type": "buy"
    }
}

# 使用工厂方法创建结果对象
td9_result = ScanResultFactory.from_dict(td9_result_dict, 'td9')
```

#### 手动创建扫描结果

```python
# 创建股票信息
stock_info = StockInfo(
    symbol="AAPL",
    market="us",
    name="苹果公司"
)

# 创建TD9结果项
td9_item = TD9ScanResultItem(
    stock_info=stock_info,
    signals={
        "daily": {
            "buy_signals": [{"date": "2025-01-08", "price": 150.0}],
            "sell_signals": []
        }
    },
    total_signals_count=1
)

# 创建扫描参数
params = TD9ScanParameters(
    scan_scope="watchlist",
    timeframes=["daily"],
    signal_type="buy"
)

# 创建完整的扫描结果
td9_result = ScanResult(
    result_items=[td9_item],
    total_scanned=100,
    scan_time=datetime.now(),
    scan_parameters=params,
    scan_type="td9"
)
```

### 3. 使用扫描结果

#### 基本属性访问

```python
print(f"扫描类型: {td9_result.scan_type}")
print(f"总扫描数量: {td9_result.total_scanned}")
print(f"命中数量: {td9_result.hit_count}")
print(f"命中率: {td9_result.hit_rate:.2f}%")
print(f"扫描时间: {td9_result.scan_time}")
```

#### 筛选结果

```python
# 获取信号数量大于等于3的股票
high_signal_stocks = td9_result.get_stocks_by_signal_count(min_count=3)
print(f"高信号股票数量: {len(high_signal_stocks)}")

# 遍历结果项
for item in td9_result.result_items:
    print(f"股票: {item.stock_info.display_name}")
    print(f"信号数量: {item.get_signal_count()}")
```

#### 序列化和保存

```python
# 转换为字典（向后兼容）
result_dict = td9_result.to_dict()

# 转换为JSON字符串
json_str = td9_result.to_json()

# 保存到文件
td9_result.save_to_file("td9_scan_results.json")
```

## 不同扫描类型的示例

### MACD背离扫描结果

```python
# 创建MACD扫描结果
macd_result_dict = {
    "stocks_with_signals": [
        {
            "symbol": "002819",
            "market": "cn",
            "name": "东方中科",
            "display_name": "东方中科(002819)",
            "timeframe_results": {
                "daily": {
                    "divergences": {
                        "bearish_divergences": [],
                        "bullish_divergences": [...]
                    },
                    "bearish_count": 0,
                    "bullish_count": 1
                }
            },
            "total_divergences_count": {
                "bearish": 0,
                "bullish": 1
            }
        }
    ],
    "total_scanned": 200,
    "scan_time": "2025-01-08 11:00:00",
    "scan_parameters": {
        "scan_scope": "all",
        "timeframes": ["daily"],
        "lookback_days": 60
    }
}

macd_result = ScanResultFactory.from_dict(macd_result_dict, 'macd_divergence')

# 访问MACD特有的信息
for item in macd_result.result_items:
    divergence_count = item.get_signal_count()
    print(f"股票: {item.stock_info.display_name}")
    print(f"看涨背离: {divergence_count['bullish']}")
    print(f"看跌背离: {divergence_count['bearish']}")
```

### 底部抬升扫描结果

```python
# 创建底部抬升扫描结果
lifting_result_dict = {
    "stocks_with_lifting": [
        {
            "symbol": "002166",
            "market": "cn",
            "name": "莱茵生物",
            "display_name": "莱茵生物(002166)",
            "last_lifting_region": {
                "start_date": "2025-07-10",
                "end_date": "2025-08-07",
                "window_gain": 2.69,
                "duration_days": 28,
                "minima_count": 2
            },
            "total_regions": 1,
            "statistics": {
                "avg_gain": 2.69,
                "success_rate": 100.0
            }
        }
    ],
    "total_scanned": 150,
    "scan_time": "2025-01-08 12:00:00",
    "scan_parameters": {
        "scan_scope": "watchlist",
        "scan_period": "最近1个月"
    }
}

lifting_result = ScanResultFactory.from_dict(lifting_result_dict, 'lifting')

# 访问底部抬升特有的信息
for item in lifting_result.result_items:
    print(f"股票: {item.stock_info.display_name}")
    print(f"抬升区域数量: {item.get_signal_count()}")
    print(f"最近抬升涨幅: {item.last_lifting_region['window_gain']:.2f}%")
```

## 高级功能

### 合并扫描结果

```python
# 假设你有多个相同类型的扫描结果
result1 = ScanResultFactory.from_file("td9_scan_1.json", 'td9')
result2 = ScanResultFactory.from_file("td9_scan_2.json", 'td9')

# 合并结果
merged_result = merge_scan_results(result1, result2)
print(f"合并后总扫描数量: {merged_result.total_scanned}")
print(f"合并后命中数量: {merged_result.hit_count}")
```

### 比较扫描结果

```python
# 比较两个扫描结果
comparison = compare_scan_results(result1, result2)
print(f"共同股票: {comparison['common_stocks']}")
print(f"仅在结果1中: {comparison['only_in_result1']}")
print(f"仅在结果2中: {comparison['only_in_result2']}")
```

### 从文件加载结果

```python
# 从JSON文件加载扫描结果
td9_result = ScanResultFactory.from_file("td9_scan_results.json", 'td9')
macd_result = ScanResultFactory.from_file("macd_scan_results.json", 'macd_divergence')
lifting_result = ScanResultFactory.from_file("lifting_scan_results.json", 'lifting')
```

## 在扫描函数中的集成

### 修改现有扫描函数

```python
# 在scan_td9.py中的execute方法
def execute(self, scan_scope='watchlist', **kwargs):
    # ... 现有的扫描逻辑 ...
    
    # 创建传统格式的结果
    traditional_result = {
        'stocks_with_signals': stocks_with_signals,
        'total_scanned': total_scanned,
        'scan_time': scan_time,
        'scan_parameters': scan_parameters
    }
    
    # 同时创建新格式的结果对象
    structured_result = ScanResultFactory.from_dict(traditional_result, 'td9')
    
    # 可以选择返回哪种格式，或者两种都返回
    return {
        'traditional': traditional_result,
        'structured': structured_result
    }
    
    # 或者只返回传统格式以保持向后兼容
    return traditional_result
```

### 新的扫描函数设计

```python
class ModernScanCommand:
    """使用新抽象类的现代扫描命令"""
    
    def execute_td9_scan(self, **kwargs) -> ScanResult[TD9ScanResultItem]:
        """执行TD9扫描并返回结构化结果"""
        # ... 扫描逻辑 ...
        
        # 直接创建结构化结果
        items = []
        for stock_data in scan_results:
            stock_info = StockInfo(
                symbol=stock_data['symbol'],
                market=stock_data['market'],
                name=stock_data['name']
            )
            item = TD9ScanResultItem(
                stock_info=stock_info,
                signals=stock_data['signals'],
                total_signals_count=stock_data['total_signals_count']
            )
            items.append(item)
        
        params = TD9ScanParameters(**kwargs)
        return ScanResult(
            result_items=items,
            total_scanned=total_scanned,
            scan_time=datetime.now(),
            scan_parameters=params,
            scan_type='td9'
        )
```

## 测试示例

```python
import unittest
from models.scan_interface import *

class TestScanResults(unittest.TestCase):
    
    def test_stock_info_display_name(self):
        stock = StockInfo(symbol="AAPL", market="us", name="苹果公司")
        self.assertEqual(stock.display_name, "苹果公司(AAPL)")
    
    def test_td9_result_creation(self):
        stock_info = StockInfo("AAPL", "us", "苹果公司")
        item = TD9ScanResultItem(
            stock_info=stock_info,
            signals={"daily": {"buy_signals": [], "sell_signals": []}},
            total_signals_count=0
        )
        self.assertEqual(item.get_signal_count(), 0)
    
    def test_scan_result_hit_rate(self):
        result = ScanResult(
            result_items=[],
            total_scanned=100,
            scan_time=datetime.now(),
            scan_parameters=TD9ScanParameters(),
            scan_type='td9'
        )
        self.assertEqual(result.hit_rate, 0.0)
    
    def test_factory_from_dict(self):
        data = {
            "stocks_with_signals": [],
            "total_scanned": 100,
            "scan_time": "2025-01-08 10:00:00",
            "scan_parameters": {"scan_scope": "watchlist"}
        }
        result = ScanResultFactory.from_dict(data, 'td9')
        self.assertEqual(result.scan_type, 'td9')
        self.assertEqual(result.total_scanned, 100)

if __name__ == '__main__':
    unittest.main()
```

## 迁移指南

### 渐进式迁移步骤

1. **第一阶段**：在现有扫描函数中添加新格式支持
   ```python
   # 保持现有返回格式，同时提供新格式的转换方法
   def execute(self, **kwargs):
       traditional_result = self._scan_traditional()
       return traditional_result
   
   def get_structured_result(self, **kwargs):
       traditional_result = self.execute(**kwargs)
       return ScanResultFactory.from_dict(traditional_result, self.scan_type)
   ```

2. **第二阶段**：更新调用方代码使用新格式
   ```python
   # 旧代码
   result = scanner.execute()
   stocks = result['stocks_with_signals']
   
   # 新代码
   result = scanner.get_structured_result()
   stocks = result.result_items
   ```

3. **第三阶段**：完全切换到新格式
   ```python
   def execute(self, **kwargs) -> ScanResult:
       # 直接返回结构化结果
       return self._create_structured_result()
   ```

这种渐进式的迁移方式可以确保系统的稳定性，同时逐步享受新抽象类带来的好处。
# 扫描结果抽象设计

## 概述

本文档描述了对股票扫描功能返回结果的抽象设计，旨在为不同类型的扫描算法（TD9、MACD背离、底部抬升等）提供统一的结果结构。

## 现状分析

### 当前扫描函数返回结构

目前系统中有三个主要的扫描函数：

1. **TD9扫描** (`scan_td9.py`)
2. **MACD背离扫描** (`scan_macd_divergence.py`)
3. **底部抬升扫描** (`scan_lifting.py`)

### 共同结构特征

所有扫描函数都返回包含以下字段的字典：

```python
{
    "stocks_with_signals": [...],  # 或 "stocks_with_lifting"
    "total_scanned": int,
    "scan_time": datetime,
    "scan_parameters": {...}
}
```

### 差异化特征

#### 1. TD9扫描结果
```python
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
        "total_signals_count": int
    }
]
```

#### 2. MACD背离扫描结果
```python
"stocks_with_signals": [
    {
        "symbol": "002819",
        "market": "cn",
        "name": "东方中科",
        "display_name": "东方中科(002819)",
        "timeframe_results": {
            "daily": {
                "divergences": {
                    "bearish_divergences": [...],
                    "bullish_divergences": [...]
                },
                "bearish_count": int,
                "bullish_count": int,
                "latest_macd": {...}
            }
        },
        "total_divergences_count": {
            "bearish": int,
            "bullish": int
        }
    }
]
```

#### 3. 底部抬升扫描结果
```python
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
        "total_regions": int,
        "statistics": {...}
    }
]
```

## 抽象设计方案

### 设计原则

1. **统一性**：提供统一的接口和数据结构
2. **扩展性**：支持新的扫描算法类型
3. **类型安全**：使用强类型定义
4. **向后兼容**：不破坏现有代码
5. **可序列化**：支持JSON序列化

### 核心类设计

#### 1. 基础股票信息类

```python
from dataclasses import dataclass
from typing import Optional

@dataclass
class StockInfo:
    """股票基础信息"""
    symbol: str
    market: str
    name: str
    display_name: Optional[str] = None
    
    def __post_init__(self):
        if self.display_name is None:
            self.display_name = f"{self.name}({self.symbol})"
```

#### 2. 扫描参数基类

```python
from abc import ABC, abstractmethod
from typing import Dict, Any

@dataclass
class ScanParameters(ABC):
    """扫描参数基类"""
    scan_scope: str = 'watchlist'  # 'watchlist' or 'all'
    
    @abstractmethod
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        pass
```

#### 3. 具体扫描参数类

```python
@dataclass
class TD9ScanParameters(ScanParameters):
    """TD9扫描参数"""
    source: Optional[str] = None
    market: Optional[str] = None
    refresh_data: bool = True
    force_refresh: bool = False
    timeframes: List[str] = None
    signal_type: str = 'buy'
    scan_period: str = '最近1个月'
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class MACDScanParameters(ScanParameters):
    """MACD背离扫描参数"""
    timeframes: List[str] = None
    lookback_days: int = 60
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class LiftingScanParameters(ScanParameters):
    """底部抬升扫描参数"""
    scan_period: str = '最近1个月'
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
```

#### 4. 扫描结果项基类

```python
from abc import ABC, abstractmethod
from typing import Dict, Any, Union

@dataclass
class ScanResultItem(ABC):
    """扫描结果项基类"""
    stock_info: StockInfo
    
    @abstractmethod
    def get_signal_count(self) -> Union[int, Dict[str, int]]:
        """获取信号数量"""
        pass
    
    @abstractmethod
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        pass
```

#### 5. 具体扫描结果项类

```python
@dataclass
class TD9ScanResultItem(ScanResultItem):
    """TD9扫描结果项"""
    signals: Dict[str, Dict[str, List[Dict[str, Any]]]]
    total_signals_count: int
    
    def get_signal_count(self) -> int:
        return self.total_signals_count
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'symbol': self.stock_info.symbol,
            'market': self.stock_info.market,
            'name': self.stock_info.name,
            'display_name': self.stock_info.display_name,
            'signals': self.signals,
            'total_signals_count': self.total_signals_count
        }

@dataclass
class MACDScanResultItem(ScanResultItem):
    """MACD背离扫描结果项"""
    timeframe_results: Dict[str, Dict[str, Any]]
    total_divergences_count: Dict[str, int]
    
    def get_signal_count(self) -> Dict[str, int]:
        return self.total_divergences_count
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'symbol': self.stock_info.symbol,
            'market': self.stock_info.market,
            'name': self.stock_info.name,
            'display_name': self.stock_info.display_name,
            'timeframe_results': self.timeframe_results,
            'total_divergences_count': self.total_divergences_count
        }

@dataclass
class LiftingScanResultItem(ScanResultItem):
    """底部抬升扫描结果项"""
    last_lifting_region: Dict[str, Any]
    total_regions: int
    statistics: Dict[str, Any]
    
    def get_signal_count(self) -> int:
        return self.total_regions
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'symbol': self.stock_info.symbol,
            'market': self.stock_info.market,
            'name': self.stock_info.name,
            'display_name': self.stock_info.display_name,
            'last_lifting_region': self.last_lifting_region,
            'total_regions': self.total_regions,
            'statistics': self.statistics
        }
```

#### 6. 通用扫描结果类

```python
from datetime import datetime
from typing import List, TypeVar, Generic

T = TypeVar('T', bound=ScanResultItem)

@dataclass
class ScanResult(Generic[T]):
    """通用扫描结果类"""
    result_items: List[T]
    total_scanned: int
    scan_time: datetime
    scan_parameters: ScanParameters
    scan_type: str  # 'td9', 'macd_divergence', 'lifting'
    
    @property
    def hit_count(self) -> int:
        """命中数量"""
        return len(self.result_items)
    
    @property
    def hit_rate(self) -> float:
        """命中率"""
        if self.total_scanned == 0:
            return 0.0
        return self.hit_count / self.total_scanned * 100
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式（向后兼容）"""
        # 根据扫描类型确定结果键名
        if self.scan_type == 'lifting':
            result_key = 'stocks_with_lifting'
        else:
            result_key = 'stocks_with_signals'
        
        return {
            result_key: [item.to_dict() for item in self.result_items],
            'total_scanned': self.total_scanned,
            'scan_time': self.scan_time.strftime('%Y-%m-%d %H:%M:%S'),
            'scan_parameters': self.scan_parameters.to_dict()
        }
    
    def to_json(self) -> str:
        """转换为JSON字符串"""
        import json
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)
```

### 工厂模式支持

```python
class ScanResultFactory:
    """扫描结果工厂类"""
    
    @staticmethod
    def create_td9_result(
        result_items: List[Dict[str, Any]],
        total_scanned: int,
        scan_time: datetime,
        scan_parameters: Dict[str, Any]
    ) -> ScanResult[TD9ScanResultItem]:
        """创建TD9扫描结果"""
        items = []
        for item_data in result_items:
            stock_info = StockInfo(
                symbol=item_data['symbol'],
                market=item_data['market'],
                name=item_data['name'],
                display_name=item_data['display_name']
            )
            item = TD9ScanResultItem(
                stock_info=stock_info,
                signals=item_data['signals'],
                total_signals_count=item_data['total_signals_count']
            )
            items.append(item)
        
        params = TD9ScanParameters(**scan_parameters)
        return ScanResult(
            result_items=items,
            total_scanned=total_scanned,
            scan_time=scan_time,
            scan_parameters=params,
            scan_type='td9'
        )
    
    # 类似地实现 create_macd_result 和 create_lifting_result
```

## 实施计划

### 第一阶段：创建抽象类
1. 在 `models/` 目录下创建 `scan_results.py`
2. 实现所有基础类和具体类
3. 添加单元测试

### 第二阶段：直接迁移
1. 更新调用方代码使用新格式

### 第三阶段：扩展功能
1. 添加结果比较功能
2. 实现结果合并功能
3. 支持结果持久化

## 优势

1. **类型安全**：使用dataclass和泛型提供编译时类型检查
2. **统一接口**：所有扫描结果都有相同的基础操作
3. **易于扩展**：新增扫描算法只需继承基类
4. **向后兼容**：通过`to_dict()`方法保持与现有代码的兼容性
5. **可测试性**：清晰的类结构便于单元测试
6. **可维护性**：集中的结果处理逻辑

## 注意事项

1. **性能考虑**：对于大量数据，考虑使用生成器或分页
2. **内存管理**：避免在结果对象中存储大量原始数据
3. **序列化**：确保所有字段都可以JSON序列化
4. **版本兼容**：为未来的结构变更预留扩展空间

## 总结

通过这个抽象设计，我们可以：
- 统一不同扫描算法的结果格式
- 提供类型安全的操作接口
- 简化结果处理和展示逻辑
- 为未来的功能扩展奠定基础

这个设计既保持了向后兼容性，又为系统的长期发展提供了良好的架构基础。
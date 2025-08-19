"""扫描结果抽象类模块

本模块提供了统一的扫描结果数据结构，支持不同类型的股票扫描算法。
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Dict, Any, List, Optional, Union, TypeVar, Generic
import json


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


@dataclass
class ScanParameters(ABC):
    """扫描参数基类"""
    scan_scope: str = 'watchlist'  # 'watchlist' or 'all'
    force_refresh: bool = False
    refresh_data: bool = True
    
    @abstractmethod
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        pass


@dataclass
class TD9ScanParameters(ScanParameters):
    """TD9扫描参数"""
    source: Optional[str] = None
    market: Optional[str] = None
    timeframes: Optional[List[str]] = None
    signal_type: str = 'both'
    scan_period: str = '最近1个月'
    
    def __post_init__(self):
        if self.timeframes is None:
            self.timeframes = ['daily']
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class MACDScanParameters(ScanParameters):
    """MACD背离扫描参数"""
    source: Optional[str] = None
    market: Optional[str] = None
    timeframes: Optional[List[str]] = None
    lookback_days: int = 60
    divergence_type: str = 'both'
    scan_period: str = '最近60天'
    recent_signals_only: bool = False
    
    def __post_init__(self):
        if self.timeframes is None:
            self.timeframes = ['daily']
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class LiftingScanParameters(ScanParameters):
    """底部抬升扫描参数"""
    source: Optional[str] = None
    market: Optional[str] = None
    refresh_data: bool = True
    scan_period: str = '最近1个月'
    recent_signals_only: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class PriceBelowMAScanParameters(ScanParameters):
    """现价低于均价扫描参数"""
    source: Optional[str] = None
    market: Optional[str] = None
    refresh_data: bool = True
    scan_period: str = '150日收盘价均价'
    ma_period: int = 150
    price_type: str = 'close'
    deviation_threshold: Optional[float] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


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


@dataclass
class PriceBelowMAScanResultItem(ScanResultItem):
    """现价低于均价扫描结果项"""
    current_price: float
    ma_value: float
    deviation_pct: float
    latest_date: str
    recommendation: str
    
    def get_signal_count(self) -> int:
        return 1  # 每个符合条件的股票算作1个信号
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'symbol': self.stock_info.symbol,
            'market': self.stock_info.market,
            'name': self.stock_info.name,
            'display_name': self.stock_info.display_name,
            'current_price': self.current_price,
            'ma_value': self.ma_value,
            'deviation_pct': self.deviation_pct,
            'latest_date': self.latest_date,
            'recommendation': self.recommendation
        }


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
    
    def get_stocks_by_signal_count(self, min_count: int = 1) -> List[T]:
        """根据信号数量筛选股票"""
        filtered_items = []
        for item in self.result_items:
            signal_count = item.get_signal_count()
            if isinstance(signal_count, int):
                if signal_count >= min_count:
                    filtered_items.append(item)
            elif isinstance(signal_count, dict):
                total_signals = sum(signal_count.values())
                if total_signals >= min_count:
                    filtered_items.append(item)
        return filtered_items
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式（向后兼容）"""
        # 处理scan_time的格式化
        if isinstance(self.scan_time, datetime):
            scan_time_str = self.scan_time.strftime('%Y-%m-%d %H:%M:%S')
        else:
            scan_time_str = str(self.scan_time)
        
        return {
            'result_items': [item.to_dict() for item in self.result_items],
            'total_scanned': self.total_scanned,
            'scan_time': scan_time_str,
            'scan_parameters': self.scan_parameters.to_dict()
        }
    
    def to_json(self, ensure_ascii: bool = False, indent: int = 2) -> str:
        """转换为JSON字符串"""
        return json.dumps(self.to_dict(), ensure_ascii=ensure_ascii, indent=indent)
    
    def save_to_file(self, file_path: str) -> None:
        """保存结果到文件"""
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(self.to_json())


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
                display_name=item_data.get('display_name')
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
    
    @staticmethod
    def create_macd_result(
        result_items: List[Dict[str, Any]],
        total_scanned: int,
        scan_time: datetime,
        scan_parameters: Dict[str, Any]
    ) -> ScanResult[MACDScanResultItem]:
        """创建MACD背离扫描结果"""
        items = []
        for item_data in result_items:
            stock_info = StockInfo(
                symbol=item_data['symbol'],
                market=item_data['market'],
                name=item_data['name'],
                display_name=item_data.get('display_name')
            )
            item = MACDScanResultItem(
                stock_info=stock_info,
                timeframe_results=item_data['timeframe_results'],
                total_divergences_count=item_data['total_divergences_count']
            )
            items.append(item)
        
        params = MACDScanParameters(**scan_parameters)
        return ScanResult(
            result_items=items,
            total_scanned=total_scanned,
            scan_time=scan_time,
            scan_parameters=params,
            scan_type='macd_divergence'
        )
    
    @staticmethod
    def create_lifting_result(
        result_items: List[Dict[str, Any]],
        total_scanned: int,
        scan_time: datetime,
        scan_parameters: Dict[str, Any]
    ) -> ScanResult[LiftingScanResultItem]:
        """创建底部抬升扫描结果"""
        items = []
        for item_data in result_items:
            stock_info = StockInfo(
                symbol=item_data['symbol'],
                market=item_data['market'],
                name=item_data['name'],
                display_name=item_data.get('display_name')
            )
            item = LiftingScanResultItem(
                stock_info=stock_info,
                last_lifting_region=item_data['last_lifting_region'],
                total_regions=item_data['total_regions'],
                statistics=item_data['statistics']
            )
            items.append(item)
        
        params = LiftingScanParameters(**scan_parameters)
        return ScanResult(
            result_items=items,
            total_scanned=total_scanned,
            scan_time=scan_time,
            scan_parameters=params,
            scan_type='lifting'
        )
    
    @staticmethod
    def create_price_below_ma_result(
        result_items: List[Dict[str, Any]],
        total_scanned: int,
        scan_time: datetime,
        scan_parameters: Dict[str, Any]
    ) -> ScanResult[PriceBelowMAScanResultItem]:
        """创建现价低于均价扫描结果"""
        items = []
        for item_data in result_items:
            stock_info = StockInfo(
                symbol=item_data['symbol'],
                market=item_data['market'],
                name=item_data['name'],
                display_name=item_data.get('display_name')
            )
            item = PriceBelowMAScanResultItem(
                stock_info=stock_info,
                current_price=item_data['current_price'],
                ma_value=item_data['ma_value'],
                deviation_pct=item_data['deviation_pct'],
                latest_date=item_data['latest_date'],
                recommendation=item_data['recommendation']
            )
            items.append(item)
        
        params = PriceBelowMAScanParameters(**scan_parameters)
        return ScanResult(
            result_items=items,
            total_scanned=total_scanned,
            scan_time=scan_time,
            scan_parameters=params,
            scan_type='price_below_ma'
        )
    
    @staticmethod
    def from_dict(data: Dict[str, Any], scan_type: str) -> ScanResult:
        """从字典创建扫描结果"""
        # 解析扫描时间
        if isinstance(data['scan_time'], str):
            scan_time = datetime.strptime(data['scan_time'], '%Y-%m-%d %H:%M:%S')
        else:
            scan_time = data['scan_time']
        
        # 统一使用result_items键名
        result_items = data.get('result_items', [])
        total_scanned = data['total_scanned']
        scan_parameters = data['scan_parameters']
        
        if scan_type == 'td9':
            return ScanResultFactory.create_td9_result(
                result_items, total_scanned, scan_time, scan_parameters
            )
        elif scan_type == 'macd_divergence':
            return ScanResultFactory.create_macd_result(
                result_items, total_scanned, scan_time, scan_parameters
            )
        elif scan_type == 'lifting':
            return ScanResultFactory.create_lifting_result(
                result_items, total_scanned, scan_time, scan_parameters
            )
        elif scan_type == 'price_below_ma':
            return ScanResultFactory.create_price_below_ma_result(
                result_items, total_scanned, scan_time, scan_parameters
            )
        else:
            raise ValueError(f"不支持的扫描类型: {scan_type}")
    
    @staticmethod
    def from_json(json_str: str, scan_type: str) -> ScanResult:
        """从JSON字符串创建扫描结果"""
        data = json.loads(json_str)
        return ScanResultFactory.from_dict(data, scan_type)
    
    @staticmethod
    def from_file(file_path: str, scan_type: str) -> ScanResult:
        """从文件创建扫描结果"""
        with open(file_path, 'r', encoding='utf-8') as f:
            json_str = f.read()
        return ScanResultFactory.from_json(json_str, scan_type)


# 便利函数
def merge_scan_results(*results: ScanResult) -> Optional[ScanResult]:
    """合并多个相同类型的扫描结果"""
    if not results:
        return None
    
    if len(results) == 1:
        return results[0]
    
    # 检查所有结果是否为相同类型
    scan_type = results[0].scan_type
    if not all(result.scan_type == scan_type for result in results):
        raise ValueError("只能合并相同类型的扫描结果")
    
    # 合并结果项
    merged_items = []
    total_scanned = 0
    latest_time = results[0].scan_time
    
    for result in results:
        merged_items.extend(result.result_items)
        total_scanned += result.total_scanned
        if result.scan_time > latest_time:
            latest_time = result.scan_time
    
    # 使用第一个结果的参数
    return ScanResult(
        result_items=merged_items,
        total_scanned=total_scanned,
        scan_time=latest_time,
        scan_parameters=results[0].scan_parameters,
        scan_type=scan_type
    )


def compare_scan_results(result1: ScanResult, result2: ScanResult) -> Dict[str, Any]:
    """比较两个扫描结果"""
    if result1.scan_type != result2.scan_type:
        raise ValueError("只能比较相同类型的扫描结果")
    
    # 获取股票符号集合
    symbols1 = {item.stock_info.symbol for item in result1.result_items}
    symbols2 = {item.stock_info.symbol for item in result2.result_items}
    
    return {
        'scan_type': result1.scan_type,
        'result1_count': result1.hit_count,
        'result2_count': result2.hit_count,
        'common_stocks': list(symbols1 & symbols2),
        'only_in_result1': list(symbols1 - symbols2),
        'only_in_result2': list(symbols2 - symbols1),
        'result1_time': result1.scan_time,
        'result2_time': result2.scan_time
    }
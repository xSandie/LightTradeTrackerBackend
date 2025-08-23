"""扫描结果工厂实现模块

本模块提供了扫描结果工厂类的具体实现，负责创建不同类型的扫描结果对象。
遵循接口定义与实现分离的设计原则。
"""

from datetime import datetime
from typing import Dict, Any, List
import json

from .scan_interface import (
    ScanResult, StockInfo,
    TD9ScanResultItem, TD9ScanParameters,
    MACDScanResultItem, MACDScanParameters,
    LiftingScanResultItem, LiftingScanParameters,
    PriceBelowMAScanResultItem, PriceBelowMAScanParameters
)


class ScanResultFactory:
    """扫描结果工厂类实现"""
    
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
    def create_breakout_result(
        result_items: List[Dict[str, Any]],
        total_scanned: int,
        scan_time: datetime,
        scan_parameters: Dict[str, Any]
    ) -> ScanResult:
        """创建突破扫描结果"""
        from cli.commands.scan.scan_breakout import BreakoutScanResultItem, BreakoutScanParameters
        
        items = []
        for item_data in result_items:
            stock_info = StockInfo(
                symbol=item_data['symbol'],
                market=item_data['market'],
                name=item_data['name'],
                display_name=item_data.get('display_name')
            )
            item = BreakoutScanResultItem(
                stock_info=stock_info,
                signal_strength=item_data['signal_strength'],
                is_breakout=item_data['is_breakout'],
                consolidation=item_data['consolidation'],
                breakout=item_data['breakout'],
                analysis_date=item_data['analysis_date'],
                parameters=item_data['parameters'],
                recommendation=item_data['recommendation']
            )
            items.append(item)
        
        params = BreakoutScanParameters(**scan_parameters)
        return ScanResult(
            result_items=items,
            total_scanned=total_scanned,
            scan_time=scan_time,
            scan_parameters=params,
            scan_type='breakout'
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
        elif scan_type == 'breakout':
            return ScanResultFactory.create_breakout_result(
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
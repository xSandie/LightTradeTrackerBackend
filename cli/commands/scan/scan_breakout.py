#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
突破股票扫描命令

扫描在指定时间段内横盘后出现突破的股票。
突破条件：
1. 过去N个交易日内价格振幅低于指定百分比（横盘整理）
2. 最近M天内收盘价突破过去N个交易日的最高点
3. 突破时成交量放大
"""

import os
import sys
import json
import logging
import pandas as pd
from datetime import datetime
from typing import List, Dict, Any, Optional

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

from cli.commands.scan.base_scan_command import BaseScanCommand
from indicators.breakout import BreakoutIndicator
from models.scan_interface import ScanResult, StockInfo
from models.scan_result_factory import ScanResultFactory
from utils import format_utils


class BreakoutScanResultItem:
    """突破扫描结果项"""
    
    def __init__(self, stock_info: StockInfo, is_breakout: bool, signal_strength: float,
                 analysis_date: str, consolidation: Dict[str, Any], breakout: Dict[str, Any],
                 parameters: Dict[str, Any], recommendation: str):
        self.stock_info = stock_info
        self.is_breakout = is_breakout
        self.signal_strength = signal_strength
        self.analysis_date = analysis_date
        self.consolidation = consolidation
        self.breakout = breakout
        self.parameters = parameters
        self.recommendation = recommendation
    
    def get_signal_count(self) -> int:
        """获取信号数量"""
        return 1 if self.is_breakout else 0
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        def make_json_serializable(obj):
            """确保对象可以JSON序列化"""
            if isinstance(obj, dict):
                return {k: make_json_serializable(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [make_json_serializable(item) for item in obj]
            elif hasattr(obj, 'strftime'):  # datetime对象
                return obj.strftime('%Y-%m-%d %H:%M:%S')
            elif isinstance(obj, (int, float, str, bool)) or obj is None:
                return obj
            else:
                return str(obj)
        
        return {
            'symbol': self.stock_info.symbol,
            'market': self.stock_info.market,
            'name': self.stock_info.name,
            'display_name': self.stock_info.display_name,
            'is_breakout': self.is_breakout,
            'signal_strength': self.signal_strength,
            'analysis_date': self.analysis_date,
            'consolidation': make_json_serializable(self.consolidation),
            'breakout': make_json_serializable(self.breakout),
            'parameters': make_json_serializable(self.parameters),
            'recommendation': self.recommendation
        }


class BreakoutScanParameters:
    """突破扫描参数"""
    
    def __init__(self, consolidation_days: int = 20, max_range_pct: float = 10.0,
                 breakout_days: int = 5, min_volume_ratio: float = 1.2,
                 min_signal_strength: float = 0.4, source: Optional[str] = None,
                 market: Optional[str] = None, refresh_data: bool = True,
                 scan_scope: str = 'watchlist'):
        self.consolidation_days = consolidation_days
        self.max_range_pct = max_range_pct
        self.breakout_days = breakout_days
        self.min_volume_ratio = min_volume_ratio
        self.min_signal_strength = min_signal_strength
        self.source = source
        self.market = market
        self.refresh_data = refresh_data
        self.scan_scope = scan_scope
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'consolidation_days': self.consolidation_days,
            'max_range_pct': self.max_range_pct,
            'breakout_days': self.breakout_days,
            'min_volume_ratio': self.min_volume_ratio,
            'min_signal_strength': self.min_signal_strength,
            'source': self.source,
            'market': self.market,
            'refresh_data': self.refresh_data,
            'scan_scope': self.scan_scope
        }


class BreakoutScanCommand(BaseScanCommand):
    """突破股票扫描命令"""
    
    def _setup_indicators(self) -> None:
        """设置指标"""
        self.breakout_indicator = BreakoutIndicator()
    
    def _get_scan_parameters(self, **kwargs) -> Dict[str, Any]:
        """获取扫描参数"""
        return BreakoutScanParameters(
            consolidation_days=kwargs.get('consolidation_days', 20),
            max_range_pct=kwargs.get('max_range_pct', 10.0),
            breakout_days=kwargs.get('breakout_days', 5),
            min_volume_ratio=kwargs.get('min_volume_ratio', 1.2),
            min_signal_strength=kwargs.get('min_signal_strength', 0.4),
            source=kwargs.get('source'),
            market=kwargs.get('market'),
            refresh_data=kwargs.get('refresh_data', True),
            scan_scope=kwargs.get('scan_scope', 'watchlist')
        )
    
    def _scan_single_stock(self, stock: Dict[str, Any], data: pd.DataFrame, **kwargs) -> Any:
        """扫描单只股票的逻辑
        
        Args:
            stock: 股票信息字典
            data: 股票数据DataFrame
            **kwargs: 扫描参数
            
        Returns:
            BreakoutScanResultItem: 扫描结果项，如果不符合条件返回None
        """
        try:
            symbol = stock['symbol']
            market = stock['market']
            name = stock.get('name', '')
            
            # 获取扫描参数
            scan_parameters = self._get_scan_parameters(**kwargs)
            
            self.logger.debug(f"分析股票: {symbol} ({name})")
            
            # 计算突破指标
            result = self.breakout_indicator.calculate(
                data=data,
                consolidation_days=scan_parameters.consolidation_days,
                max_range_pct=scan_parameters.max_range_pct,
                breakout_days=scan_parameters.breakout_days,
                min_volume_ratio=scan_parameters.min_volume_ratio
            )
            
            # 检查是否符合条件
            if (result['is_breakout'] and 
                result['signal_strength'] >= scan_parameters.min_signal_strength):
                
                stock_info = StockInfo(
                    symbol=symbol,
                    market=market,
                    name=name,
                    display_name=f"{symbol}({name})"
                )
                
                scan_item = BreakoutScanResultItem(
                    stock_info=stock_info,
                    is_breakout=result['is_breakout'],
                    signal_strength=result['signal_strength'],
                    analysis_date=result['analysis_date'],
                    consolidation=result['consolidation'],
                    breakout=result['breakout'],
                    parameters=result['parameters'],
                    recommendation=result['recommendation']
                )
                
                self.logger.info(
                    f"发现突破股票: {symbol}({name}) - "
                    f"信号强度: {result['signal_strength']:.2f}, "
                    f"建议: {result['recommendation']}"
                )
                
                return scan_item
            
            return None
            
        except Exception as e:
            self.logger.error(f"分析股票 {stock.get('symbol', 'Unknown')} 时出错: {str(e)}")
            return None
    
    def _scan_stocks(self, stocks: List[Dict[str, Any]], **kwargs) -> List[Any]:
        """执行具体的股票扫描逻辑（保留向后兼容）"""
        # 使用新的架构方法
        return self._scan_stocks_with_data(stocks, **kwargs)
    
    def _create_scan_result(self, scan_items: List[Any], 
                           total_scanned: int, 
                           scan_parameters: Any) -> Any:
        """创建扫描结果"""
        # 按信号强度排序
        scan_items.sort(key=lambda x: x.signal_strength, reverse=True)
        
        # 统计信息
        total_signals = sum(item.get_signal_count() for item in scan_items)
        
        # 按信号强度分类统计
        strong_signals = len([item for item in scan_items if item.signal_strength >= 0.8])
        medium_signals = len([item for item in scan_items if 0.6 <= item.signal_strength < 0.8])
        weak_signals = len([item for item in scan_items if 0.4 <= item.signal_strength < 0.6])
        
        statistics = {
            'total_scanned': total_scanned,
            'total_breakout': len(scan_items),
            'total_signals': total_signals,
            'strong_signals': strong_signals,
            'medium_signals': medium_signals,
            'weak_signals': weak_signals,
            'scan_parameters': scan_parameters.to_dict(),
            'scan_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        # 将 BreakoutScanResultItem 对象转换为字典格式
        result_items_dict = [item.to_dict() for item in scan_items]
        
        return ScanResultFactory.create_breakout_result(
            result_items=result_items_dict,
            total_scanned=total_scanned,
            scan_time=datetime.now(),
            scan_parameters=scan_parameters.to_dict()
        )
    
    def _get_csv_headers(self) -> List[str]:
        """获取CSV文件的列标题
        
        Returns:
            List[str]: CSV列标题列表
        """
        return [
            '代码', '名称', '市场', '来源',
            '信号强度', '分析日期', '建议',
            '横盘天数', '横盘振幅(%)', '横盘最高价', '横盘最低价',
            '突破价格', '突破日期', '突破幅度(%)', '成交量倍数'
        ]
    
    def _format_csv_row(self, result_item: Any) -> List[Any]:
        """将结果项格式化为CSV行数据
        
        Args:
            result_item: 扫描结果项
            
        Returns:
            List[Any]: CSV行数据列表
        """
        # 获取基本信息
        stock_info = result_item.stock_info
        
        # 获取横盘信息
        consolidation = result_item.consolidation
        consolidation_days = consolidation.get('trading_days', 0)
        consolidation_range = consolidation.get('range_pct', 0.0)
        consolidation_high = consolidation.get('high_price', 0.0)
        consolidation_low = consolidation.get('low_price', 0.0)
        
        # 获取突破信息
        breakout = result_item.breakout
        breakout_price = 0.0
        breakout_date = ""
        breakout_pct = 0.0
        volume_ratio = 0.0
        
        if breakout.get('is_breakout') and breakout.get('breakout_details'):
            details = breakout['breakout_details'][0]  # 取第一个突破日
            breakout_price = details.get('close_price', 0.0)
            breakout_date = details.get('date', '')
            breakout_pct = details.get('breakout_pct', 0.0)
        
        if breakout.get('volume_ratio'):
            volume_ratio = breakout['volume_ratio']
        
        return [
            stock_info.symbol,
            stock_info.name,
            stock_info.market,
            getattr(stock_info, 'source', ''),
            result_item.signal_strength,
            result_item.analysis_date,
            result_item.recommendation,
            consolidation_days,
            consolidation_range,
            consolidation_high,
            consolidation_low,
            breakout_price,
            breakout_date,
            breakout_pct,
            volume_ratio
        ]
    
    def _print_results(self, scan_result: Any) -> None:
        """打印结果"""
        print(f"\n" + "="*60)
        print(f"突破股票扫描结果")
        print(f"="*60)
        print(f"扫描完成时间: {scan_result.scan_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"扫描股票总数: {scan_result.total_scanned}")
        print(f"符合条件股票: {scan_result.hit_count}")
        
        # 计算信号强度分布
        strong_signals = len([item for item in scan_result.result_items if item.signal_strength >= 0.8])
        medium_signals = len([item for item in scan_result.result_items if 0.6 <= item.signal_strength < 0.8])
        weak_signals = len([item for item in scan_result.result_items if 0.4 <= item.signal_strength < 0.6])
        
        print(f"  - 强信号(≥0.8): {strong_signals}只")
        print(f"  - 中等信号(0.6-0.8): {medium_signals}只")
        print(f"  - 弱信号(0.4-0.6): {weak_signals}只")
        
        if scan_result.hit_count == 0:
            print("\n未找到符合条件的股票")
            return
        
        print(f"\n符合条件的股票列表:")
        print(f"{'序号':<4}\t{'股票代码':<10}\t{'股票名称':<12}\t{'信号强度':<8}\t{'突破日期':<12}\t{'突破价格':<8}\t{'突破幅度%':<10}\t{'建议':<20}")
        print("-" * 120)
        
        for i, item in enumerate(scan_result.result_items, 1):
            # 获取突破信息
            breakout_date = "N/A"
            breakout_price = 0.0
            breakout_pct = 0.0
            
            breakout = item.breakout
            if breakout.get('is_breakout') and breakout.get('breakout_details'):
                details = breakout['breakout_details'][0]  # 显示第一个突破日
                breakout_date = details['date']
                breakout_price = details['close_price']
                breakout_pct = details['breakout_pct']
            
            print(f"{i:<4}\t{item.stock_info.symbol:<10}\t{item.stock_info.name:<12}\t"
                  f"{item.signal_strength:<8.2f}\t{breakout_date:<12}\t{breakout_price:<8.2f}\t"
                  f"{breakout_pct:<10.2f}\t{item.recommendation:<20}")
    
    def _save_results(self, scan_result: Any, output_file: str) -> None:
        """保存结果到文件"""
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(scan_result.to_dict(), f, ensure_ascii=False, indent=2)
            
            self.logger.info(f"扫描结果已保存到: {output_file}")
            
        except Exception as e:
            self.logger.error(f"保存结果失败: {str(e)}")
    
    def _generate_auto_output_path(self) -> str:
        """生成自动输出路径"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        return f"breakout_scan_{timestamp}.json"
    
    def execute(self, 
                source: Optional[str] = None,
                market: Optional[str] = None,
                refresh_data: bool = True,
                force_refresh_days: Optional[int] = None,
                output_file: Optional[str] = None,
                scan_scope: str = 'watchlist',
                consolidation_days: int = 20,
                max_range_pct: float = 10.0,
                breakout_days: int = 5,
                min_volume_ratio: float = 1.2,
                min_signal_strength: float = 0.4) -> ScanResult:
        """
        执行突破股票扫描
        
        Args:
            source: 数据源
            market: 市场代码
            refresh_data: 是否刷新数据
            force_refresh_days: 强制刷新天数
            output_file: 输出文件路径
            scan_scope: 扫描范围
            consolidation_days: 横盘整理检测天数
            max_range_pct: 横盘期间最大振幅百分比
            breakout_days: 突破检测天数
            min_volume_ratio: 突破时最小成交量倍数
            min_signal_strength: 最小信号强度
            
        Returns:
            ScanResult: 扫描结果
        """
        return super().execute(
            source=source,
            market=market,
            refresh_data=refresh_data,
            force_refresh_days=force_refresh_days,
            output_file=output_file,
            scan_scope=scan_scope,
            consolidation_days=consolidation_days,
            max_range_pct=max_range_pct,
            breakout_days=breakout_days,
            min_volume_ratio=min_volume_ratio,
            min_signal_strength=min_signal_strength
        )


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='突破股票扫描')
    parser.add_argument('--source', type=str, help='数据源')
    parser.add_argument('--market', type=str, help='市场代码')
    parser.add_argument('--no-refresh', action='store_true', help='不刷新数据')
    parser.add_argument('--force-refresh-days', type=int, help='强制刷新天数')
    parser.add_argument('--output', type=str, help='输出文件路径')
    parser.add_argument('--scan-scope', type=str, default='watchlist', 
                       choices=['watchlist', 'market', 'all'], help='扫描范围')
    parser.add_argument('--consolidation-days', type=int, default=20, help='横盘整理检测天数')
    parser.add_argument('--max-range-pct', type=float, default=10.0, help='横盘期间最大振幅百分比')
    parser.add_argument('--breakout-days', type=int, default=5, help='突破检测天数')
    parser.add_argument('--min-volume-ratio', type=float, default=1.2, help='突破时最小成交量倍数')
    parser.add_argument('--min-signal-strength', type=float, default=0.4, help='最小信号强度')
    parser.add_argument('--verbose', '-v', action='store_true', help='详细输出')
    
    args = parser.parse_args()
    
    # 设置日志级别
    if args.verbose:
        logging.basicConfig(level=logging.DEBUG)
    else:
        logging.basicConfig(level=logging.INFO)
    
    # 创建扫描命令
    scan_command = BreakoutScanCommand()
    
    try:
        # 执行扫描
        result = scan_command.execute(
            source=args.source,
            market=args.market,
            refresh_data=not args.no_refresh,
            force_refresh_days=args.force_refresh_days,
            output_file=args.output,
            scan_scope=args.scan_scope,
            consolidation_days=args.consolidation_days,
            max_range_pct=args.max_range_pct,
            breakout_days=args.breakout_days,
            min_volume_ratio=args.min_volume_ratio,
            min_signal_strength=args.min_signal_strength
        )
        
        print(f"\n扫描完成，发现{result.hit_count}只突破股票")
        
    except Exception as e:
        print(f"扫描失败: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
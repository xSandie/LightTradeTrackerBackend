#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
两日涨停突破扫描命令

扫描最后一个交易日数据的首个涨停板识别，识别数据库中最新数据是否是涨停，
而同时前一天没涨停。用于识别涨停突破信号。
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
from indicators.two_day_gain import TwoDayGainIndicator
from models.scan_interface import ScanResult, StockInfo
from models.scan_result_factory import ScanResultFactory
from utils import format_utils
from config.settings import settings


class TwoDayGainScanResultItem:
    """两日涨停突破扫描结果项"""
    
    def __init__(self, stock_info: StockInfo, prev_day_gain_pct: float,
                 curr_day_gain_pct: float, prev_close: float, curr_close: float,
                 prev_day_limit_threshold: float, curr_day_limit_threshold: float,
                 prev_date: str, curr_date: str, recommendation: str,
                 signal_strength: float, statistics: Dict[str, Any]):
        self.stock_info = stock_info
        self.prev_day_gain_pct = prev_day_gain_pct
        self.curr_day_gain_pct = curr_day_gain_pct
        self.prev_close = prev_close
        self.curr_close = curr_close
        self.prev_day_limit_threshold = prev_day_limit_threshold
        self.curr_day_limit_threshold = curr_day_limit_threshold
        self.prev_date = prev_date
        self.curr_date = curr_date
        self.recommendation = recommendation
        self.signal_strength = signal_strength
        self.statistics = statistics
    
    def get_signal_count(self) -> int:
        """获取信号数量"""
        return 1  # 每个符合条件的股票算作1个信号
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        # 构造信号名称
        signal_name = "两日涨停突破"
        
        # 构造基础字典 (包含原有字段以保持兼容)
        base_dict = {
            # --- 标准统一字段 ---
            'symbol': self.stock_info.symbol,
            'name': self.stock_info.name,
            'market': self.stock_info.market,
            'stock_name': self.stock_info.name,
            'price': self.curr_close,
            'signal_date': self.curr_date,
            'signal_type': 'BUY',  # 这是一个看多信号
            'signal_name': signal_name,
            
            # --- 原有特有字段 (保持兼容) ---
            'prev_day_gain_pct': self.prev_day_gain_pct,
            'curr_day_gain_pct': self.curr_day_gain_pct,
            'prev_close': self.prev_close,
            'curr_close': self.curr_close,
            'prev_day_limit_threshold': self.prev_day_limit_threshold,
            'curr_day_limit_threshold': self.curr_day_limit_threshold,
            'prev_date': self.prev_date,
            'curr_date': self.curr_date,
            'recommendation': self.recommendation,
            'signal_strength': self.signal_strength,
            'statistics': self.statistics
        }
        
        # --- 详细数据字段 ---
        base_dict['details'] = {
            'prev_day_gain_pct': self.prev_day_gain_pct,
            'curr_day_gain_pct': self.curr_day_gain_pct,
            'prev_close': self.prev_close,
            'curr_close': self.curr_close,
            'prev_day_limit_threshold': self.prev_day_limit_threshold,
            'curr_day_limit_threshold': self.curr_day_limit_threshold,
            'prev_date': self.prev_date,
            'curr_date': self.curr_date,
            'recommendation': self.recommendation,
            'signal_strength': self.signal_strength,
            'statistics': self.statistics
        }
        
        return base_dict


class TwoDayGainScanParameters:
    """两日涨停突破扫描参数"""
    
    def __init__(self, prev_day_limit_threshold: float = 9.5,
                 curr_day_limit_threshold: float = 9.5,
                 source: Optional[str] = None, market: Optional[str] = None,
                 refresh_data: bool = True, scan_scope: str = 'watchlist'):
        self.prev_day_limit_threshold = prev_day_limit_threshold
        self.curr_day_limit_threshold = curr_day_limit_threshold
        # self.source = source
        self.market = market
        self.refresh_data = refresh_data
        self.scan_scope = scan_scope
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'prev_day_limit_threshold': self.prev_day_limit_threshold,
            'curr_day_limit_threshold': self.curr_day_limit_threshold,
            # 'source': self.source,
            'market': self.market,
            'refresh_data': self.refresh_data,
            'scan_scope': self.scan_scope
        }


class TwoDayGainScanCommand(BaseScanCommand):
    """两日涨停突破扫描命令类"""
    
    def _setup_indicators(self) -> None:
        """设置两日涨停突破技术指标实例"""
        self.indicator = TwoDayGainIndicator()
    
    def _get_scan_parameters(self, **kwargs) -> Dict[str, Any]:
        """获取扫描参数"""
        return TwoDayGainScanParameters(
            prev_day_limit_threshold=kwargs.get('prev_day_limit_threshold', 9.5),
            curr_day_limit_threshold=kwargs.get('curr_day_limit_threshold', 9.5),
            # source=kwargs.get('source'),
            market=kwargs.get('market'),
            refresh_data=kwargs.get('refresh_data'),
            scan_scope=kwargs.get('scan_scope', 'watchlist')
        )
    
    def _scan_single_stock(self, stock: Dict[str, Any], data: pd.DataFrame, **kwargs) -> Any:
        """扫描单只股票的逻辑"""
        # 获取扫描参数对象
        scan_params = self._get_scan_parameters(**kwargs)
        
        try:
            result = self.indicator.analyze_stock(
                stock['symbol'], 
                stock['market'],
                data,  # 直接传递数据
                prev_day_limit_threshold=scan_params.prev_day_limit_threshold,
                curr_day_limit_threshold=scan_params.curr_day_limit_threshold
            )
            
            # 检查是否满足条件
            if not result.get('data_sufficient', False):
                return None
            
            if not result.get('signal', False):
                return None
            
            # 符合条件，创建结果项
            return TwoDayGainScanResultItem(
                stock_info=StockInfo(
                    symbol=stock['symbol'],
                    market=stock['market'],
                    name=stock.get('name', '')
                ),
                prev_day_gain_pct=result['prev_day_gain_pct'],
                curr_day_gain_pct=result['curr_day_gain_pct'],
                prev_close=result['prev_close'],
                curr_close=result['curr_close'],
                prev_day_limit_threshold=result['prev_day_limit_threshold'],
                curr_day_limit_threshold=result['curr_day_limit_threshold'],
                prev_date=result['prev_date'],
                curr_date=result['curr_date'],
                recommendation=result.get('recommendation', ''),
                signal_strength=result.get('signal_strength', 0.0),
                statistics=result.get('statistics', {})
            )
            
        except Exception as e:
            self.logger.error(f"分析股票 {stock['symbol']} 失败: {str(e)}")
            return None
    
    def _scan_stocks(self, stocks: List[Dict[str, Any]], **kwargs) -> List[Any]:
        """执行具体的股票扫描逻辑（保留向后兼容）"""
        # 获取扫描参数对象
        scan_params = self._get_scan_parameters(**kwargs)
        prev_day_limit_threshold = scan_params.prev_day_limit_threshold
        curr_day_limit_threshold = scan_params.curr_day_limit_threshold
        
        qualified_stocks = []
        total_stocks = len(stocks)
        
        print(f"\n3. 开始扫描两日涨停突破的股票...")
        print(f"扫描参数: 前一日涨停阈值{prev_day_limit_threshold}%, 当前日涨停阈值{curr_day_limit_threshold}%")
        
        for i, stock in enumerate(stocks, 1):
            print(f"  [{i}/{total_stocks}] 分析 {stock['symbol']} ({stock['market']}) {stock['name']}...", end="")
            
            try:
                # 获取股票数据
                data = self._get_stock_data(
                    stock['symbol'], 
                    stock['market'],
                    force_update=scan_params.refresh_data
                )
                
                if data.empty:
                    print(f"\n    - 数据为空，跳过")
                    continue
                
                result = self.indicator.analyze_stock(
                    stock['symbol'], 
                    stock['market'],
                    data,  # 直接传递数据
                    prev_day_limit_threshold=prev_day_limit_threshold,
                    curr_day_limit_threshold=curr_day_limit_threshold
                )
                
                # 检查是否满足条件
                if not result.get('data_sufficient', False):
                    reason = result.get('reason', '数据不足')
                    print(f"\n    - {reason}")
                    continue
                
                if not result.get('signal', False):
                    prev_gain = result.get('prev_day_gain_pct', 0)
                    curr_gain = result.get('curr_day_gain_pct', 0)
                    print(f"\n    - 不符合条件(前一日:{prev_gain:.2f}%, 当前日:{curr_gain:.2f}%)")
                    continue
                
                # 符合条件
                qualified_stock = {
                    'symbol': stock['symbol'],
                    'market': stock['market'],
                    'name': stock['name'],
                    # 'source': stock['source'],
                    'prev_day_gain_pct': result['prev_day_gain_pct'],
                    'curr_day_gain_pct': result['curr_day_gain_pct'],
                    'prev_close': result['prev_close'],
                    'curr_close': result['curr_close'],
                    'prev_day_limit_threshold': result['prev_day_limit_threshold'],
                    'curr_day_limit_threshold': result['curr_day_limit_threshold'],
                    'prev_date': result['prev_date'],
                    'curr_date': result['curr_date'],
                    'recommendation': result.get('recommendation', ''),
                    'signal_strength': result.get('signal_strength', 0.0),
                    'statistics': result.get('statistics', {})
                }
                qualified_stocks.append(qualified_stock)
                print(f"\n    ✓ 符合条件 (前一日:{result['prev_day_gain_pct']:.2f}%, 当前日:{result['curr_day_gain_pct']:.2f}%)")
                
            except Exception as e:
                print(f"\n    - 分析失败: {str(e)}")
                continue
        
        # 按当前日涨幅从高到低排序
        qualified_stocks.sort(key=lambda x: x['curr_day_gain_pct'], reverse=True)
        
        return qualified_stocks
    
    def _create_scan_result(self, scan_items: List[Any], 
                           total_scanned: int, 
                           scan_parameters: Any) -> Any:
        """创建扫描结果对象"""
        # scan_items中已经是TwoDayGainScanResultItem对象，直接使用
        result_items = scan_items
        
        # 使用工厂方法创建结果
        return ScanResult(
             result_items=result_items,
             total_scanned=total_scanned,
             scan_time=datetime.now(),
             scan_parameters=scan_parameters.to_dict() if hasattr(scan_parameters, 'to_dict') else scan_parameters,
             scan_type='two_day_gain'
         )
    
    def _print_results(self, scan_result: Any) -> None:
        """打印扫描结果"""
        print(f"\n" + "="*60)
        print(f"两日涨停突破扫描结果")
        print(f"="*60)
        print(f"扫描完成时间: {scan_result.scan_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"扫描股票总数: {scan_result.total_scanned}")
        print(f"符合条件股票: {scan_result.hit_count}")
        
        if scan_result.hit_count == 0:
            print("\n未找到符合条件的股票")
            return
        
        print(f"\n符合条件的股票列表:")
        print(f"{'序号':<4}\t{'股票代码':<10}\t{'股票名称':<12}\t{'前一日涨幅':<10}\t{'当前日涨幅':<10}\t{'建议':<20}")
        print("-" * 100)
        
        for i, item in enumerate(scan_result.result_items, 1):
             print(f"{i:<4}\t{item.stock_info.symbol:<10}\t{item.stock_info.name:<12}\t"
                   f"{item.prev_day_gain_pct:<10.2f}%\t{item.curr_day_gain_pct:<10.2f}%\t"
                   f"{item.recommendation:<20}")
    
    def _save_results(self, scan_result: Any, output_file: str) -> None:
        """保存扫描结果到文件"""
        try:
            # 确保输出目录存在
            output_dir = os.path.dirname(output_file)
            if output_dir:  # 只有当目录路径不为空时才创建
                os.makedirs(output_dir, exist_ok=True)
            
            # 转换为可序列化的格式
            result_dict = {
                'scan_type': scan_result.scan_type,
                'scan_time': scan_result.scan_time.isoformat(),
                'total_scanned': scan_result.total_scanned,
                'hit_count': scan_result.hit_count,
                'scan_parameters': scan_result.scan_parameters,
                'result_items': [item.to_dict() for item in scan_result.result_items]
            }
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(result_dict, f, ensure_ascii=False, indent=2)
            
            print(f"\n结果已保存到: {output_file}")
            
        except Exception as e:
            self.logger.error(f"保存结果失败: {str(e)}")
            print(f"保存结果失败: {str(e)}")
    
    def _generate_auto_output_path(self) -> str:
        """生成自动输出文件路径"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"two_day_gain_scan_results_{timestamp}.json"
        # 使用config中的路径设置
        return settings.get_export_path(filename)
    
    def _get_csv_headers(self) -> List[str]:
        """获取CSV文件的列标题
        
        Returns:
            List[str]: CSV列标题列表
        """
        return [
            '股票代码', '市场', '股票名称', '前一日涨幅(%)', '当前日涨幅(%)',
            '前一日收盘价', '当前日收盘价', '前一日涨停阈值(%)', '当前日涨停阈值(%)',
            '前一日日期', '当前日日期', '建议', '信号强度', '统计信息'
        ]
    
    def _format_csv_row(self, result_item: Any) -> List[Any]:
        """将结果项格式化为CSV行数据
        
        Args:
            result_item: TwoDayGainScanResultItem实例
            
        Returns:
            List[Any]: CSV行数据列表
        """
        # 处理统计信息，将字典转换为字符串
        statistics_str = ''
        if hasattr(result_item, 'statistics') and result_item.statistics:
            stats_parts = []
            for key, value in result_item.statistics.items():
                if isinstance(value, (int, float)):
                    stats_parts.append(f"{key}:{value:.2f}" if isinstance(value, float) else f"{key}:{value}")
                else:
                    stats_parts.append(f"{key}:{value}")
            statistics_str = '; '.join(stats_parts)
        
        return [
            result_item.stock_info.symbol,
            result_item.stock_info.market,
            result_item.stock_info.name,
            f"{result_item.prev_day_gain_pct:.2f}",
            f"{result_item.curr_day_gain_pct:.2f}",
            f"{result_item.prev_close:.2f}",
            f"{result_item.curr_close:.2f}",
            f"{result_item.prev_day_limit_threshold:.1f}",
            f"{result_item.curr_day_limit_threshold:.1f}",
            result_item.prev_date,
            result_item.curr_date,
            result_item.recommendation,
            f"{result_item.signal_strength:.2f}",
            statistics_str
        ]
       
    def execute(self, 
                source: Optional[str] = None,
                market: Optional[str] = None,
                refresh_data: bool = True,
                force_refresh_days: Optional[int] = None,
                output_file: Optional[str] = None,
                scan_scope: str = 'watchlist',
                slow_refresh: bool = False,
                output_csv: bool = True,
                prev_day_limit_threshold: float = 9.5,
                curr_day_limit_threshold: float = 9.5) -> ScanResult:
        """
        执行两日涨停突破扫描
        
        Args:
            scan_scope: 自选股来源过滤
            market: 市场过滤
            refresh_data: 是否刷新数据
            force_refresh_days: 强制刷新指定天数范围内的数据
                              - None: 默认增量刷新
                              - 0: 强制刷新所有历史数据
                              - >0: 强制刷新最近N天的数据（用于解决盘中数据不准确问题）
            output_file: 输出文件路径
            scan_scope: 扫描范围 ('watchlist'=自选股票, 'all'=全局股票)
            slow_refresh: 是否启用慢刷新模式（默认False），启用后会在每次请求前延迟10秒
            output_csv: 是否同时输出CSV格式文件（默认True）
            prev_day_limit_threshold: 前一日涨停阈值，默认9.5%
            curr_day_limit_threshold: 当前日涨停阈值，默认9.5%
            
        Returns:
            ScanResult: 扫描结果
        """
        print(f"开始扫描两日涨停突破的股票...")
        print(f"扫描参数: 前一日涨停阈值{prev_day_limit_threshold}%, 当前日涨停阈值{curr_day_limit_threshold}%")
        
        # 调用基类的execute方法
        return super().execute(
            # source=source,
            market=market,
            refresh_data=refresh_data,
            force_refresh_days=force_refresh_days,
            output_file=output_file,
            scan_scope=scan_scope,
            slow_refresh=slow_refresh,
            output_csv=output_csv,
            prev_day_limit_threshold=prev_day_limit_threshold,
            curr_day_limit_threshold=curr_day_limit_threshold
        )


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(
        description="两日涨停突破扫描 - 识别最后一个交易日为首个涨停板的股票",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  python scan_two_day_gain.py                    # 使用默认参数扫描
  python scan_two_day_gain.py --curr-threshold 9.8  # 设置当前日涨停阈值
  python scan_two_day_gain.py --prev-threshold 8.0   # 设置前一日涨停阈值
  python scan_two_day_gain.py --output results.csv   # 指定输出文件
        """
    )
    
    parser.add_argument(
        "--curr-threshold", 
        type=float, 
        default=9.5,
        help="当前日涨停阈值百分比 (默认: 9.5)"
    )
    
    parser.add_argument(
        "--prev-threshold", 
        type=float, 
        default=9.5,
        help="前一日涨停阈值百分比 (默认: 9.5)"
    )
    
    parser.add_argument(
        "--source", 
        type=str,
        help="数据源 (yfinance, akshare)"
    )
    
    parser.add_argument(
        "--market", 
        type=str, 
        default=None,
        help="市场类型 (cn, us, hk) (默认: 所有市场)"
    )
    
    parser.add_argument(
        "--output", 
        type=str,
        help="输出文件路径"
    )
    
    parser.add_argument(
        "--no-refresh", 
        action="store_true",
        help="不刷新数据，使用现有数据"
    )
    
    parser.add_argument(
        "--scan-scope", 
        type=str, 
        default="watchlist",
        choices=["watchlist", "all"],
        help="扫描范围 (watchlist, all) (默认: watchlist)"
    )
    
    parser.add_argument(
        "--output-csv", 
        action="store_true",
        default=True,
        help="同时输出CSV格式文件 (默认: True)"
    )
    
    parser.add_argument(
        "--no-csv", 
        action="store_true",
        help="不输出CSV格式文件"
    )
    
    parser.add_argument(
        "--force-refresh-days", 
        type=int,
        help="强制刷新指定天数范围内的数据 (None=增量刷新, 0=全部刷新, >0=最近N天)"
    )
    
    parser.add_argument(
        "--slow-refresh", 
        action="store_true",
        help="启用慢刷新模式，每次请求前延迟10秒"
    )
    
    args = parser.parse_args()
    
    # 创建扫描命令并运行
    scan_command = TwoDayGainScanCommand()
    
    try:
        # 处理CSV输出参数
        output_csv = args.output_csv and not args.no_csv
        
        result = scan_command.execute(
            curr_day_limit_threshold=args.curr_threshold,
            prev_day_limit_threshold=args.prev_threshold,
            # source=args.source,
            market=args.market,
            refresh_data=not args.no_refresh,
            force_refresh_days=args.force_refresh_days,
            output_file=args.output,
            scan_scope=args.scan_scope,
            slow_refresh=args.slow_refresh,
            output_csv=output_csv
        )
        
        if result and hasattr(result, 'result_items'):
            print(f"\n扫描完成，找到 {len(result.result_items)} 个符合条件的股票")
        else:
            print("\n扫描完成，未找到符合条件的股票")
            
    except Exception as e:
        print(f"扫描过程中发生错误: {e}")
        sys.exit(1)
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TD9信号扫描命令

扫描股票的TD9买卖信号，包括：
- TD9买入信号（9个连续下跌后的反转）
- TD9卖出信号（9个连续上涨后的反转）
"""

import os
import sys
import json
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import pandas as pd

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))


from cli.commands.scan.base_scan_command import BaseScanCommand
from indicators.td9_count import TD9Indicator
from models.scan_interface import ScanResult, StockInfo
from models.scan_result_factory import ScanResultFactory
from utils import format_utils
from config.settings import settings


class TD9ScanResultItem:
    """TD9扫描结果项"""
    
    def __init__(self, stock_info: StockInfo, signal_type: str, signal_date: str,
                 timeframe: str, count: int, price: float, 
                 signal_strength: str = 'normal'):
        self.stock_info = stock_info
        self.signal_type = signal_type  # 'buy' 或 'sell'
        self.signal_date = signal_date
        self.timeframe = timeframe  # 'daily', 'weekly', 'monthly'
        self.count = count  # TD9计数
        self.price = price  # 信号价格
        self.signal_strength = signal_strength  # 信号强度
    
    def get_signal_count(self) -> int:
        """获取信号数量"""
        return 1  # 每个TD9信号算作1个信号
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'symbol': self.stock_info.symbol,
            'market': self.stock_info.market,
            'name': self.stock_info.name,
            'display_name': self.stock_info.display_name,
            'signal_type': self.signal_type,
            'signal_date': self.signal_date,
            'timeframe': self.timeframe,
            'count': self.count,
            'price': self.price,
            'signal_strength': self.signal_strength
        }


class TD9ScanParameters:
    """TD9扫描参数"""
    
    def __init__(self, timeframes: List[str] = None, days_back: int = 30,
                 signal_types: List[str] = None, source: Optional[str] = None, 
                 market: Optional[str] = None, refresh_data: bool = True, 
                 scan_scope: str = 'watchlist'):
        self.timeframes = timeframes or ['daily', 'weekly', 'monthly']
        self.days_back = days_back
        self.signal_types = signal_types or ['buy', 'sell']
        self.source = source
        self.market = market
        self.refresh_data = refresh_data
        self.scan_scope = scan_scope
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'timeframes': self.timeframes,
            'days_back': self.days_back,
            'signal_types': self.signal_types,
            'source': self.source,
            'market': self.market,
            'refresh_data': self.refresh_data,
            'scan_scope': self.scan_scope
        }


class TD9ScanCommand(BaseScanCommand):
    """TD9信号扫描命令类"""
    
    def __init__(self):
        """初始化TD9扫描命令"""
        super().__init__()
        self.td9_indicator = None
    
    def _setup_indicators(self) -> None:
        """初始化TD9指标"""
        self.td9_indicator = TD9Indicator()
    
    def _get_scan_parameters(self, **kwargs) -> Dict[str, Any]:
        """获取扫描参数"""
        return TD9ScanParameters(
            timeframes=kwargs.get('timeframes', ['daily', 'weekly', 'monthly']),
            days_back=kwargs.get('days_back', 30),
            signal_types=kwargs.get('signal_types', ['buy', 'sell']),
            source=kwargs.get('source'),
            market=kwargs.get('market'),
            refresh_data=kwargs.get('refresh_data', True),
            scan_scope=kwargs.get('scan_scope', 'watchlist')
        )
    
    def _scan_stocks(self, stocks: List[Dict[str, Any]], **kwargs) -> List[Any]:
        """扫描股票TD9信号
        
        Args:
            stocks: 股票列表
            **kwargs: 扫描参数
            
        Returns:
            List[TD9ScanResultItem]: TD9扫描结果项列表
        """
        scan_results = []
        total = len(stocks)
        
        # 获取扫描参数
        timeframes = kwargs.get('timeframes', ['daily', 'weekly', 'monthly'])
        signal_types = kwargs.get('signal_types', ['buy', 'sell'])
        days_back = kwargs.get('days_back', 30)
        
        # 计算日期范围
        end_date = datetime.now().strftime('%Y-%m-%d')
        start_date = (datetime.now() - timedelta(days=days_back)).strftime('%Y-%m-%d')
        
        for i, stock in enumerate(stocks, 1):
            symbol = stock['symbol']
            market = stock['market']
            name = stock.get('name', '')
            
            try:
                print(f"  [{i}/{total}] 分析 {symbol} ({market}) {name}...")
                
                # 获取股票数据
                stock_data = self.stock_repo.get_ohlcv_dataframe(
                    symbol=symbol,
                    market=market,
                    start_date=start_date,
                    end_date=end_date
                )
                
                if stock_data.empty or len(stock_data) < 13:
                    print(f"    - 数据不足，跳过")
                    continue
                
                # 重置索引，将date从索引转为普通列
                stock_data = stock_data.reset_index()
                
                # 运行TD9算法
                result = self.td9_indicator.calculate(
                    data=stock_data,
                    timeframes=timeframes
                )
                
                signals = result.get('signals', {})
                
                # 创建StockInfo对象
                stock_info = StockInfo(
                    symbol=symbol,
                    market=market,
                    name=name,
                    display_name=format_utils.format_stock_display_name(symbol, market, name)
                )
                
                # 处理每个时间周期的信号
                for timeframe in timeframes:
                    if timeframe not in signals:
                        continue
                        
                    timeframe_signals = signals[timeframe]
                    
                    # 处理买入信号
                    if 'buy' in signal_types and 'buy_signals' in timeframe_signals:
                        for signal in timeframe_signals['buy_signals']:
                            if self._is_signal_in_range(signal, start_date, end_date):
                                scan_results.append(TD9ScanResultItem(
                                    stock_info=stock_info,
                                    signal_type='buy',
                                    signal_date=signal.get('date', ''),
                                    timeframe=timeframe,
                                    count=signal.get('count', 0),
                                    price=signal.get('price', 0.0),
                                    signal_strength=signal.get('strength', 'normal')
                                ))
                    
                    # 处理卖出信号
                    if 'sell' in signal_types and 'sell_signals' in timeframe_signals:
                        for signal in timeframe_signals['sell_signals']:
                            if self._is_signal_in_range(signal, start_date, end_date):
                                scan_results.append(TD9ScanResultItem(
                                    stock_info=stock_info,
                                    signal_type='sell',
                                    signal_date=signal.get('date', ''),
                                    timeframe=timeframe,
                                    count=signal.get('count', 0),
                                    price=signal.get('price', 0.0),
                                    signal_strength=signal.get('strength', 'normal')
                                ))
                
                if any(item.stock_info.symbol == symbol for item in scan_results[-10:]):
                    print(f"    ✓ 发现TD9信号")
                else:
                    print(f"    - 未发现最近TD9信号")
                    
            except Exception as e:
                print(f"    ✗ 分析失败: {str(e)}")
                continue
        
        return scan_results
    
    def _is_signal_in_range(self, signal: Dict[str, Any], start_date: str, end_date: str) -> bool:
        """检查信号是否在指定日期范围内"""
        signal_date = signal.get('date', '')
        return start_date <= signal_date <= end_date
    
    def _create_scan_result(self, scan_items: List[Any], 
                           total_scanned: int, 
                           scan_parameters: Any) -> Any:
        """创建TD9扫描结果
        
        Args:
            scan_items: TD9扫描结果项列表
            total_scanned: 总扫描股票数
            scan_parameters: 扫描参数
            
        Returns:
            ScanResult: TD9扫描结果对象
        """
        return ScanResultFactory.create_td9_result(
             result_items=scan_items,
             total_scanned=total_scanned,
             scan_time=datetime.now(),
             scan_parameters=scan_parameters.to_dict() if hasattr(scan_parameters, 'to_dict') else scan_parameters
         )
    
    def _print_results(self, scan_result: Any) -> None:
        """打印TD9扫描结果"""
        result_dict = scan_result.to_dict() if hasattr(scan_result, 'to_dict') else scan_result
        
        stocks_with_signals = result_dict.get('stocks_with_signals', [])
        total_scanned = result_dict.get('total_scanned', 0)
        scan_time = result_dict.get('scan_time')
        scan_parameters = result_dict.get('scan_parameters', {})
        timeframes = scan_parameters.get('timeframes', [])
        
        print(f"\n" + "="*60)
        print(f"TD9信号扫描结果")
        print(f"="*60)
        
        # 处理scan_time可能是字符串或datetime对象的情况
        if isinstance(scan_time, str):
            print(f"扫描时间: {scan_time}")
        else:
            print(f"扫描时间: {scan_time.strftime('%Y-%m-%d %H:%M:%S')}")
        
        print(f"时间周期: {', '.join(timeframes)}")
        print(f"总扫描股票: {total_scanned} 只")
        print(f"发现TD9信号: {len(stocks_with_signals)} 只")
        print(f"命中率: {len(stocks_with_signals)/total_scanned*100:.1f}%" if total_scanned > 0 else "命中率: 0%")
        
        if stocks_with_signals:
            print(f"\n发现TD9信号的股票:")
            print(f"{'-'*100}")
            print(f"{'序号':<4} {'股票':<20} {'信号类型':<10} {'时间周期':<10} {'信号日期':<12} {'价格':<10}")
            print(f"{'-'*100}")
            
            for i, item in enumerate(stocks_with_signals, 1):
                item_dict = item.to_dict() if hasattr(item, 'to_dict') else item
                print(f"{i:<4} {item_dict['display_name']:<20} {item_dict['signal_type']:<10} {item_dict['timeframe']:<10} {item_dict['signal_date']:<12} {item_dict['price']:<10.2f}")
        else:
            print(f"\n未发现任何TD9信号股票")
    
    def _save_results(self, scan_result: Any, output_file: str) -> None:
        """保存TD9扫描结果到文件"""
        result_dict = scan_result.to_dict() if hasattr(scan_result, 'to_dict') else scan_result
        
        # 确保输出目录存在
        output_dir = os.path.dirname(output_file)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
        
        # 转换datetime对象为字符串以便JSON序列化
        result_copy = result_dict.copy()
        if 'scan_time' in result_copy and hasattr(result_copy['scan_time'], 'strftime'):
            result_copy['scan_time'] = result_copy['scan_time'].strftime('%Y-%m-%d %H:%M:%S')
        
        # 转换结果项为字典格式
        if 'stocks_with_signals' in result_copy:
            result_copy['stocks_with_signals'] = [
                item.to_dict() if hasattr(item, 'to_dict') else item 
                for item in result_copy['stocks_with_signals']
            ]
        
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(result_copy, f, ensure_ascii=False, indent=2)
            print(f"\n结果已保存到: {output_file}")
        except Exception as e:
            self.logger.error(f"保存结果文件失败: {str(e)}")
    
    def _generate_auto_output_path(self) -> str:
        """生成自动输出文件路径"""
        timestamp = datetime.now().strftime(settings.export.filename_timestamp_format)
        output_dir = settings.get_export_path()
        os.makedirs(output_dir, exist_ok=True)
        return str(output_dir / f"td9_scan_results_{timestamp}.json")
    
    def _get_csv_headers(self) -> List[str]:
        """获取CSV文件的列标题
        
        Returns:
            List[str]: CSV列标题列表
        """
        return [
            '股票代码', '市场', '股票名称', '信号类型', '信号日期',
            '时间周期', '计数', '价格', '信号强度'
        ]
    
    def _format_csv_row(self, result_item: Any) -> List[Any]:
        """将结果项格式化为CSV行数据
        
        Args:
            result_item: TD9ScanResultItem实例
            
        Returns:
            List[Any]: CSV行数据列表
        """
        return [
            result_item.stock_info.symbol,
            result_item.stock_info.market,
            result_item.stock_info.name,
            result_item.signal_type,
            result_item.signal_date,
            result_item.timeframe,
            result_item.count,
            f"{result_item.price:.2f}" if result_item.price else '',
            result_item.signal_strength
        ]
            
    def execute(self, 
                source: Optional[str] = None,
                market: Optional[str] = None,
                refresh_data: bool = True,
                force_refresh_days: Optional[int] = None,
                output_file: Optional[str] = None,
                scan_scope: str = 'watchlist',
                timeframes: List[str] = None,
                signal_types: List[str] = None,
                days_back: int = 30) -> ScanResult:
        """
        执行TD9信号扫描
        
        Args:
            source: 自选股来源过滤
            market: 市场过滤
            refresh_data: 是否刷新数据到最新
            force_refresh_days: 强制刷新指定天数范围内的数据
                              - None: 默认增量刷新
                              - 0: 强制刷新所有历史数据
                              - >0: 强制刷新最近N天的数据
            output_file: 输出文件路径
            scan_scope: 扫描范围 ('watchlist'=自选股票, 'all'=全局股票)
            timeframes: 时间周期列表，默认为['daily', 'weekly', 'monthly']
            signal_types: 信号类型列表，默认为['buy', 'sell']
            days_back: 扫描最近N天的信号，默认30天
            
        Returns:
            ScanResult: 扫描结果
        """
        # 设置默认值
        if timeframes is None:
            timeframes = ['daily', 'weekly', 'monthly']
        if signal_types is None:
            signal_types = ['buy', 'sell']
        
        # 调用基类的execute方法
        return super().execute(
            source=source,
            market=market,
            refresh_data=refresh_data,
            force_refresh_days=force_refresh_days,
            output_file=output_file,
            scan_scope=scan_scope,
            timeframes=timeframes,
            signal_types=signal_types,
            days_back=days_back
        )
    

    

    

    

    

    

    

    

    



def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='扫描自选股票TD9信号')
    parser.add_argument('--source', type=str, help='自选股来源过滤')
    parser.add_argument('--market', type=str, help='市场过滤 (us/hk/cn)')
    parser.add_argument('--no-refresh', action='store_true', help='不刷新数据')
    parser.add_argument('--force-refresh-days', type=int, help='强制刷新指定天数范围内的数据 (0=全部历史数据, >0=最近N天数据)')
    parser.add_argument('--output', type=str, help='输出文件名')
    parser.add_argument('--timeframes', nargs='+', default=['daily', 'weekly', 'monthly'], 
                       help='时间周期 (daily/weekly/monthly)')
    parser.add_argument('--signal-types', nargs='+', default=['buy', 'sell'], 
                       choices=['buy', 'sell'], help='信号类型')
    parser.add_argument('--scan-scope', choices=['watchlist', 'all'], default='watchlist',
                       help='扫描范围: watchlist=自选股票, all=全局股票 (默认: watchlist)')
    parser.add_argument('--days-back', type=int, default=30, help='扫描最近N天的信号')
    
    args = parser.parse_args()
    
    # 设置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    try:
        scanner = TD9ScanCommand()
        result = scanner.execute(
            source=args.source,
            market=args.market,
            refresh_data=not args.no_refresh,
            force_refresh_days=args.force_refresh_days,
            output_file=args.output,
            timeframes=args.timeframes,
            signal_types=args.signal_types,
            scan_scope=args.scan_scope,
            days_back=args.days_back
        )
        
        print(f"\n扫描完成!")
        
    except Exception as e:
        print(f"扫描失败: {str(e)}")
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())
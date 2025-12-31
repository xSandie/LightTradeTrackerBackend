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
        std_signal_type = 'BUY' if self.signal_type.lower() == 'buy' else 'SELL'
        signal_name = f"TD9 {self.signal_type.capitalize()}"
        
        base_dict = {
            # --- 标准统一字段 ---
            'symbol': self.stock_info.symbol,
            'name': self.stock_info.name,
            'market': self.stock_info.market,
            'stock_name': self.stock_info.name,
            'price': self.price,
            'signal_date': self.signal_date,
            'signal_type': std_signal_type,
            'signal_name': signal_name,
            
            # --- 原有特有字段 (保持兼容) ---
            'timeframe': self.timeframe,
            'count': self.count,
            'signal_strength': self.signal_strength
        }
        
        # --- 详细数据字段 ---
        base_dict['details'] = {
            'original_signal_type': self.signal_type,
            'timeframe': self.timeframe,
            'count': self.count,
            'signal_strength': self.signal_strength
        }
        
        return base_dict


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
        # 注意：父类的__init__会调用_setup_indicators，所以必须先初始化td9_indicator为None
        self.td9_indicator = None
        super().__init__()
    
    def _setup_indicators(self) -> None:
        """初始化TD9指标"""
        try:
            self.td9_indicator = TD9Indicator()
        except Exception as e:
            self.logger.error(f"初始化TD9指标失败: {str(e)}")
            raise
    
    def _get_scan_parameters(self, **kwargs) -> TD9ScanParameters:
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
    
    def _scan_single_stock(self, stock: Dict[str, Any], data: pd.DataFrame, **kwargs) -> List[TD9ScanResultItem]:
        """扫描单只股票的TD9信号
        
        Args:
            stock: 股票信息字典
            data: 股票数据DataFrame
            **kwargs: 扫描参数
            
        Returns:
            List[TD9ScanResultItem]: 扫描结果项列表，如果不符合条件返回空列表
        """
        # 获取扫描参数
        timeframes = kwargs.get('timeframes', ['daily', 'weekly', 'monthly'])
        signal_types = kwargs.get('signal_types', ['buy', 'sell'])
        days_back = kwargs.get('days_back', 30)
        
        # 计算日期范围
        end_date = datetime.now().strftime('%Y-%m-%d')
        start_date = (datetime.now() - timedelta(days=days_back)).strftime('%Y-%m-%d')
        
        symbol = stock['symbol']
        market = stock['market']
        name = stock.get('name', '')
        
        # 检查数据是否足够
        if data.empty or len(data) < 13:
            self.logger.debug(f"股票 {symbol} 数据不足，跳过")
            return []
        
        # 重置索引，将date从索引转为普通列
        stock_data = data.reset_index()
        
        # 运行TD9算法
        try:
            result = self.td9_indicator.analyze_stock(
                symbol=symbol,
                market=market,
                data=stock_data,  # 直接传入已获取的数据
                timeframes=timeframes,
                signal_types=signal_types,
                days_back=days_back
            )
        except Exception as e:
            self.logger.error(f"计算TD9信号失败: {symbol}, 错误: {str(e)}")
            return []
        
        signals = result.get('signals', {})
        
        # 创建StockInfo对象
        stock_info = StockInfo(
            symbol=symbol,
            market=market,
            name=self.td9_indicator.get_stock_display_name(symbol, market)
        )
        
        # 存储该股票的所有信号
        stock_signals = []
        
        # 处理每个时间周期的信号
        for timeframe in timeframes:
            if timeframe not in signals:
                continue
                
            timeframe_signals = signals[timeframe]
            
            # 处理买入信号
            if 'buy' in signal_types and 'buy_signals' in timeframe_signals:
                for signal in timeframe_signals['buy_signals']:
                    if self._is_signal_in_range(signal, start_date, end_date):
                        stock_signals.append(TD9ScanResultItem(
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
                        stock_signals.append(TD9ScanResultItem(
                            stock_info=stock_info,
                            signal_type='sell',
                            signal_date=signal.get('date', ''),
                            timeframe=timeframe,
                            count=signal.get('count', 0),
                            price=signal.get('price', 0.0),
                            signal_strength=signal.get('strength', 'normal')
                        ))
        
        # 返回所有信号（可能为空列表）
        return stock_signals
    
    def _scan_stocks(self, stocks: List[Dict[str, Any]], **kwargs) -> List[Any]:
        """扫描股票TD9信号（保留向后兼容）
        
        Args:
            stocks: 股票列表
            **kwargs: 扫描参数
            
        Returns:
            List[TD9ScanResultItem]: TD9扫描结果项列表
        """
        # 此方法保留为空实现，以保持向后兼容性
        # 实际扫描逻辑已移至 _scan_single_stock 方法
        return []
    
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
        # scan_items中已经是TD9ScanResultItem对象，直接使用
        result_items = scan_items
        
        # 直接创建ScanResult对象
        return ScanResult(
             result_items=result_items,
             total_scanned=total_scanned,
             scan_time=datetime.now(),
             scan_parameters=scan_parameters.to_dict() if hasattr(scan_parameters, 'to_dict') else scan_parameters,
             scan_type='td9'
         )
    
    def _print_results(self, scan_result: Any) -> None:
        """打印TD9扫描结果"""
        print(f"\n" + "="*60)
        print(f"TD9信号扫描结果")
        print(f"="*60)
        print(f"扫描完成时间: {scan_result.scan_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"扫描股票总数: {scan_result.total_scanned}")
        print(f"符合条件股票: {scan_result.hit_count}")
        print(f"命中率: {scan_result.hit_rate:.1f}%")
        
        # 获取时间周期参数
        timeframes = scan_result.scan_parameters.get('timeframes', [])
        if timeframes:
            print(f"时间周期: {', '.join(timeframes)}")
        
        if scan_result.hit_count == 0:
            print("\n未发现任何TD9信号股票")
            return
        
        print(f"\n发现TD9信号的股票:")
        print(f"{'-'*100}")
        print(f"{'序号':<4} {'股票':<20} {'信号类型':<10} {'时间周期':<10} {'信号日期':<12} {'价格':<10}")
        print(f"{'-'*100}")
        
        for i, item in enumerate(scan_result.result_items, 1):
            # 确保 item 是 TD9ScanResultItem 对象
            if hasattr(item, 'stock_info'):
                print(f"{i:<4} {item.stock_info.display_name:<20} {item.signal_type:<10} {item.timeframe:<10} {item.signal_date:<12} {item.price:<10.2f}")
            else:
                # 如果 item 不是预期的对象，打印可用信息
                self.logger.warning(f"扫描结果项格式不正确: {type(item)}")
                print(f"{i:<4} {'未知':<20} {'未知':<10} {'未知':<10} {'未知':<12} {'0.00':<10.2f}")

    
    def _save_results(self, scan_result: Any, output_file: str) -> None:
        """保存TD9扫描结果到文件"""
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
                slow_refresh: bool = False,
                output_csv: bool = True,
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
            slow_refresh=slow_refresh,
            output_csv=output_csv,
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

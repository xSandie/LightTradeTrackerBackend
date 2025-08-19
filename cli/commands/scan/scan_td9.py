#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
扫描自选股票TD9信号命令

扫描自选股票列表，检测最近1个月的日线、周线、月线TD9买入卖出信号。
"""

import os
import sys
import json
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any
import pandas as pd

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))


from config.database import DatabaseManager
from repositories.watchlist_repository import WatchlistRepository
from repositories.stock_repository import DailyStockRepository
from repositories.a_stock_market_repository import AStockMarketRepository
from services.stock_refresh_service import StockRefreshService
from indicators.td9_count import TD9Indicator
from utils.format_utils import format_stock_display_name
from models.scan_interface import ScanResult, ScanResultFactory, TD9ScanParameters


class TD9ScanCommand:
    """TD9信号扫描命令类"""
    
    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self.db_manager = DatabaseManager()
        self.watchlist_repo = WatchlistRepository(self.db_manager)
        self.stock_repo = DailyStockRepository(self.db_manager)
        self.a_stock_repo = AStockMarketRepository(self.db_manager)
        self.refresh_service = StockRefreshService(self.db_manager)
        self.td9_indicator = TD9Indicator()
        
    def execute(self, 
                source: str = None,
                market: str = None,
                refresh_data: bool = True,
                force_refresh: bool = False,
                output_file: str = None,
                timeframes: List[str] = ['daily', 'weekly', 'monthly'],
                signal_type: str = 'both',
                scan_scope: str = 'watchlist',
                start_date: str = None,
                end_date: str = None) -> ScanResult:
        """
        执行TD9信号扫描
        
        Args:
            source: 自选股来源过滤
            market: 市场过滤
            refresh_data: 是否刷新数据到最新
            force_refresh: 是否强制刷新（忽略数据检查）
            output_file: 输出文件路径
            timeframes: 时间周期列表
            signal_type: 信号类型 ('buy'=只买入, 'sell'=只卖出, 'both'=都扫描)
            scan_scope: 扫描范围 ('watchlist'=自选股票, 'all'=全局股票)
            start_date: 扫描开始日期 (格式: YYYY-MM-DD)，默认为30天前
            end_date: 扫描结束日期 (格式: YYYY-MM-DD)，默认为今天
            
        Returns:
            ScanResult: 扫描结果
        """
        # 设置默认日期范围
        if start_date is None:
            start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        if end_date is None:
            end_date = datetime.now().strftime('%Y-%m-%d')
            
        if scan_scope == 'all':
            print(f"开始扫描全局股票TD9信号（{start_date} 至 {end_date}）...")
        else:
            print(f"开始扫描自选股票TD9信号（{start_date} 至 {end_date}）...")
        
        # 1. 获取股票列表
        if scan_scope == 'all':
            print("\n1. 获取全局股票列表...")
            watchlist = self._get_all_stocks(market)
            print(f"找到 {len(watchlist)} 只全局股票")
        else:
            print("\n1. 获取自选股票列表...")
            watchlist = self._get_watchlist(source, market)
            print(f"找到 {len(watchlist)} 只自选股票")
        
        if not watchlist:
            scope_name = "全局股票" if scan_scope == 'all' else "自选股票"
            print(f"没有找到{scope_name}")
            return {'stocks_with_signals': [], 'total_scanned': 0, 'scan_time': datetime.now(), 'scan_scope': scan_scope}
        
        # 2. 刷新股票数据
        if refresh_data:
            print("\n2. 刷新股票数据到最新...")
            self._refresh_watchlist_data(watchlist, force_refresh)
        
        # 3. 扫描TD9信号
        print("\n3. 扫描TD9信号...")
        td9_results = self._scan_td9_signals(watchlist, timeframes, signal_type, start_date, end_date)
        
        # 4. 输出结果
        scan_result = ScanResultFactory.create_td9_result(
            result_items=td9_results,
            total_scanned=len(watchlist),
            scan_time=datetime.now(),
            scan_parameters={
                'source': source,
                'market': market,
                'timeframes': timeframes,
                'signal_type': signal_type,
                'scan_scope': scan_scope,
                'scan_period': f'{start_date} 至 {end_date}'
            }
        )
        
        # 为了保持向后兼容性，转换为字典用于打印和保存
        result_dict = scan_result.to_dict()
        self._print_results(result_dict)
        
        # 5. 保存到文件
        if output_file or True:  # 默认保存
            output_path = self._save_results(result_dict, output_file)
            print(f"\n结果已保存到: {output_path}")
        
        return scan_result
    
    def _get_watchlist(self, source: str = None, market: str = None) -> List[Dict[str, str]]:
        """获取自选股票列表"""
        try:
            watchlist_items = self.watchlist_repo.get_watchlist(
                source=source,
                market=market,
                is_active=True
            )
            
            # 转换为简单的字典列表
            stocks = []
            for item in watchlist_items:
                stocks.append({
                    'symbol': item.symbol,
                    'market': item.market,
                    'name': item.name or '',
                    'source': item.source
                })
            
            return stocks
            
        except Exception as e:
            self.logger.error(f"获取自选股票列表失败: {str(e)}")
            return []
    
    def _get_all_stocks(self, market: str = None) -> List[Dict[str, str]]:
        """获取全局股票列表"""
        try:
            # 获取A股市场所有股票
            a_stocks = self.a_stock_repo.get_all_stocks(is_active=True)
            
            # 转换为简单的字典列表
            stocks = []
            for stock in a_stocks:
                # 如果指定了市场过滤，只返回cn市场的股票
                if market and market != 'cn':
                    continue
                    
                stocks.append({
                    'symbol': stock.symbol,
                    'market': 'cn',  # A股市场固定为cn
                    'name': stock.name or '',
                    'source': 'a_stock_market'
                })
            
            return stocks
            
        except Exception as e:
            self.logger.error(f"获取全局股票列表失败: {str(e)}")
            return []
    
    def _refresh_watchlist_data(self, watchlist: List[Dict[str, str]], force_refresh: bool = False) -> None:
        """刷新自选股票数据"""
        total = len(watchlist)
        success_count = 0
        skipped_count = 0
        
        for i, stock in enumerate(watchlist, 1):
            symbol = stock['symbol']
            market = stock['market']
            name = stock.get('name', '')
            
            try:
                print(f"  [{i}/{total}] 检查 {symbol} ({market}) {name}...")
                
                # 如果不是强制刷新，先检查数据是否需要更新
                if not force_refresh:
                    if self._should_skip_refresh(symbol, market):
                        print(f"    ⏭ 跳过刷新 - 数据已是最新")
                        skipped_count += 1
                        continue
                
                print(f"    🔄 开始刷新数据...")
                
                # 增量刷新最近30天数据
                result = self.refresh_service.refresh_stock_data(
                    symbol=symbol,
                    market=market,
                    mode='incremental',
                    days_back=30
                )
                
                if result.get('success', False):
                    success_count += 1
                    print(f"    ✓ 成功刷新 {result.get('records_added', 0)} 条记录")
                else:
                    print(f"    ✗ 刷新失败: {result.get('error', '未知错误')}")
                    
            except Exception as e:
                print(f"    ✗ 刷新失败: {str(e)}")
                continue
        
        print(f"\n数据刷新完成: {success_count}/{total} 成功, {skipped_count}/{total} 跳过")
    
    def _should_skip_refresh(self, symbol: str, market: str) -> bool:
        """检查是否应该跳过数据刷新
        
        如果数据库中已有今天的数据或者本周五的数据（对于周末），则跳过刷新
        
        Args:
            symbol: 股票代码
            market: 市场
            
        Returns:
            bool: True表示应该跳过刷新，False表示需要刷新
        """
        try:
            from datetime import datetime, timedelta
            
            # 获取当前日期
            today = datetime.now().date()
            
            # 获取股票的最新数据日期
            latest_date = self.stock_repo.get_latest_date(symbol, market)
            
            if latest_date is None:
                # 没有数据，需要刷新
                return False
            
            # 如果最新数据就是今天，跳过刷新
            if latest_date >= today:
                return True
            
            # 检查是否是周末，如果是周末且有本周五的数据，也跳过刷新
            current_weekday = today.weekday()  # 0=Monday, 6=Sunday
            
            if current_weekday >= 5:  # 周六(5)或周日(6)
                # 计算本周五的日期
                days_since_friday = current_weekday - 4  # 4=Friday
                if current_weekday == 6:  # 如果是周日
                    days_since_friday = 2
                elif current_weekday == 5:  # 如果是周六
                    days_since_friday = 1
                
                friday_date = today - timedelta(days=days_since_friday)
                
                # 如果有本周五的数据，跳过刷新
                if latest_date >= friday_date:
                    return True
            
            # 其他情况需要刷新
            return False
            
        except Exception as e:
            self.logger.warning(f"检查数据状态失败 {symbol}:{market}: {str(e)}")
            # 出错时保守处理，进行刷新
            return False
    
    def _scan_td9_signals(self, watchlist: List[Dict[str, str]], timeframes: List[str], signal_type: str = 'both', start_date: str = None, end_date: str = None) -> List[Dict[str, Any]]:
        """
        扫描TD9信号
        
        Args:
            watchlist: 自选股票列表
            timeframes: 时间周期列表
            signal_type: 信号类型 ('buy'=只买入, 'sell'=只卖出, 'both'=都扫描)
            start_date: 扫描开始日期
            end_date: 扫描结束日期
        
        Returns:
            List[Dict[str, Any]]: 有信号的股票列表
        """
        stocks_with_signals = []
        total = len(watchlist)
        
        # 使用传入的日期范围
        if start_date is None:
            start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        if end_date is None:
            end_date = datetime.now().strftime('%Y-%m-%d')
        
        for i, stock in enumerate(watchlist, 1):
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
                
                # 检查是否有指定日期范围内的信号
                recent_signals = self._filter_recent_signals(signals, signal_type, start_date, end_date)
                
                if recent_signals:
                    stock_info = {
                        'symbol': symbol,
                        'market': market,
                        'name': name,
                        'display_name': format_stock_display_name(symbol, market, name),
                        'signals': recent_signals,
                        'total_signals_count': self._count_total_signals(signals)
                    }
                    stocks_with_signals.append(stock_info)
                    
                    # 打印信号摘要
                    signal_summary = self._get_signal_summary(recent_signals)
                    print(f"    ✓ 发现TD9信号: {signal_summary}")
                else:
                    print(f"    - 未发现最近TD9信号")
                    
            except Exception as e:
                print(f"    ✗ 分析失败: {str(e)}")
                continue
        
        return stocks_with_signals
    
    def _filter_recent_signals(self, signals: Dict[str, Any], signal_type: str = 'both', start_date: str = None, end_date: str = None) -> Dict[str, Any]:
        """
        过滤指定日期范围内的信号
        
        Args:
            signals: 所有信号数据
            signal_type: 信号类型 ('buy'=只买入, 'sell'=只卖出, 'both'=都扫描)
            start_date: 开始日期
            end_date: 结束日期
        
        Returns:
            Dict[str, Any]: 过滤后的信号数据
        """
        # 使用传入的日期范围
        if start_date is None:
            start_date_obj = datetime.now() - timedelta(days=30)
        else:
            start_date_obj = pd.to_datetime(start_date)
        
        if end_date is None:
            end_date_obj = datetime.now()
        else:
            end_date_obj = pd.to_datetime(end_date)
        recent_signals = {}
        
        for timeframe, timeframe_signals in signals.items():
            recent_buy_signals = []
            recent_sell_signals = []
            
            # 根据信号类型过滤买入信号
            if signal_type in ['buy', 'both']:
                for signal in timeframe_signals.get('buy_signals', []):
                    signal_date = pd.to_datetime(signal['date'])
                    if start_date_obj <= signal_date <= end_date_obj:
                        recent_buy_signals.append(signal)
            
            # 根据信号类型过滤卖出信号
            if signal_type in ['sell', 'both']:
                for signal in timeframe_signals.get('sell_signals', []):
                    signal_date = pd.to_datetime(signal['date'])
                    if start_date_obj <= signal_date <= end_date_obj:
                        recent_sell_signals.append(signal)
            
            # 如果有最近信号，添加到结果中
            if recent_buy_signals or recent_sell_signals:
                recent_signals[timeframe] = {
                    'buy_signals': recent_buy_signals,
                    'sell_signals': recent_sell_signals,
                    'total_buy_signals': len(recent_buy_signals),
                    'total_sell_signals': len(recent_sell_signals)
                }
        
        return recent_signals
    
    def _count_total_signals(self, signals: Dict[str, Any]) -> Dict[str, int]:
        """统计总信号数量"""
        total_counts = {}
        
        for timeframe, timeframe_signals in signals.items():
            total_counts[timeframe] = {
                'buy': timeframe_signals.get('total_buy_signals', 0),
                'sell': timeframe_signals.get('total_sell_signals', 0)
            }
        
        return total_counts
    
    def _get_signal_summary(self, recent_signals: Dict[str, Any]) -> str:
        """获取信号摘要"""
        summary_parts = []
        
        for timeframe, signals in recent_signals.items():
            buy_count = signals['total_buy_signals']
            sell_count = signals['total_sell_signals']
            
            if buy_count > 0 or sell_count > 0:
                timeframe_name = {'daily': '日线', 'weekly': '周线', 'monthly': '月线'}.get(timeframe, timeframe)
                summary_parts.append(f"{timeframe_name}(买{buy_count}/卖{sell_count})")
        
        return ', '.join(summary_parts)
    
    def _print_results(self, result: Dict[str, Any]) -> None:
        """打印扫描结果"""
        stocks_with_signals = result['result_items']
        total_scanned = result['total_scanned']
        scan_time = result['scan_time']
        timeframes = result['scan_parameters']['timeframes']
        
        print(f"\n" + "="*60)
        print(f"TD9信号扫描结果")
        print(f"="*60)
        # 处理scan_time可能是字符串或datetime对象的情况
        if isinstance(scan_time, str):
            print(f"扫描时间: {scan_time}")
        else:
            print(f"扫描时间: {scan_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"扫描范围: {result['scan_parameters']['scan_period']}")
        print(f"时间周期: {', '.join(timeframes)}")
        print(f"总扫描股票: {total_scanned} 只")
        print(f"发现TD9信号: {len(stocks_with_signals)} 只")
        print(f"命中率: {len(stocks_with_signals)/total_scanned*100:.1f}%" if total_scanned > 0 else "命中率: 0%")
        
        if stocks_with_signals:
            print(f"\n发现TD9信号的股票:")
            print(f"{'-'*100}")
            print(f"{'序号':<4} {'股票':<20} {'日线信号':<15} {'周线信号':<15} {'月线信号':<15} {'最新信号日期':<12}")
            print(f"{'-'*100}")
            
            for i, stock in enumerate(stocks_with_signals, 1):
                signals = stock['signals']
                
                # 获取各时间周期的信号统计
                daily_summary = self._get_timeframe_summary(signals.get('daily', {}))
                weekly_summary = self._get_timeframe_summary(signals.get('weekly', {}))
                monthly_summary = self._get_timeframe_summary(signals.get('monthly', {}))
                
                # 获取最新信号日期
                latest_date = self._get_latest_signal_date(signals)
                
                print(f"{i:<4} {stock['display_name']:<20} {daily_summary:<15} {weekly_summary:<15} {monthly_summary:<15} {latest_date:<12}")
        else:
            print(f"\n未发现任何TD9信号股票")
    
    def _get_timeframe_summary(self, timeframe_signals: Dict[str, Any]) -> str:
        """获取时间周期信号摘要"""
        if not timeframe_signals:
            return "-"
        
        buy_count = timeframe_signals.get('total_buy_signals', 0)
        sell_count = timeframe_signals.get('total_sell_signals', 0)
        
        if buy_count == 0 and sell_count == 0:
            return "-"
        
        return f"买{buy_count}/卖{sell_count}"
    
    def _get_latest_signal_date(self, signals: Dict[str, Any]) -> str:
        """获取最新信号日期"""
        latest_date = None
        
        for timeframe_signals in signals.values():
            # 检查买入信号
            for signal in timeframe_signals.get('buy_signals', []):
                signal_date = pd.to_datetime(signal['date'])
                if latest_date is None or signal_date > latest_date:
                    latest_date = signal_date
            
            # 检查卖出信号
            for signal in timeframe_signals.get('sell_signals', []):
                signal_date = pd.to_datetime(signal['date'])
                if latest_date is None or signal_date > latest_date:
                    latest_date = signal_date
        
        return latest_date.strftime('%Y-%m-%d') if latest_date else "-"
    
    def _save_results(self, result: Dict[str, Any], output_file: str = None) -> str:
        """保存结果到文件"""
        if output_file is None:
            # 生成默认文件名
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_file = f"td9_scan_results_{timestamp}.json"
        
        # 确保输出目录存在
        output_dir = "/Users/xiangshuhan/Documents/code/python/projects/investing/data/exports"
        os.makedirs(output_dir, exist_ok=True)
        
        output_path = os.path.join(output_dir, output_file)
        
        # 转换datetime对象为字符串以便JSON序列化
        result_copy = result.copy()
        # 处理scan_time可能是字符串或datetime对象的情况
        if isinstance(result['scan_time'], str):
            result_copy['scan_time'] = result['scan_time']
        else:
            result_copy['scan_time'] = result['scan_time'].strftime('%Y-%m-%d %H:%M:%S')
        
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(result_copy, f, ensure_ascii=False, indent=2)
            return output_path
        except Exception as e:
            self.logger.error(f"保存结果文件失败: {str(e)}")
            return ""


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='扫描自选股票TD9信号')
    parser.add_argument('--source', type=str, help='自选股来源过滤')
    parser.add_argument('--market', type=str, help='市场过滤 (us/hk/cn)')
    parser.add_argument('--no-refresh', action='store_true', help='不刷新数据')
    parser.add_argument('--force-refresh', action='store_true', help='强制刷新数据（忽略数据检查）')
    parser.add_argument('--output', type=str, help='输出文件名')
    parser.add_argument('--timeframes', nargs='+', default=['daily', 'weekly', 'monthly'], 
                       help='时间周期 (daily/weekly/monthly)')
    parser.add_argument('--signal-type', choices=['buy', 'sell', 'both'], default='both',
                       help='信号类型: buy=只买入信号, sell=只卖出信号, both=都扫描 (默认: both)')
    parser.add_argument('--scan-scope', choices=['watchlist', 'all'], default='watchlist',
                       help='扫描范围: watchlist=自选股票, all=全局股票 (默认: watchlist)')
    parser.add_argument('--start-date', type=str, help='扫描开始日期 (格式: YYYY-MM-DD)，默认为30天前')
    parser.add_argument('--end-date', type=str, help='扫描结束日期 (格式: YYYY-MM-DD)，默认为今天')
    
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
            force_refresh=args.force_refresh,
            output_file=args.output,
            timeframes=args.timeframes,
            signal_type=args.signal_type,
            scan_scope=args.scan_scope,
            start_date=args.start_date,
            end_date=args.end_date
        )
        
        print(f"\n扫描完成!")
        
    except Exception as e:
        print(f"扫描失败: {str(e)}")
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())
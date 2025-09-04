#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
扫描自选股票MACD顶底背离信号命令

扫描自选股票列表，检测最近指定时间范围内的日线、周线、月线MACD顶底背离信号。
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
from config.settings import settings
from repositories.watchlist_repository import WatchlistRepository
from repositories.stock_repository import DailyStockRepository
from repositories.a_stock_market_repository import AStockMarketRepository
from services.stock_refresh_service import StockRefreshService
from indicators.macd_divergence import MACDDivergenceIndicator
from utils.format_utils import format_stock_display_name
from models.scan_interface import ScanResult, MACDScanParameters
from models.scan_result_factory import ScanResultFactory


class MACDDivergenceScanCommand:
    """MACD顶底背离信号扫描命令类"""
    
    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self.db_manager = DatabaseManager()
        self.watchlist_repo = WatchlistRepository(self.db_manager)
        self.stock_repo = DailyStockRepository(self.db_manager)
        self.a_stock_repo = AStockMarketRepository(self.db_manager)
        self.refresh_service = StockRefreshService(self.db_manager)
        self.macd_indicator = MACDDivergenceIndicator()
        
    def execute(self, 
                source: str = None,
                market: str = None,
                refresh_data: bool = True,
                force_refresh: bool = False,
                output_file: str = None,
                timeframes: List[str] = ['daily', 'weekly', 'monthly'],
                lookback_days: int = 60,
                divergence_type: str = 'both',
                scan_scope: str = 'watchlist',
                recent_signals_only: bool = False) -> ScanResult:
        """
        执行MACD背离信号扫描
        
        Args:
            source: 自选股来源过滤
            market: 市场过滤
            refresh_data: 是否刷新数据到最新
            force_refresh: 是否强制刷新（忽略数据检查）
            output_file: 输出文件路径
            timeframes: 时间周期列表
            lookback_days: 背离检测回看天数
            divergence_type: 背离类型 ('bullish'=只看多, 'bearish'=只看空, 'both'=都扫描)
            scan_scope: 扫描范围 ('watchlist'=自选股票, 'all'=全局股票)
            recent_signals_only: 是否只过滤最近1周有信号的股票
            
        Returns:
            ScanResult: 扫描结果
        """
        scope_name = "自选股票" if scan_scope == 'watchlist' else "全局股票"
        print(f"开始扫描{scope_name}MACD顶底背离信号...")
        
        # 1. 获取股票列表
        print(f"\n1. 获取{scope_name}列表...")
        if scan_scope == 'watchlist':
            watchlist = self._get_watchlist(source, market)
        else:
            watchlist = self._get_all_stocks(market)
        print(f"找到 {len(watchlist)} 只{scope_name}")
        
        if not watchlist:
            print(f"没有找到{scope_name}")
            return {'stocks_with_signals': [], 'total_scanned': 0, 'scan_time': datetime.now()}
        
        # 2. 刷新股票数据
        if refresh_data:
            print("\n2. 刷新股票数据到最新...")
            self._refresh_watchlist_data(watchlist, force_refresh)
        
        # 3. 扫描MACD背离信号
        print("\n3. 扫描MACD背离信号...")
        divergence_results = self._scan_macd_divergences(watchlist, timeframes, lookback_days, divergence_type, recent_signals_only)
        
        # 4. 输出结果
        scan_result = ScanResultFactory.create_macd_result(
            result_items=divergence_results,
            total_scanned=len(watchlist),
            scan_time=datetime.now(),
            scan_parameters={
                'source': source,
                'market': market,
                'refresh_data': refresh_data,
                'force_refresh': force_refresh,
                'timeframes': timeframes,
                'lookback_days': lookback_days,
                'divergence_type': divergence_type,
                'scan_scope': scan_scope,
                'recent_signals_only': recent_signals_only,
                'scan_period': f'最近{lookback_days}天' + ('（仅1周内信号）' if recent_signals_only else '')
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
                
                # 增量刷新最近90天数据（MACD需要更多历史数据）
                result = self.refresh_service.refresh_stock_data(
                    symbol=symbol,
                    market=market,
                    mode='incremental',
                    days_back=90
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
        """检查是否应该跳过数据刷新"""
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
    
    def _scan_macd_divergences(self, watchlist: List[Dict[str, str]], timeframes: List[str], 
                              lookback_days: int = 60, divergence_type: str = 'both', 
                              recent_signals_only: bool = False) -> List[Dict[str, Any]]:
        """
        扫描MACD背离信号
        
        Args:
            watchlist: 自选股票列表
            timeframes: 时间周期列表
            lookback_days: 背离检测回看天数
            divergence_type: 背离类型 ('bullish'=只看多, 'bearish'=只看空, 'both'=都扫描)
            recent_signals_only: 是否只过滤最近1周有信号的股票
        
        Returns:
            List[Dict[str, Any]]: 有背离信号的股票列表
        """
        stocks_with_signals = []
        total = len(watchlist)
        
        # 计算扫描日期范围
        end_date = datetime.now().strftime('%Y-%m-%d')
        start_date = (datetime.now() - timedelta(days=lookback_days + 60)).strftime('%Y-%m-%d')  # 多取60天数据用于MACD计算
        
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
                
                if stock_data.empty or len(stock_data) < 60:
                    print(f"    - 数据不足，跳过")
                    continue
                
                # 重置索引，将date从索引转为普通列
                stock_data = stock_data.reset_index()
                
                # 分析不同时间周期的背离信号
                timeframe_results = {}
                
                for timeframe in timeframes:
                    try:
                        # 根据时间周期重采样数据
                        resampled_data = self._resample_data(stock_data, timeframe)
                        
                        if len(resampled_data) < 60:
                            continue
                        
                        # 运行MACD背离算法
                        result = self.macd_indicator.calculate(
                            data=resampled_data,
                            lookback_days=lookback_days
                        )
                        
                        # 获取最近的背离信号
                        recent_divergences = self.macd_indicator.get_recent_divergences(
                            result, days=lookback_days
                        )
                        
                        # 根据背离类型过滤
                        filtered_divergences = self._filter_divergences_by_type(
                            recent_divergences, divergence_type
                        )
                        
                        # 如果启用了最近1周信号过滤，进一步过滤
                        if recent_signals_only:
                            filtered_divergences = self._filter_recent_week_signals(
                                filtered_divergences
                            )
                        
                        if self._has_divergences(filtered_divergences):
                            timeframe_results[timeframe] = {
                                'divergences': filtered_divergences,
                                'bearish_count': len(filtered_divergences['bearish_divergences']),
                                'bullish_count': len(filtered_divergences['bullish_divergences']),
                                'latest_macd': result['latest_macd']
                            }
                    
                    except Exception as e:
                        self.logger.warning(f"分析{timeframe}周期失败 {symbol}: {str(e)}")
                        continue
                
                # 如果有任何时间周期发现背离信号
                if timeframe_results:
                    stock_info = {
                        'symbol': symbol,
                        'market': market,
                        'name': name,
                        'display_name': format_stock_display_name(symbol, market, name),
                        'timeframe_results': timeframe_results,
                        'total_divergences_count': self._count_total_divergences(timeframe_results)
                    }
                    stocks_with_signals.append(stock_info)
                    
                    # 打印背离摘要
                    divergence_summary = self._get_divergence_summary(timeframe_results)
                    print(f"    ✓ 发现MACD背离信号: {divergence_summary}")
                else:
                    print(f"    - 未发现MACD背离信号")
                    
            except Exception as e:
                print(f"    ✗ 分析失败: {str(e)}")
                continue
        
        return stocks_with_signals
    
    def _resample_data(self, data: pd.DataFrame, timeframe: str) -> pd.DataFrame:
        """根据时间周期重采样数据"""
        df = data.copy()
        df['date'] = pd.to_datetime(df['date'])
        df = df.set_index('date')
        
        if timeframe == 'daily':
            return df.reset_index()
        elif timeframe == 'weekly':
            # 重采样为周数据
            weekly_data = df.resample('W').agg({
                'open': 'first',
                'high': 'max',
                'low': 'min',
                'close': 'last',
                'volume': 'sum'
            }).dropna()
            return weekly_data.reset_index()
        elif timeframe == 'monthly':
            # 重采样为月数据
            monthly_data = df.resample('ME').agg({
                'open': 'first',
                'high': 'max',
                'low': 'min',
                'close': 'last',
                'volume': 'sum'
            }).dropna()
            return monthly_data.reset_index()
        else:
            return df.reset_index()
    
    def _filter_divergences_by_type(self, divergences: Dict[str, List], divergence_type: str) -> Dict[str, List]:
        """根据背离类型过滤背离信号"""
        if divergence_type == 'bullish':
            return {
                'bearish_divergences': [],
                'bullish_divergences': divergences['bullish_divergences']
            }
        elif divergence_type == 'bearish':
            return {
                'bearish_divergences': divergences['bearish_divergences'],
                'bullish_divergences': []
            }
        else:  # 'both'
            return divergences
    
    def _filter_recent_week_signals(self, divergences: Dict[str, List]) -> Dict[str, List]:
        """过滤最近1周内的背离信号"""
        from datetime import datetime, timedelta
        import pandas as pd
        
        # 计算1周前的日期
        one_week_ago = datetime.now() - timedelta(days=7)
        
        # 过滤顶背离信号
        recent_bearish = [
            div for div in divergences['bearish_divergences']
            if pd.to_datetime(div['date']) >= one_week_ago
        ]
        
        # 过滤底背离信号
        recent_bullish = [
            div for div in divergences['bullish_divergences']
            if pd.to_datetime(div['date']) >= one_week_ago
        ]
        
        return {
            'bearish_divergences': recent_bearish,
            'bullish_divergences': recent_bullish
        }
    
    def _has_divergences(self, divergences: Dict[str, List]) -> bool:
        """检查是否有背离信号"""
        return (len(divergences['bearish_divergences']) > 0 or 
                len(divergences['bullish_divergences']) > 0)
    
    def _count_total_divergences(self, timeframe_results: Dict[str, Any]) -> Dict[str, int]:
        """统计总背离数量"""
        total_counts = {'bearish': 0, 'bullish': 0}
        
        for timeframe_data in timeframe_results.values():
            total_counts['bearish'] += timeframe_data['bearish_count']
            total_counts['bullish'] += timeframe_data['bullish_count']
        
        return total_counts
    
    def _get_divergence_summary(self, timeframe_results: Dict[str, Any]) -> str:
        """获取背离摘要"""
        summary_parts = []
        
        for timeframe, data in timeframe_results.items():
            bearish_count = data['bearish_count']
            bullish_count = data['bullish_count']
            
            if bearish_count > 0 or bullish_count > 0:
                timeframe_name = {'daily': '日线', 'weekly': '周线', 'monthly': '月线'}.get(timeframe, timeframe)
                summary_parts.append(f"{timeframe_name}(顶背离{bearish_count}/底背离{bullish_count})")
        
        return ', '.join(summary_parts)
    
    def _print_results(self, result: Dict[str, Any]) -> None:
        """打印扫描结果"""
        stocks_with_signals = result['result_items']
        total_scanned = result['total_scanned']
        scan_time = result['scan_time']
        timeframes = result['scan_parameters']['timeframes']
        scan_period = result['scan_parameters']['scan_period']
        
        print(f"\n" + "="*60)
        print(f"MACD顶底背离信号扫描结果")
        print(f"="*60)
        # 处理scan_time可能是字符串或datetime对象的情况
        if isinstance(scan_time, str):
            print(f"扫描时间: {scan_time}")
        else:
            print(f"扫描时间: {scan_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"扫描范围: {scan_period}")
        print(f"时间周期: {', '.join(timeframes)}")
        print(f"总扫描股票: {total_scanned} 只")
        print(f"发现背离信号: {len(stocks_with_signals)} 只")
        print(f"命中率: {len(stocks_with_signals)/total_scanned*100:.1f}%" if total_scanned > 0 else "命中率: 0%")
        
        if stocks_with_signals:
            print(f"\n发现MACD背离信号的股票:")
            print(f"{'-'*120}")
            print(f"{'序号':<4} {'股票':<20} {'日线背离':<20} {'周线背离':<20} {'月线背离':<20} {'总计':<15}")
            print(f"{'-'*120}")
            
            for i, stock in enumerate(stocks_with_signals, 1):
                timeframe_results = stock['timeframe_results']
                
                # 获取各时间周期的背离统计
                daily_summary = self._get_timeframe_divergence_summary(timeframe_results.get('daily', {}))
                weekly_summary = self._get_timeframe_divergence_summary(timeframe_results.get('weekly', {}))
                monthly_summary = self._get_timeframe_divergence_summary(timeframe_results.get('monthly', {}))
                
                # 获取总计
                total_counts = stock['total_divergences_count']
                total_summary = f"顶{total_counts['bearish']}/底{total_counts['bullish']}"
                
                print(f"{i:<4} {stock['display_name']:<20} {daily_summary:<20} {weekly_summary:<20} {monthly_summary:<20} {total_summary:<15}")
        else:
            print(f"\n未发现任何MACD背离信号股票")
    
    def _get_timeframe_divergence_summary(self, timeframe_data: Dict[str, Any]) -> str:
        """获取时间周期背离摘要"""
        if not timeframe_data:
            return "-"
        
        bearish_count = timeframe_data.get('bearish_count', 0)
        bullish_count = timeframe_data.get('bullish_count', 0)
        
        if bearish_count == 0 and bullish_count == 0:
            return "-"
        
        return f"顶{bearish_count}/底{bullish_count}"
    
    def _save_results(self, result: Dict[str, Any], output_file: str = None) -> str:
        """保存结果到文件"""
        if not output_file:
            # 生成默认文件名
            timestamp = datetime.now().strftime(settings.export.filename_timestamp_format)
            output_file = f"macd_divergence_scan_results_{timestamp}.json"
        
        # 确保输出目录存在
        output_dir = settings.get_export_path()
        os.makedirs(output_dir, exist_ok=True)
        
        output_path = str(output_dir / output_file)
        
        # 转换datetime对象为字符串以便JSON序列化
        result_copy = result.copy()
        # 处理scan_time可能是字符串或datetime对象的情况
        if isinstance(result['scan_time'], str):
            result_copy['scan_time'] = result['scan_time']
        else:
            result_copy['scan_time'] = result['scan_time'].strftime('%Y-%m-%d %H:%M:%S')
        
        # 处理timeframe_results中的datetime对象
        for stock in result_copy['result_items']:
            for timeframe_data in stock['timeframe_results'].values():
                if 'latest_macd' in timeframe_data and 'date' in timeframe_data['latest_macd']:
                    timeframe_data['latest_macd']['date'] = timeframe_data['latest_macd']['date'].strftime('%Y-%m-%d')
                
                # 处理背离信号中的日期
                for divergence_list in timeframe_data['divergences'].values():
                    for divergence in divergence_list:
                        if 'date' in divergence:
                            divergence['date'] = pd.to_datetime(divergence['date']).strftime('%Y-%m-%d')
                        # 处理峰值和谷值中的日期
                        for key in divergence.keys():
                            if key.endswith('_peak1') or key.endswith('_peak2') or key.endswith('_trough1') or key.endswith('_trough2'):
                                if 'date' in divergence[key]:
                                    divergence[key]['date'] = pd.to_datetime(divergence[key]['date']).strftime('%Y-%m-%d')
        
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
    
    parser = argparse.ArgumentParser(description='扫描自选股票MACD顶底背离信号')
    parser.add_argument('--source', type=str, help='自选股来源过滤')
    parser.add_argument('--market', type=str, help='市场过滤 (us/hk/cn)')
    parser.add_argument('--no-refresh', action='store_true', help='不刷新数据')
    parser.add_argument('--force-refresh', action='store_true', help='强制刷新数据（忽略数据检查）')
    parser.add_argument('--output', type=str, help='输出文件名')
    parser.add_argument('--timeframes', nargs='+', default=['daily', 'weekly', 'monthly'], 
                       help='时间周期 (daily/weekly/monthly)')
    parser.add_argument('--lookback-days', type=int, default=60,
                       help='背离检测回看天数 (默认: 60)')
    parser.add_argument('--divergence-type', choices=['bullish', 'bearish', 'both'], default='both',
                       help='背离类型: bullish=只看多背离, bearish=只看空背离, both=都扫描 (默认: both)')
    parser.add_argument('--scan-scope', choices=['watchlist', 'all'], default='watchlist',
                       help='扫描范围: watchlist=自选股票, all=全局股票 (默认: watchlist)')
    parser.add_argument('--recent-signals-only', action='store_true',
                       help='只过滤最近1周有信号的股票')
    
    args = parser.parse_args()
    
    # 设置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    try:
        scanner = MACDDivergenceScanCommand()
        result = scanner.execute(
            source=args.source,
            market=args.market,
            refresh_data=not args.no_refresh,
            force_refresh=args.force_refresh,
            output_file=args.output,
            timeframes=args.timeframes,
            lookback_days=args.lookback_days,
            divergence_type=args.divergence_type,
            scan_scope=args.scan_scope,
            recent_signals_only=args.recent_signals_only
        )
        
        print(f"\n扫描完成!")
        
    except Exception as e:
        print(f"扫描失败: {str(e)}")
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
扫描自选股票底部抬升命令

扫描自选股票列表，检测最近1个月是否有底部抬升模式。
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
from indicators.lifting_sequence import LiftingSequenceIndicator
from utils.format_utils import format_stock_display_name
from models.scan_interface import ScanResult, LiftingScanParameters
from models.scan_result_factory import ScanResultFactory


class LiftingScanCommand:
    """底部抬升扫描命令类"""
    
    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self.db_manager = DatabaseManager()
        self.watchlist_repo = WatchlistRepository(self.db_manager)
        self.stock_repo = DailyStockRepository(self.db_manager)
        self.a_stock_repo = AStockMarketRepository(self.db_manager)
        self.refresh_service = StockRefreshService(self.db_manager)
        self.lifting_indicator = LiftingSequenceIndicator()
        
    def execute(self, 
                source: str = None,
                market: str = None,
                refresh_data: bool = True,
                force_refresh: bool = False,
                output_file: str = None,
                scan_scope: str = 'watchlist',
                recent_signals_only: bool = False) -> ScanResult:
        """
        执行底部抬升扫描
        
        Args:
            source: 自选股来源过滤
            market: 市场过滤
            refresh_data: 是否刷新数据到最新
            force_refresh: 是否强制刷新（忽略数据检查）
            output_file: 输出文件路径
            scan_scope: 扫描范围 ('watchlist'=自选股票, 'all'=全局股票)
            recent_signals_only: 是否仅显示最近1周内的信号
            
        Returns:
            ScanResult: 统一的扫描结果对象
        """
        if scan_scope == 'all':
            print("开始扫描全A股市场底部抬升...")
        else:
            print("开始扫描自选股票底部抬升...")
        
        # 1. 获取股票列表
        if scan_scope == 'all':
            print("\n1. 获取全A股股票列表...")
            watchlist = self._get_all_stocks(market)
            print(f"找到 {len(watchlist)} 只全A股股票")
        else:
            print("\n1. 获取自选股票列表...")
            watchlist = self._get_watchlist(source, market)
            print(f"找到 {len(watchlist)} 只自选股票")
        
        if not watchlist:
            scope_name = "全A股股票" if scan_scope == 'all' else "自选股票"
            print(f"没有找到{scope_name}")
            return {'stocks_with_lifting': [], 'total_scanned': 0, 'scan_time': datetime.now()}
        
        # 2. 刷新股票数据
        if refresh_data:
            print("\n2. 刷新股票数据到最新...")
            self._refresh_watchlist_data(watchlist, force_refresh)
        
        # 3. 扫描底部抬升
        print("\n3. 扫描底部抬升模式...")
        lifting_results = self._scan_lifting_patterns(watchlist, recent_signals_only)
        
        # 4. 创建扫描参数
        scan_period = '最近1个月'
        if recent_signals_only:
            scan_period += '（仅1周内信号）'
            
        scan_parameters = {
            'source': source,
            'market': market,
            'refresh_data': refresh_data,
            'force_refresh': force_refresh,
            'scan_scope': scan_scope,
            'scan_period': scan_period,
            'recent_signals_only': recent_signals_only
        }
        
        # 5. 创建统一的扫描结果对象
        scan_time = datetime.now()
        result = ScanResultFactory.create_lifting_result(
            result_items=lifting_results,
            total_scanned=len(watchlist),
            scan_time=scan_time,
            scan_parameters=scan_parameters
        )
        
        # 6. 输出结果（为了向后兼容，转换为字典格式）
        result_dict = result.to_dict()
        self._print_results(result_dict)
        
        # 7. 保存到文件
        if output_file or True:  # 默认保存
            output_path = self._save_results(result_dict, output_file)
            print(f"\n结果已保存到: {output_path}")
        
        return result
    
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
        """获取全A股股票列表"""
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
            self.logger.error(f"获取全A股股票列表失败: {str(e)}")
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
    
    def _scan_lifting_patterns(self, watchlist: List[Dict[str, str]], recent_signals_only: bool = False) -> List[Dict[str, Any]]:
        """扫描底部抬升模式"""
        lifting_stocks = []
        total = len(watchlist)
        
        # 计算扫描日期范围（最近1个月）
        end_date = datetime.now().strftime('%Y-%m-%d')
        start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        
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
                
                if stock_data.empty or len(stock_data) < 20:
                    print(f"    - 数据不足，跳过")
                    continue
                
                # 重置索引，将date从索引转为普通列
                stock_data = stock_data.reset_index()
                
                # 运行底部抬升算法
                result = self.lifting_indicator.calculate(
                    data=stock_data,
                    min_points=3,
                    window=20,
                    min_gap=2,
                    max_range=0.1,
                    span=2
                )
                
                regions = result.get('regions', [])
                if regions:
                    # 找到最后一个抬升区域
                    last_region = regions[-1]
                    
                    # 检查是否在最近1个月内
                    region_end_date = pd.to_datetime(last_region['end_date'])
                    one_month_ago = datetime.now() - timedelta(days=30)
                    
                    # 如果启用了recent_signals_only，额外检查是否在最近1周内
                    is_in_time_range = region_end_date >= one_month_ago
                    if recent_signals_only:
                        one_week_ago = datetime.now() - timedelta(days=7)
                        is_in_time_range = is_in_time_range and region_end_date >= one_week_ago
                    
                    if is_in_time_range:
                        lifting_info = {
                            'symbol': symbol,
                            'market': market,
                            'name': name,
                            'display_name': format_stock_display_name(symbol, market, name),
                            'last_lifting_region': {
                                'start_date': str(last_region['start_date']),
                                'end_date': str(last_region['end_date']),
                                'window_gain': round(last_region['window_gain'], 2),
                                'duration_days': (pd.to_datetime(last_region['end_date']) - pd.to_datetime(last_region['start_date'])).days,
                                'minima_count': len(last_region['minima_prices'])
                            },
                            'total_regions': len(regions),
                            'statistics': result.get('statistics', {})
                        }
                        lifting_stocks.append(lifting_info)
                        print(f"    ✓ 发现底部抬升 (涨幅: {last_region['window_gain']:.2f}%)")
                    else:
                        if recent_signals_only:
                            print(f"    - 有抬升区域但不在最近1周内")
                        else:
                            print(f"    - 有抬升区域但不在最近1个月内")
                else:
                    print(f"    - 未发现底部抬升")
                    
            except Exception as e:
                print(f"    ✗ 分析失败: {str(e)}")
                continue
        
        return lifting_stocks
    
    def _print_results(self, result: Dict[str, Any]) -> None:
        """打印扫描结果"""
        lifting_stocks = result['result_items']
        total_scanned = result['total_scanned']
        scan_time = result['scan_time']
        scan_parameters = result.get('scan_parameters', {})
        scan_period = scan_parameters.get('scan_period', '最近1个月')
        
        print(f"\n" + "="*60)
        print(f"底部抬升扫描结果")
        print(f"="*60)
        # 处理scan_time可能是字符串或datetime对象的情况
        if isinstance(scan_time, str):
            print(f"扫描时间: {scan_time}")
        else:
            print(f"扫描时间: {scan_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"扫描范围: {scan_period}")
        print(f"总扫描股票: {total_scanned} 只")
        print(f"发现底部抬升: {len(lifting_stocks)} 只")
        print(f"命中率: {len(lifting_stocks)/total_scanned*100:.1f}%" if total_scanned > 0 else "命中率: 0%")
        
        if lifting_stocks:
            print(f"\n发现底部抬升的股票:")
            print(f"{'-'*80}")
            print(f"{'序号':<4} {'股票':<20} {'时间范围':<25} {'涨幅':<8} {'持续天数':<8}")
            print(f"{'-'*80}")
            
            for i, stock in enumerate(lifting_stocks, 1):
                region = stock['last_lifting_region']
                start_date = region['start_date'][:10]  # 只取日期部分
                end_date = region['end_date'][:10]
                time_range = f"{start_date} ~ {end_date}"
                
                print(f"{i:<4} {stock['display_name']:<20} {time_range:<25} {region['window_gain']:>6.2f}% {region['duration_days']:>6}天")
        else:
            print(f"\n未发现任何底部抬升股票")
    
    def _save_results(self, result: Dict[str, Any], output_file: str = None) -> str:
        """保存结果到文件"""
        if output_file is None:
            # 生成默认文件名
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_file = f"lifting_scan_results_{timestamp}.json"
        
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
    
    parser = argparse.ArgumentParser(description='扫描自选股票底部抬升')
    parser.add_argument('--source', type=str, help='自选股来源过滤')
    parser.add_argument('--market', type=str, help='市场过滤 (us/hk/cn)')
    parser.add_argument('--no-refresh', action='store_true', help='不刷新数据')
    parser.add_argument('--force-refresh', action='store_true', help='强制刷新数据（忽略数据检查）')
    parser.add_argument('--output', type=str, help='输出文件名')
    parser.add_argument('--scan-scope', choices=['watchlist', 'all'], default='watchlist',
                       help='扫描范围: watchlist=自选股票, all=全局股票 (默认: watchlist)')
    parser.add_argument('--recent-signals-only', action='store_true',
                       help='仅显示最近1周内的信号')
    
    args = parser.parse_args()
    
    # 设置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    try:
        scanner = LiftingScanCommand()
        result = scanner.execute(
            source=args.source,
            market=args.market,
            refresh_data=not args.no_refresh,
            force_refresh=args.force_refresh,
            output_file=args.output,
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
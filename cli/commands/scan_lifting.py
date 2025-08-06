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
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from config.database import DatabaseManager
from repositories.watchlist_repository import WatchlistRepository
from repositories.stock_repository import DailyStockRepository
from services.stock_refresh_service import StockRefreshService
from indicators.lifting_sequence import LiftingSequenceIndicator
from utils.format_utils import format_stock_display_name


class LiftingScanCommand:
    """底部抬升扫描命令类"""
    
    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self.db_manager = DatabaseManager()
        self.watchlist_repo = WatchlistRepository(self.db_manager)
        self.stock_repo = DailyStockRepository(self.db_manager)
        self.refresh_service = StockRefreshService(self.db_manager)
        self.lifting_indicator = LiftingSequenceIndicator()
        
    def execute(self, 
                source: str = None,
                market: str = None,
                refresh_data: bool = True,
                output_file: str = None) -> Dict[str, Any]:
        """
        执行底部抬升扫描
        
        Args:
            source: 自选股来源过滤
            market: 市场过滤
            refresh_data: 是否刷新数据到最新
            output_file: 输出文件路径
            
        Returns:
            Dict[str, Any]: 扫描结果
        """
        print("开始扫描自选股票底部抬升...")
        
        # 1. 获取自选股票列表
        print("\n1. 获取自选股票列表...")
        watchlist = self._get_watchlist(source, market)
        print(f"找到 {len(watchlist)} 只自选股票")
        
        if not watchlist:
            print("没有找到自选股票")
            return {'stocks_with_lifting': [], 'total_scanned': 0, 'scan_time': datetime.now()}
        
        # 2. 刷新股票数据
        if refresh_data:
            print("\n2. 刷新股票数据到最新...")
            self._refresh_watchlist_data(watchlist)
        
        # 3. 扫描底部抬升
        print("\n3. 扫描底部抬升模式...")
        lifting_results = self._scan_lifting_patterns(watchlist)
        
        # 4. 输出结果
        result = {
            'stocks_with_lifting': lifting_results,
            'total_scanned': len(watchlist),
            'scan_time': datetime.now(),
            'scan_parameters': {
                'source': source,
                'market': market,
                'refresh_data': refresh_data,
                'scan_period': '最近1个月'
            }
        }
        
        self._print_results(result)
        
        # 5. 保存到文件
        if output_file or True:  # 默认保存
            output_path = self._save_results(result, output_file)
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
    
    def _refresh_watchlist_data(self, watchlist: List[Dict[str, str]]) -> None:
        """刷新自选股票数据"""
        total = len(watchlist)
        success_count = 0
        
        for i, stock in enumerate(watchlist, 1):
            symbol = stock['symbol']
            market = stock['market']
            name = stock.get('name', '')
            
            try:
                print(f"  [{i}/{total}] 刷新 {symbol} ({market}) {name}...")
                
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
        
        print(f"\n数据刷新完成: {success_count}/{total} 成功")
    
    def _scan_lifting_patterns(self, watchlist: List[Dict[str, str]]) -> List[Dict[str, Any]]:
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
                    
                    if region_end_date >= one_month_ago:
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
                        print(f"    - 有抬升区域但不在最近1个月内")
                else:
                    print(f"    - 未发现底部抬升")
                    
            except Exception as e:
                print(f"    ✗ 分析失败: {str(e)}")
                continue
        
        return lifting_stocks
    
    def _print_results(self, result: Dict[str, Any]) -> None:
        """打印扫描结果"""
        lifting_stocks = result['stocks_with_lifting']
        total_scanned = result['total_scanned']
        scan_time = result['scan_time']
        
        print(f"\n" + "="*60)
        print(f"底部抬升扫描结果")
        print(f"="*60)
        print(f"扫描时间: {scan_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"扫描范围: 最近1个月")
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
    parser.add_argument('--output', type=str, help='输出文件名')
    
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
            output_file=args.output
        )
        
        print(f"\n扫描完成!")
        
    except Exception as e:
        print(f"扫描失败: {str(e)}")
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())
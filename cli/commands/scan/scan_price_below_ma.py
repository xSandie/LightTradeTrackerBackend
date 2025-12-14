#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
现价低于均价扫描命令

扫描自选股票或全A股市场中现价低于指定日期均价的股票。

使用示例:
    python scan_price_below_ma.py --ma-period 150
    python scan_price_below_ma.py --scan-scope all --ma-period 150 --market cn
    python scan_price_below_ma.py --ma-period 150 --deviation-threshold -5.0
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))


import argparse
from datetime import datetime
from typing import List, Dict, Any, Optional
import json

from config.database import DatabaseManager
from repositories.tag_repository import TagRepository
from repositories.a_stock_market_repository import AStockMarketRepository
from services.stock_refresh_service import StockRefreshService
from indicators.ma.price_below_ma import PriceBelowMAIndicator
from utils.data_fetcher import get_stock_data_smart
import pandas as pd
from utils import format_utils
from models.scan_interface import ScanResult, PriceBelowMAScanParameters, StockInfo, PriceBelowMAScanResultItem
from models.scan_result_factory import ScanResultFactory


class PriceBelowMAScanCommand:
    """现价低于均价扫描命令"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
        self.tag_repo = TagRepository(self.db_manager)
        self.a_stock_repo = AStockMarketRepository(self.db_manager)
        self.refresh_service = StockRefreshService(self.db_manager)
        self.indicator = PriceBelowMAIndicator()
    
    def execute(self, source: Optional[str] = None, market: Optional[str] = None,
                refresh_data: bool = True, force_refresh: bool = False,
                output_file: Optional[str] = None, scan_scope: str = 'watchlist',
                ma_period: int = 150, price_type: str = 'close',
                deviation_threshold: Optional[float] = None) -> ScanResult:
        """
        执行现价低于均价扫描
        
        Args:
            source: 自选股来源过滤
            market: 市场过滤
            refresh_data: 是否刷新数据
            force_refresh: 是否强制刷新数据
            output_file: 输出文件路径
            scan_scope: 扫描范围 ('watchlist' 或 'all')
            ma_period: 均价计算周期
            price_type: 价格类型
            deviation_threshold: 偏离阈值（负数表示低于均价的百分比）
            
        Returns:
            ScanResult: 扫描结果
        """
        print(f"开始现价低于{ma_period}日{price_type}均价扫描...")
        
        # 获取股票列表
        if scan_scope == 'all':
            print("正在获取全A股市场股票列表...")
            stocks = self._get_all_stocks()
            print(f"获取到 {len(stocks)} 只A股股票")
        else:
            print("正在获取自选股票列表...")
            stocks = self._get_watchlist(source, market)
            print(f"获取到 {len(stocks)} 只自选股票")
        
        if not stocks:
            print("未找到符合条件的股票")
            return self._create_empty_result(ma_period, price_type, scan_scope, deviation_threshold)
        
        # 刷新数据
        if refresh_data:
            print("正在刷新股票数据...")
            stock_list = [(stock['symbol'], stock['market']) for stock in stocks]
            self.refresh_service.batch_refresh_stocks(stock_list)
        
        # 扫描股票
        qualified_stocks = self._scan_stocks(
            stocks, ma_period, price_type, deviation_threshold
        )
        
        # 创建扫描结果
        scan_result = self._create_scan_result(
            qualified_stocks, stocks, ma_period, price_type, 
            scan_scope, deviation_threshold, source, market, refresh_data
        )
        
        # 打印结果
        self._print_results(scan_result)
        
        # 保存结果
        if output_file:
            self._save_results(scan_result, output_file)
        else:
            # 自动生成文件名
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            auto_filename = f"price_below_ma_{ma_period}d_scan_results_{timestamp}.json"
            output_path = os.path.join(
                os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                'data', 'exports', auto_filename
            )
            self._save_results(scan_result, output_path)
        
        return scan_result
    
    def _get_watchlist(self, source: Optional[str] = None, 
                      market: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取自选股列表 (通过 'Watchlist' 标签)"""
        try:
            # 使用 'Watchlist' 标签获取股票
            stocks = self.tag_repo.get_stocks_by_tag('Watchlist')
            
            # 过滤市场
            if market:
                stocks = [s for s in stocks if s['market'].lower() == market.lower()]
                
            # 转换格式
            result = []
            for item in stocks:
                result.append({
                    'symbol': item['symbol'],
                    'market': item['market'],
                    'name': '', # 暂无名称
                    'source': 'tag:Watchlist'
                })
            return result
        except Exception as e:
            print(f"获取自选股失败: {str(e)}")
            return []
    
    def _get_all_stocks(self) -> List[Dict[str, Any]]:
        """获取全A股市场股票列表"""
        try:
            stocks = self.a_stock_repo.get_all_stocks(is_active=True)
            return [{
                'symbol': stock.symbol,
                'market': 'cn',
                'name': stock.name,
                'source': 'a_stock_market'
            } for stock in stocks]
        except Exception as e:
            print(f"获取A股市场股票失败: {str(e)}")
            return []
    
    def _scan_stocks(self, stocks: List[Dict[str, Any]], ma_period: int, 
                    price_type: str, deviation_threshold: Optional[float]) -> List[Dict[str, Any]]:
        """扫描股票"""
        qualified_stocks = []
        total_stocks = len(stocks)
        
        for i, stock in enumerate(stocks, 1):
            print(f"  [{i}/{total_stocks}] 分析 {stock['symbol']} ({stock['market']}) {stock['name']}...", end="")
            
            try:
                # 获取股票数据
                data = get_stock_data_smart(stock['symbol'], stock['market'], force_update=False)
                if data.empty:
                    print("\n    - 数据为空，跳过")
                    continue
                
                # 调用indicator的analyze_stock方法，传递数据
                result = self.indicator.analyze_stock(
                    stock['symbol'],
                    stock['market'],
                    data,
                    ma_period=ma_period,
                    price_type=price_type
                )
                
                # 检查是否满足基本条件
                if not result.get('data_sufficient', False):
                    print("\n    - 数据不足，跳过")
                    continue
                
                if not result.get('signal', False):
                    print("\n    - 现价高于均价")
                    continue
                
                # 检查偏离阈值
                deviation_pct = result.get('deviation_pct', 0)
                if deviation_threshold is not None and deviation_pct > deviation_threshold:
                    print(f"\n    - 偏离程度({deviation_pct:.2f}%)不满足阈值({deviation_threshold}%)")
                    continue
                
                # 符合条件
                qualified_stock = {
                    'symbol': stock['symbol'],
                    'market': stock['market'],
                    'name': stock['name'],
                    'source': stock['source'],
                    'current_price': result['current_price'],
                    'ma_value': result['ma_value'],
                    'deviation_pct': result['deviation_pct'],
                    'latest_date': result['latest_date'],
                    'recommendation': self.indicator.get_recommendation(result)
                }
                qualified_stocks.append(qualified_stock)
                print(f"\n    ✓ 符合条件 (偏离: {deviation_pct:.2f}%)")
                
            except Exception as e:
                print(f"\n    - 分析失败: {str(e)}")
                continue
        
        # 按偏离程度从大到小排序（偏离程度越负越排在前面）
        qualified_stocks.sort(key=lambda x: x['deviation_pct'])
        
        return qualified_stocks
    
    def _create_scan_result(self, qualified_stocks: List[Dict[str, Any]], 
                           all_stocks: List[Dict[str, Any]], ma_period: int,
                           price_type: str, scan_scope: str, 
                           deviation_threshold: Optional[float],
                           source: Optional[str], market: Optional[str],
                           refresh_data: bool) -> ScanResult:
        """创建扫描结果"""
        # 创建扫描参数
        scan_parameters = {
            'source': source,
            'market': market,
            'refresh_data': refresh_data,
            'scan_period': f'{ma_period}日{price_type}均价',
            'ma_period': ma_period,
            'price_type': price_type,
            'deviation_threshold': deviation_threshold,
            'scan_scope': scan_scope
        }
        
        # 使用工厂方法创建扫描结果
        return ScanResultFactory.create_price_below_ma_result(
            result_items=qualified_stocks,
            total_scanned=len(all_stocks),
            scan_time=datetime.now(),
            scan_parameters=scan_parameters
        )
    
    def _create_empty_result(self, ma_period: int, price_type: str, 
                           scan_scope: str, deviation_threshold: Optional[float]) -> ScanResult:
        """创建空结果"""
        scan_parameters = {
            'scan_period': f'{ma_period}日{price_type}均价',
            'ma_period': ma_period,
            'price_type': price_type,
            'deviation_threshold': deviation_threshold,
            'scan_scope': scan_scope
        }
        
        return ScanResultFactory.create_price_below_ma_result(
            result_items=[],
            total_scanned=0,
            scan_time=datetime.now(),
            scan_parameters=scan_parameters
        )
    
    def _print_results(self, scan_result: ScanResult):
        """打印扫描结果"""
        print("\n" + "=" * 60)
        print("现价低于均价扫描结果")
        print("=" * 60)
        
        # 基本信息
        print(f"扫描时间: {scan_result.scan_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"扫描范围: {scan_result.scan_parameters.scan_period}")
        
        # 添加偏离阈值信息
        if hasattr(scan_result.scan_parameters, 'deviation_threshold') and scan_result.scan_parameters.deviation_threshold is not None:
            print(f"偏离阈值: {scan_result.scan_parameters.deviation_threshold}%")
        
        print(f"总扫描股票: {scan_result.total_scanned} 只")
        print(f"符合条件股票: {scan_result.hit_count} 只")
        print(f"命中率: {scan_result.hit_rate:.1f}%")
        
        if scan_result.result_items:
            print("\n符合条件的股票:")
            print("-" * 100)
            print(f"{'序号':<4} {'股票':<20} {'现价':<10} {'均价':<10} {'偏离%':<10} {'最新日期':<12} {'建议':<20}")
            print("-" * 100)
            
            for i, item in enumerate(scan_result.result_items, 1):
                stock_display = f"{item.stock_info.name}({item.stock_info.symbol})"
                print(f"{i:<4} {stock_display:<20} {item.current_price:<10.2f} "
                      f"{item.ma_value:<10.2f} {item.deviation_pct:<10.2f} "
                      f"{item.latest_date:<12} {item.recommendation:<20}")
        
        print("\n扫描完成!")
    
    def _save_results(self, scan_result: ScanResult, output_file: str):
        """保存扫描结果"""
        try:
            # 确保输出目录存在
            os.makedirs(os.path.dirname(output_file), exist_ok=True)
            
            # 转换为可序列化的格式
            result_dict = scan_result.to_dict()
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(result_dict, f, ensure_ascii=False, indent=2, default=str)
            
            print(f"\n结果已保存到: {output_file}")
            
        except Exception as e:
            print(f"\n保存结果失败: {str(e)}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='扫描现价低于均价的股票')
    parser.add_argument('--source', help='自选股来源过滤')
    parser.add_argument('--market', help='市场过滤 (us/hk/cn)')
    parser.add_argument('--no-refresh', action='store_true', help='不刷新数据')
    parser.add_argument('--force-refresh', action='store_true', help='强制刷新数据（忽略数据检查）')
    parser.add_argument('--output', help='输出文件名')
    parser.add_argument('--scan-scope', choices=['watchlist', 'all'], 
                       default='watchlist', help='扫描范围: watchlist=自选股票, all=全局股票 (默认: watchlist)')
    parser.add_argument('--ma-period', type=int, default=150, 
                       help='均价计算周期，默认150天')
    parser.add_argument('--price-type', choices=['close', 'open', 'high', 'low'], 
                       default='close', help='价格类型，默认收盘价')
    parser.add_argument('--deviation-threshold', type=float, 
                       help='偏离阈值（负数，如-5.0表示低于均价5%%以上）')
    
    args = parser.parse_args()
    
    # 创建扫描器
    scanner = PriceBelowMAScanCommand()
    
    try:
        # 执行扫描
        result = scanner.execute(
            source=args.source,
            market=args.market,
            refresh_data=not args.no_refresh,
            force_refresh=args.force_refresh,
            output_file=args.output,
            scan_scope=args.scan_scope,
            ma_period=args.ma_period,
            price_type=args.price_type,
            deviation_threshold=args.deviation_threshold
        )
        
    except KeyboardInterrupt:
        print("\n扫描被用户中断")
    except Exception as e:
        print(f"\n扫描失败: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
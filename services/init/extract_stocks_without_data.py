#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
提取没有日线数据的自选股票列表

该脚本用于从自选股列表中提取出没有对应日线数据的股票，
帮助识别需要初始化数据的股票。
"""

import sys
import os
from typing import List, Dict, Any, Tuple
from datetime import datetime
import json

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))


from config.database import DatabaseManager
from repositories.watchlist_repository import WatchlistRepository
from repositories.stock_repository import DailyStockRepository
from core.models import Watchlist, WatchlistItemDTO


class StockDataExtractor:
    """股票数据提取器"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
        self.watchlist_repo = WatchlistRepository(self.db_manager)
        self.stock_repo = DailyStockRepository(self.db_manager)
    
    def get_all_watchlist_stocks(self, source: str = None, market: str = None) -> List[Watchlist]:
        """获取所有自选股票
        
        Args:
            source: 数据源过滤 (可选)
            market: 市场过滤 (可选)
            
        Returns:
            List[Watchlist]: 自选股票列表
        """
        try:
            stocks = self.watchlist_repo.get_watchlist(
                source=source,
                market=market,
                is_active=True  # 只获取激活的股票
            )
            print(f"找到 {len(stocks)} 只自选股票")
            return stocks
        except Exception as e:
            print(f"获取自选股票列表失败: {e}")
            return []
    
    def check_stock_has_data(self, symbol: str, market: str) -> Dict[str, Any]:
        """检查股票是否有日线数据
        
        Args:
            symbol: 股票代码
            market: 市场
            
        Returns:
            Dict[str, Any]: 包含数据状态的字典
        """
        try:
            # 获取数据摘要
            summary = self.stock_repo.get_data_summary(symbol, market)
            
            has_data = summary.get('total_records', 0) > 0
            
            # 转换日期对象为字符串
            latest_date = summary.get('latest_date')
            earliest_date = summary.get('earliest_date')
            
            return {
                'symbol': symbol,
                'market': market,
                'has_data': has_data,
                'total_records': summary.get('total_records', 0),
                'latest_date': latest_date.isoformat() if latest_date else None,
                'earliest_date': earliest_date.isoformat() if earliest_date else None,
                'days_behind': summary.get('days_behind', 0)
            }
        except Exception as e:
            print(f"检查股票 {symbol}:{market} 数据状态失败: {e}")
            return {
                'symbol': symbol,
                'market': market,
                'has_data': False,
                'error': str(e)
            }
    
    def extract_stocks_without_data(self, 
                                  source: str = None, 
                                  market: str = None) -> Tuple[List[Dict], List[Dict]]:
        """提取没有日线数据的自选股票
        
        Args:
            source: 数据源过滤 (可选)
            market: 市场过滤 (可选)
            
        Returns:
            Tuple[List[Dict], List[Dict]]: (没有数据的股票列表, 有数据的股票列表)
        """
        print("开始提取没有日线数据的自选股票...")
        print("=" * 60)
        
        # 获取所有自选股票
        watchlist_stocks = self.get_all_watchlist_stocks(source, market)
        
        if not watchlist_stocks:
            print("没有找到自选股票")
            return [], []
        
        stocks_without_data = []
        stocks_with_data = []
        
        print(f"\n检查 {len(watchlist_stocks)} 只股票的数据状态...")
        
        for i, stock in enumerate(watchlist_stocks, 1):
            print(f"\r进度: {i}/{len(watchlist_stocks)} - {stock.symbol}:{stock.market}", end="", flush=True)
            
            # 检查股票数据状态
            data_status = self.check_stock_has_data(stock.symbol, stock.market)
            
            # 添加自选股信息
            stock_info = {
                'symbol': stock.symbol,
                'name': stock.name,
                'market': stock.market,
                'source': stock.source,
                'category': stock.category,
                'notes': stock.notes,
                'data_status': data_status
            }
            
            if data_status['has_data']:
                stocks_with_data.append(stock_info)
            else:
                stocks_without_data.append(stock_info)
        
        print("\n\n检查完成!")
        print(f"有数据的股票: {len(stocks_with_data)} 只")
        print(f"没有数据的股票: {len(stocks_without_data)} 只")
        
        return stocks_without_data, stocks_with_data
    
    def save_results_to_file(self, 
                           stocks_without_data: List[Dict], 
                           stocks_with_data: List[Dict],
                           output_dir: str = None):
        """保存结果到文件
        
        Args:
            stocks_without_data: 没有数据的股票列表
            stocks_with_data: 有数据的股票列表
            output_dir: 输出目录 (可选)
        """
        if output_dir is None:
            output_dir = os.path.join(
                os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                'data', 'exports'
            )
        
        # 确保输出目录存在
        os.makedirs(output_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # 保存没有数据的股票列表
        without_data_file = os.path.join(output_dir, f'stocks_without_data_{timestamp}.json')
        with open(without_data_file, 'w', encoding='utf-8') as f:
            json.dump({
                'timestamp': datetime.now().isoformat(),
                'total_count': len(stocks_without_data),
                'stocks': stocks_without_data
            }, f, ensure_ascii=False, indent=2)
        
        # 保存有数据的股票列表
        with_data_file = os.path.join(output_dir, f'stocks_with_data_{timestamp}.json')
        with open(with_data_file, 'w', encoding='utf-8') as f:
            json.dump({
                'timestamp': datetime.now().isoformat(),
                'total_count': len(stocks_with_data),
                'stocks': stocks_with_data
            }, f, ensure_ascii=False, indent=2)
        
        # 生成简化的CSV格式（只包含没有数据的股票）
        csv_file = os.path.join(output_dir, f'stocks_without_data_{timestamp}.csv')
        with open(csv_file, 'w', encoding='utf-8') as f:
            f.write('symbol,name,market,source,category\n')
            for stock in stocks_without_data:
                f.write(f"{stock['symbol']},{stock['name']},{stock['market']},{stock['source']},{stock['category']}\n")
        
        print(f"\n结果已保存到:")
        print(f"  没有数据的股票 (JSON): {without_data_file}")
        print(f"  有数据的股票 (JSON): {with_data_file}")
        print(f"  没有数据的股票 (CSV): {csv_file}")
    
    def print_summary(self, stocks_without_data: List[Dict], stocks_with_data: List[Dict]):
        """打印统计摘要"""
        print("\n" + "=" * 60)
        print("统计摘要")
        print("=" * 60)
        
        # 按市场统计
        markets_without = {}
        markets_with = {}
        
        for stock in stocks_without_data:
            market = stock['market']
            markets_without[market] = markets_without.get(market, 0) + 1
        
        for stock in stocks_with_data:
            market = stock['market']
            markets_with[market] = markets_with.get(market, 0) + 1
        
        print("\n按市场统计:")
        all_markets = set(markets_without.keys()) | set(markets_with.keys())
        for market in sorted(all_markets):
            without_count = markets_without.get(market, 0)
            with_count = markets_with.get(market, 0)
            total = without_count + with_count
            print(f"  {market.upper()}: 总计 {total} 只, 有数据 {with_count} 只, 无数据 {without_count} 只")
        
        # 按数据源统计
        sources_without = {}
        sources_with = {}
        
        for stock in stocks_without_data:
            source = stock['source']
            sources_without[source] = sources_without.get(source, 0) + 1
        
        for stock in stocks_with_data:
            source = stock['source']
            sources_with[source] = sources_with.get(source, 0) + 1
        
        print("\n按数据源统计:")
        all_sources = set(sources_without.keys()) | set(sources_with.keys())
        for source in sorted(all_sources):
            without_count = sources_without.get(source, 0)
            with_count = sources_with.get(source, 0)
            total = without_count + with_count
            print(f"  {source}: 总计 {total} 只, 有数据 {with_count} 只, 无数据 {without_count} 只")
        
        if stocks_without_data:
            print("\n没有数据的股票列表:")
            for stock in stocks_without_data[:10]:  # 只显示前10只
                print(f"  {stock['symbol']} ({stock['name']}) - {stock['market'].upper()} - {stock['source']}")
            
            if len(stocks_without_data) > 10:
                print(f"  ... 还有 {len(stocks_without_data) - 10} 只股票")


def main():
    """主函数"""
    print("提取没有日线数据的自选股票列表")
    print("=" * 60)
    
    extractor = StockDataExtractor()
    
    # 提取所有没有数据的股票
    stocks_without_data, stocks_with_data = extractor.extract_stocks_without_data()
    
    # 打印统计摘要
    extractor.print_summary(stocks_without_data, stocks_with_data)
    
    # 保存结果到文件
    extractor.save_results_to_file(stocks_without_data, stocks_with_data)
    
    print("\n提取完成!")


if __name__ == '__main__':
    main()
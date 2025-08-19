#!/usr/bin/env python3
# Vegas通道股票扫描工具

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))


import argparse
import json
from datetime import datetime
from typing import List, Dict, Any
import logging

from indicators.vegas_channel import VegasChannelIndicator
from repositories.watchlist_repository import WatchlistRepository
from repositories.a_stock_market_repository import AStockMarketRepository
from config.database import DatabaseManager
from utils.format_utils import format_number, format_percentage
from core.exceptions import StockAnalysisException

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def scan_vegas_channel(args):
    """扫描Vegas通道股票"""
    
    # 创建指标实例
    indicator = VegasChannelIndicator()
    
    # 准备扫描参数
    scan_params = {
        'fast_ma1': args.fast_ma1,
        'fast_ma2': args.fast_ma2,
        'slow_ma1': args.slow_ma1,
        'slow_ma2': args.slow_ma2,
        'channel_type': args.channel_type,
        'price_type': args.price_type
    }
    
    print(f"Vegas通道扫描参数:")
    print(f"  快速通道: {args.fast_ma1}日 - {args.fast_ma2}日")
    print(f"  慢速通道: {args.slow_ma1}日 - {args.slow_ma2}日")
    print(f"  通道类型: {args.channel_type}")
    print(f"  价格类型: {args.price_type}")
    print(f"  扫描范围: {'自选股' if args.scope == 'watchlist' else '全市场'}")
    print("-" * 60)
    
    # 获取股票列表
    stocks_to_scan = []
    
    if args.scope == 'watchlist':
        # 扫描自选股
        try:
            db_manager = DatabaseManager()
            watchlist_repo = WatchlistRepository(db_manager)
            watchlist_items = watchlist_repo.get_watchlist()
            
            if not watchlist_items:
                print("自选股列表为空")
                return
            
            stocks_to_scan = [(item.symbol, item.name) for item in watchlist_items]
            print(f"从自选股中获取到 {len(stocks_to_scan)} 只股票")
            
        except Exception as e:
            print(f"获取自选股列表失败: {e}")
            return
    else:
        # 扫描全市场
        try:
            db_manager = DatabaseManager()
            market_repo = AStockMarketRepository(db_manager)
            all_stocks = market_repo.get_all_stocks()
            
            if not all_stocks:
                print("市场股票列表为空")
                return
            
            stocks_to_scan = [(stock.symbol, stock.name) for stock in all_stocks]
            print(f"从全市场获取到 {len(stocks_to_scan)} 只股票")
            
        except Exception as e:
            print(f"获取市场股票列表失败: {e}")
            return
    
    # 开始扫描
    matched_stocks = []
    failed_count = 0
    
    print(f"\n开始扫描...")
    
    for i, (symbol, name) in enumerate(stocks_to_scan, 1):
        try:
            # 显示进度
            if i % 50 == 0 or i == len(stocks_to_scan):
                print(f"进度: {i}/{len(stocks_to_scan)} ({i/len(stocks_to_scan)*100:.1f}%)")
            
            # 分析股票
            result = indicator.analyze_stock(symbol, **scan_params)
            
            # 检查是否符合条件
            if result['signal']:
                stock_info = {
                    'symbol': symbol,
                    'name': name,
                    'current_price': result['current_price'],
                    'latest_date': result['latest_date'].strftime('%Y-%m-%d'),
                    'signal_description': result['signal_description'],
                    'recommendation': indicator.get_recommendation(result),
                    'fast_channel': result['fast_channel'],
                    'slow_channel': result['slow_channel'],
                    'parameters': result['parameters']
                }
                matched_stocks.append(stock_info)
                
        except Exception as e:
            failed_count += 1
            if args.verbose:
                logger.warning(f"分析股票 {symbol} {name} 失败: {str(e)}")
    
    # 输出结果
    print(f"\n扫描完成!")
    print(f"总计扫描: {len(stocks_to_scan)} 只股票")
    print(f"扫描失败: {failed_count} 只股票")
    print(f"符合条件: {len(matched_stocks)} 只股票")
    print("=" * 60)
    
    if matched_stocks:
        # 按信号强度排序（同时踩入双通道的排在前面）
        def sort_key(stock):
            fast_in = stock['fast_channel']['in_channel']
            slow_in = stock['slow_channel']['in_channel']
            if fast_in and slow_in:
                return 0  # 双通道
            elif fast_in:
                return 1  # 快速通道
            elif slow_in:
                return 2  # 慢速通道
            else:
                return 3  # 其他
        
        matched_stocks.sort(key=sort_key)
        
        # 显示结果
        for i, stock in enumerate(matched_stocks, 1):
            print(f"{i}. {stock['symbol']} {stock['name']}")
            print(f"   当前价格: {format_number(stock['current_price'])} ({stock['latest_date']})")
            print(f"   信号状态: {stock['signal_description']}")
            print(f"   投资建议: {stock['recommendation']}")
            
            # 显示通道详情
            if stock['fast_channel']['in_channel']:
                fast = stock['fast_channel']
                print(f"   快速通道: {format_number(fast['lower'])} - {format_number(fast['upper'])} (位置: {format_percentage(fast['position_pct']/100)})")
            
            if stock['slow_channel']['in_channel']:
                slow = stock['slow_channel']
                print(f"   慢速通道: {format_number(slow['lower'])} - {format_number(slow['upper'])} (位置: {format_percentage(slow['position_pct']/100)})")
            
            print()
        
        # 保存结果到文件
        if args.output:
            try:
                output_data = {
                    'scan_time': datetime.now().isoformat(),
                    'scan_parameters': scan_params,
                    'scan_scope': args.scope,
                    'total_scanned': len(stocks_to_scan),
                    'total_failed': failed_count,
                    'total_matched': len(matched_stocks),
                    'matched_stocks': matched_stocks
                }
                
                with open(args.output, 'w', encoding='utf-8') as f:
                    json.dump(output_data, f, ensure_ascii=False, indent=2, default=str)
                
                print(f"结果已保存到: {args.output}")
                
            except Exception as e:
                print(f"保存结果失败: {e}")
    else:
        print("没有找到符合条件的股票")

def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='Vegas通道股票扫描工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 使用默认参数扫描自选股
  python scan_vegas_channel.py
  
  # 扫描全市场，使用自定义快速通道参数
  python scan_vegas_channel.py --scope all --fast-ma1 89 --fast-ma2 144
  
  # 只扫描快速通道，保存结果到文件
  python scan_vegas_channel.py --channel-type fast --output vegas_results.json
  
  # 只扫描慢速通道
  python scan_vegas_channel.py --channel-type slow --slow-ma1 377 --slow-ma2 576
        """
    )
    
    # 基本参数
    parser.add_argument('--scope', choices=['watchlist', 'all'], default='watchlist',
                       help='扫描范围: watchlist(自选股) 或 all(全市场), 默认: watchlist')
    
    parser.add_argument('--output', '-o', type=str,
                       help='输出文件路径 (JSON格式)')
    
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='显示详细日志')
    
    # Vegas通道参数
    parser.add_argument('--fast-ma1', type=int, default=144,
                       help='快速通道第一条均线周期, 默认: 144')
    
    parser.add_argument('--fast-ma2', type=int, default=169,
                       help='快速通道第二条均线周期, 默认: 169')
    
    parser.add_argument('--slow-ma1', type=int, default=576,
                       help='慢速通道第一条均线周期, 默认: 576')
    
    parser.add_argument('--slow-ma2', type=int, default=676,
                       help='慢速通道第二条均线周期, 默认: 676')
    
    parser.add_argument('--channel-type', choices=['fast', 'slow', 'both'], default='both',
                       help='通道类型: fast(快速), slow(慢速), both(双通道), 默认: both')
    
    parser.add_argument('--price-type', choices=['open', 'high', 'low', 'close'], default='close',
                       help='价格类型, 默认: close')
    
    args = parser.parse_args()
    
    # 参数验证
    if args.fast_ma1 <= 0 or args.fast_ma2 <= 0 or args.slow_ma1 <= 0 or args.slow_ma2 <= 0:
        print("错误: 所有均线周期必须大于0")
        return
    
    if args.fast_ma1 >= args.fast_ma2:
        print("错误: 快速通道第二条均线周期必须大于第一条")
        return
    
    if args.slow_ma1 >= args.slow_ma2:
        print("错误: 慢速通道第二条均线周期必须大于第一条")
        return
    
    # 设置日志级别
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        scan_vegas_channel(args)
    except KeyboardInterrupt:
        print("\n扫描被用户中断")
    except Exception as e:
        print(f"扫描过程中发生错误: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()

if __name__ == '__main__':
    main()
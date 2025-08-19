#!/usr/bin/env python3
# Vegas通道指标使用示例

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from indicators.vegas_channel import VegasChannelIndicator
from repositories.watchlist_repository import WatchlistRepository
from config.database import DatabaseManager
from utils.format_utils import format_number, format_percentage
from core.exceptions import StockAnalysisException
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def main():
    """Vegas通道指标使用示例"""
    
    # 创建指标实例
    indicator = VegasChannelIndicator()
    
    print("=" * 60)
    print(f"指标名称: {indicator.name}")
    print(f"指标描述: {indicator.description}")
    print("=" * 60)
    
    # 示例1: 分析单只股票 - 使用默认参数
    print("\n1. 单只股票分析 - 默认参数")
    print("-" * 40)
    
    try:
        symbol = "000001"  # 平安银行
        result = indicator.analyze_stock(symbol)
        
        print(f"股票代码: {result['symbol']}")
        print(f"股票名称: {result.get('stock_name', 'N/A')}")
        print(f"最新日期: {result['latest_date']}")
        print(f"当前价格: {format_number(result['current_price'])}")
        print(f"信号状态: {result['signal_description']}")
        print(f"投资建议: {indicator.get_recommendation(result)}")
        
        # 显示快速通道信息
        fast = result['fast_channel']
        print(f"\n快速通道 ({result['parameters']['fast_ma1']},{result['parameters']['fast_ma2']})日:")
        print(f"  上沿: {format_number(fast['upper'])}")
        print(f"  下沿: {format_number(fast['lower'])}")
        print(f"  通道宽度: {format_number(fast['width'])}")
        print(f"  是否在通道内: {'是' if fast['in_channel'] else '否'}")
        if fast['in_channel']:
            print(f"  通道内位置: {format_percentage(fast['position_pct']/100)}")
        
        # 显示慢速通道信息
        slow = result['slow_channel']
        print(f"\n慢速通道 ({result['parameters']['slow_ma1']},{result['parameters']['slow_ma2']})日:")
        print(f"  上沿: {format_number(slow['upper'])}")
        print(f"  下沿: {format_number(slow['lower'])}")
        print(f"  通道宽度: {format_number(slow['width'])}")
        print(f"  是否在通道内: {'是' if slow['in_channel'] else '否'}")
        if slow['in_channel']:
            print(f"  通道内位置: {format_percentage(slow['position_pct']/100)}")
        
    except StockAnalysisException as e:
        print(f"分析失败: {e}")
    
    # 示例2: 自定义参数分析
    print("\n\n2. 自定义参数分析")
    print("-" * 40)
    
    try:
        symbol = "000002"  # 万科A
        # 使用自定义的Vegas通道参数
        custom_params = {
            'fast_ma1': 89,
            'fast_ma2': 144,
            'slow_ma1': 377,
            'slow_ma2': 576,
            'channel_type': 'both',
            'price_type': 'close'
        }
        
        result = indicator.analyze_stock(symbol, **custom_params)
        
        print(f"股票代码: {result['symbol']}")
        print(f"股票名称: {result.get('stock_name', 'N/A')}")
        print(f"分析参数: 快速({custom_params['fast_ma1']},{custom_params['fast_ma2']}) 慢速({custom_params['slow_ma1']},{custom_params['slow_ma2']})")
        print(f"当前价格: {format_number(result['current_price'])}")
        print(f"信号状态: {result['signal_description']}")
        print(f"投资建议: {indicator.get_recommendation(result)}")
        
    except StockAnalysisException as e:
        print(f"分析失败: {e}")
    
    # 示例3: 多参数组合分析
    print("\n\n3. 多参数组合分析")
    print("-" * 40)
    
    try:
        symbol = "000858"  # 五粮液
        
        # 定义多个参数组合
        fast_periods = [(89, 144), (144, 169), (55, 89)]
        slow_periods = [(377, 576), (576, 676), (233, 377)]
        
        results = indicator.analyze_multiple_periods(
            symbol, 
            fast_periods=fast_periods,
            slow_periods=slow_periods
        )
        
        print(f"股票代码: {symbol}")
        print(f"分析了 {len(results)} 种参数组合:\n")
        
        for i, result in enumerate(results, 1):
            print(f"{i}. {result['analysis_type']}")
            print(f"   信号: {result['signal_description']}")
            if result['signal']:
                print(f"   建议: {indicator.get_recommendation(result)}")
            print()
        
    except StockAnalysisException as e:
        print(f"多参数分析失败: {e}")
    
    # 示例4: 批量股票筛选
    print("\n\n4. 批量股票筛选")
    print("-" * 40)
    
    try:
        # 获取自选股列表
        db_manager = DatabaseManager()
        watchlist_repo = WatchlistRepository(db_manager)
        watchlist_items = watchlist_repo.get_watchlist()
        
        if not watchlist_items:
            print("自选股列表为空")
            return
        
        # 取前10只股票进行筛选
        watchlist = watchlist_items[:10]
        
        print(f"正在筛选 {len(watchlist)} 只股票...\n")
        
        # 筛选参数
        filter_params = {
            'fast_ma1': 144,
            'fast_ma2': 169,
            'slow_ma1': 576,
            'slow_ma2': 676,
            'channel_type': 'both'
        }
        
        matched_stocks = []
        
        for stock in watchlist:
            try:
                result = indicator.analyze_stock(stock.symbol, **filter_params)
                
                if result['signal']:
                    matched_stocks.append({
                        'symbol': stock.symbol,
                        'name': stock.name,
                        'signal_desc': result['signal_description'],
                        'current_price': result['current_price'],
                        'recommendation': indicator.get_recommendation(result)
                    })
                    
            except Exception as e:
                logger.warning(f"筛选股票 {stock.symbol} 失败: {str(e)}")
        
        print(f"筛选结果: 找到 {len(matched_stocks)} 只符合条件的股票\n")
        
        if matched_stocks:
            for i, stock in enumerate(matched_stocks, 1):
                print(f"{i}. {stock['symbol']} {stock['name']}")
                print(f"   当前价格: {format_number(stock['current_price'])}")
                print(f"   信号状态: {stock['signal_desc']}")
                print(f"   投资建议: {stock['recommendation']}")
                print()
        else:
            print("没有找到符合条件的股票")
            
    except Exception as e:
        print(f"批量筛选失败: {str(e)}")
    
    # 示例5: 只分析快速通道
    print("\n\n5. 只分析快速通道")
    print("-" * 40)
    
    try:
        symbol = "600519"  # 贵州茅台
        
        result = indicator.analyze_stock(symbol, channel_type='fast')
        
        print(f"股票代码: {result['symbol']}")
        print(f"股票名称: {result.get('stock_name', 'N/A')}")
        print(f"当前价格: {format_number(result['current_price'])}")
        print(f"快速通道信号: {result['signal_description']}")
        
        if result['signal']:
            fast = result['fast_channel']
            print(f"通道上沿: {format_number(fast['upper'])}")
            print(f"通道下沿: {format_number(fast['lower'])}")
            print(f"通道内位置: {format_percentage(fast['position_pct']/100)}")
            print(f"投资建议: {indicator.get_recommendation(result)}")
        
    except StockAnalysisException as e:
        print(f"快速通道分析失败: {e}")

if __name__ == "__main__":
    main()
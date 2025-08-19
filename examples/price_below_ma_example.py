#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
现价低于均价指标使用示例

本示例展示如何使用PriceBelowMAIndicator来筛选现价低于指定日期均价的股票。
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from indicators.price_below_ma import PriceBelowMAIndicator
from repositories.watchlist_repository import WatchlistRepository
from repositories.a_stock_market_repository import AStockMarketRepository
from config.database import DatabaseManager
import pandas as pd
from datetime import datetime


def example_single_stock():
    """单只股票分析示例"""
    print("=" * 60)
    print("单只股票分析示例")
    print("=" * 60)
    
    # 创建指标实例
    indicator = PriceBelowMAIndicator()
    
    # 分析单只股票（以平安银行为例）
    symbol = "000001"
    market = "cn"
    
    try:
        # 分析150日均价
        result = indicator.analyze_stock(symbol, market, ma_period=150)
        
        print(f"股票: {symbol} ({market})")
        print(f"指标: {indicator.name}")
        print(f"分析时间: {result['analysis_time']}")
        print(f"数据范围: {result['data_range']['start_date']} ~ {result['data_range']['end_date']}")
        print(f"总记录数: {result['data_range']['total_records']}")
        print()
        
        print("分析结果:")
        print(f"  信号: {'✓' if result['signal'] else '✗'} ({result['reason']})")
        print(f"  现价: {result['current_price']:.2f}")
        print(f"  150日均价: {result['ma_value']:.2f}")
        print(f"  偏离程度: {result['deviation_pct']:.2f}%")
        print(f"  最新日期: {result['latest_date']}")
        print()
        
        print("历史统计:")
        stats = result['statistics']
        print(f"  低于均价天数: {stats['below_ma_count']}")
        print(f"  有效数据天数: {stats['total_valid_count']}")
        print(f"  低于均价比例: {stats['below_ma_ratio_pct']}%")
        print()
        
        # 获取投资建议
        recommendation = indicator.get_recommendation(result)
        print(f"投资建议: {recommendation}")
        
    except Exception as e:
        print(f"分析失败: {str(e)}")


def example_multiple_periods():
    """多周期分析示例"""
    print("\n" + "=" * 60)
    print("多周期分析示例")
    print("=" * 60)
    
    # 创建指标实例
    indicator = PriceBelowMAIndicator()
    
    # 分析多个周期（以招商银行为例）
    symbol = "600036"
    market = "cn"
    
    try:
        result = indicator.analyze_multiple_periods(
            symbol, market, 
            periods=[20, 50, 150, 250],
            price_type='close'
        )
        
        print(f"股票: {symbol} ({market})")
        print(f"分析时间: {result['analysis_time']}")
        print(f"价格类型: {result['price_type']}")
        print()
        
        print("各周期分析结果:")
        print("-" * 80)
        print(f"{'周期':<10} {'信号':<6} {'现价':<10} {'均价':<10} {'偏离%':<10} {'说明':<20}")
        print("-" * 80)
        
        for period_name, period_result in result['periods'].items():
            if period_result.get('error', False):
                print(f"{period_name:<10} {'错误':<6} {'-':<10} {'-':<10} {'-':<10} {period_result['reason']:<20}")
            else:
                signal_icon = '✓' if period_result['signal'] else '✗'
                current_price = period_result.get('current_price', 0)
                ma_value = period_result.get('ma_value', 0)
                deviation = period_result.get('deviation_pct', 0)
                
                print(f"{period_name:<10} {signal_icon:<6} {current_price:<10.2f} {ma_value:<10.2f} {deviation:<10.2f} {period_result['reason']:<20}")
        
        print("-" * 80)
        print(f"总结: {result['summary']['signal_periods']}/{result['summary']['total_periods']} 个周期满足条件 ({result['summary']['signal_ratio_pct']}%)")
        
    except Exception as e:
        print(f"分析失败: {str(e)}")


def example_screen_stocks():
    """批量筛选股票示例"""
    print("\n" + "=" * 60)
    print("批量筛选股票示例")
    print("=" * 60)
    
    # 创建指标实例
    indicator = PriceBelowMAIndicator()
    
    # 获取自选股列表
    db_manager = DatabaseManager()
    watchlist_repo = WatchlistRepository(db_manager)
    
    try:
        # 获取前10只自选股进行演示
        watchlist_items = watchlist_repo.get_watchlist(market='cn')
        watchlist = watchlist_items[:10]  # 取前10只
        
        print(f"筛选条件: 现价低于150日收盘价均价")
        print(f"筛选范围: 自选股前10只")
        print()
        
        qualified_stocks = []
        
        print("筛选结果:")
        print("-" * 100)
        print(f"{'序号':<4} {'股票代码':<10} {'股票名称':<15} {'现价':<10} {'150日均价':<12} {'偏离%':<10} {'状态':<10}")
        print("-" * 100)
        
        for i, stock in enumerate(watchlist, 1):
            try:
                result = indicator.analyze_stock(
                    stock.symbol, 
                    stock.market, 
                    ma_period=150,
                    force_update=False
                )
                
                status = "✓ 符合" if result['signal'] else "✗ 不符合"
                current_price = result.get('current_price', 0)
                ma_value = result.get('ma_value', 0)
                deviation = result.get('deviation_pct', 0)
                
                print(f"{i:<4} {stock.symbol:<10} {stock.name:<15} {current_price:<10.2f} {ma_value:<12.2f} {deviation:<10.2f} {status:<10}")
                
                if result['signal']:
                    qualified_stocks.append({
                        'symbol': stock.symbol,
                        'name': stock.name,
                        'current_price': current_price,
                        'ma_value': ma_value,
                        'deviation_pct': deviation
                    })
                    
            except Exception as e:
                print(f"{i:<4} {stock.symbol:<10} {stock.name:<15} {'错误':<10} {'错误':<12} {'错误':<10} 数据不足")
        
        print("-" * 100)
        print(f"筛选完成: 共{len(qualified_stocks)}只股票符合条件")
        
        if qualified_stocks:
            print("\n符合条件的股票详情:")
            for i, stock in enumerate(qualified_stocks, 1):
                print(f"{i}. {stock['name']}({stock['symbol']}) - 现价:{stock['current_price']:.2f}, 偏离:{stock['deviation_pct']:.2f}%")
        
    except Exception as e:
        print(f"筛选失败: {str(e)}")


def example_custom_parameters():
    """自定义参数示例"""
    print("\n" + "=" * 60)
    print("自定义参数示例")
    print("=" * 60)
    
    # 创建指标实例
    indicator = PriceBelowMAIndicator()
    
    # 使用不同的参数组合
    symbol = "000002"  # 万科A
    market = "cn"
    
    test_cases = [
        {'ma_period': 20, 'price_type': 'close', 'desc': '20日收盘价均线'},
        {'ma_period': 60, 'price_type': 'close', 'desc': '60日收盘价均线'},
        {'ma_period': 120, 'price_type': 'close', 'desc': '120日收盘价均线'},
    ]
    
    print(f"股票: {symbol} ({market})")
    print()
    
    for i, case in enumerate(test_cases, 1):
        try:
            result = indicator.analyze_stock(symbol, market, **case)
            
            print(f"{i}. {case['desc']}:")
            print(f"   信号: {'✓' if result['signal'] else '✗'} ({result['reason']})")
            print(f"   现价: {result['current_price']:.2f}")
            print(f"   均价: {result['ma_value']:.2f}")
            print(f"   偏离: {result['deviation_pct']:.2f}%")
            print(f"   建议: {indicator.get_recommendation(result)}")
            print()
            
        except Exception as e:
            print(f"{i}. {case['desc']}: 分析失败 - {str(e)}")
            print()


if __name__ == "__main__":
    print("现价低于均价指标使用示例")
    print(f"运行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 运行各种示例
    example_single_stock()
    example_multiple_periods()
    example_screen_stocks()
    example_custom_parameters()
    
    print("\n" + "=" * 60)
    print("示例运行完成")
    print("=" * 60)
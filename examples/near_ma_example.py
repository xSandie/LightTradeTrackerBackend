#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
价格接近均线指标使用示例

演示如何使用 NearMAIndicator 来筛选价格在指定均线附近的股票。
支持 SMA 和 EMA 两种均线类型，支持指定容忍范围和方向。
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from indicators.ma.near_ma import NearMAIndicator
from utils.stock_info import format_stock_display
import json


def example_basic_usage():
    """基本使用示例"""
    print("=== 价格接近均线指标 - 基本使用示例 ===")
    
    indicator = NearMAIndicator()
    
    # 示例股票列表
    stocks = [
        ('000001', 'cn'),  # 平安银行
        ('000002', 'cn'),  # 万科A
        ('600036', 'cn'),  # 招商银行
        ('600519', 'cn'),  # 贵州茅台
    ]
    
    print("\n检查股票价格是否在20日SMA上下3%范围内：")
    print("-" * 80)
    
    for symbol, market in stocks:
        try:
            result = indicator.analyze_stock(
                symbol=symbol,
                market=market,
                ma_period=20,
                ma_type='SMA',
                tolerance_pct=3.0,
                direction='both'
            )
            
            display_name = format_stock_display(symbol, market)
            signal_text = "✓" if result['signal'] else "✗"
            
            print(f"{signal_text} {display_name}")
            print(f"   现价: {result['current_price']:.2f}")
            print(f"   SMA20: {result['ma_value']:.2f}")
            print(f"   偏离: {result['deviation_pct']:.2f}%")
            print(f"   结果: {result['reason']}")
            print()
            
        except Exception as e:
            print(f"✗ {format_stock_display(symbol, market)} - 分析失败: {str(e)}")
            print()


def example_ema_analysis():
    """EMA均线分析示例"""
    print("\n=== EMA均线分析示例 ===")
    
    indicator = NearMAIndicator()
    
    # 使用EMA进行分析
    symbol, market = '600036', 'cn'  # 招商银行
    
    print(f"\n分析 {format_stock_display(symbol, market)} 的EMA均线情况：")
    print("-" * 60)
    
    # 分析不同EMA周期
    periods = [10, 20, 50]
    tolerance = 2.5  # 2.5%容忍范围
    
    for period in periods:
        try:
            result = indicator.analyze_stock(
                symbol=symbol,
                market=market,
                ma_period=period,
                ma_type='EMA',
                tolerance_pct=tolerance,
                direction='both'
            )
            
            signal_text = "✓" if result['signal'] else "✗"
            print(f"{signal_text} EMA{period}: 现价 {result['current_price']:.2f}, 均线 {result['ma_value']:.2f}, 偏离 {result['deviation_pct']:.2f}%")
            
        except Exception as e:
            print(f"✗ EMA{period}: 分析失败 - {str(e)}")


def example_directional_analysis():
    """方向性分析示例"""
    print("\n=== 方向性分析示例 ===")
    
    indicator = NearMAIndicator()
    symbol, market = '000001', 'cn'  # 平安银行
    
    print(f"\n分析 {format_stock_display(symbol, market)} 在20日SMA不同方向的情况：")
    print("-" * 70)
    
    directions = [
        ('both', '上下都可以'),
        ('above', '仅上方'),
        ('below', '仅下方')
    ]
    
    for direction, desc in directions:
        try:
            result = indicator.analyze_stock(
                symbol=symbol,
                market=market,
                ma_period=20,
                ma_type='SMA',
                tolerance_pct=4.0,
                direction=direction
            )
            
            signal_text = "✓" if result['signal'] else "✗"
            print(f"{signal_text} {desc}: {result['reason']}")
            print(f"   偏离程度: {result['deviation_pct']:.2f}%")
            
        except Exception as e:
            print(f"✗ {desc}: 分析失败 - {str(e)}")
        print()


def example_multiple_periods():
    """多周期分析示例"""
    print("\n=== 多周期分析示例 ===")
    
    indicator = NearMAIndicator()
    symbol, market = '600519', 'cn'  # 贵州茅台
    
    print(f"\n分析 {format_stock_display(symbol, market)} 的多个SMA周期：")
    print("-" * 60)
    
    try:
        result = indicator.analyze_multiple_periods(
            symbol=symbol,
            market=market,
            periods=[5, 10, 20, 50, 150],
            ma_type='SMA',
            tolerance_pct=3.0,
            direction='both'
        )
        
        print(f"分析时间: {result['analysis_time'][:19]}")
        print(f"满足条件的周期: {result['summary']['signal_periods']}/{result['summary']['total_periods']}")
        print(f"满足比例: {result['summary']['signal_ratio_pct']}%")
        print()
        
        for period_name, period_result in result['periods'].items():
            if not period_result.get('error', False):
                signal_text = "✓" if period_result['signal'] else "✗"
                print(f"{signal_text} {period_name}: 偏离 {period_result['deviation_pct']:.2f}%")
            else:
                print(f"✗ {period_name}: {period_result['reason']}")
        
        # 显示建议
        print("\n投资建议:")
        for period_name, period_result in result['periods'].items():
            if period_result.get('signal', False) and not period_result.get('error', False):
                recommendation = indicator.get_recommendation(period_result)
                print(f"  {period_name}: {recommendation}")
                
    except Exception as e:
        print(f"多周期分析失败: {str(e)}")


def example_target_date_analysis():
    """指定日期分析示例"""
    print("\n=== 指定日期分析示例 ===")
    
    indicator = NearMAIndicator()
    symbol, market = '000002', 'cn'  # 万科A
    
    print(f"\n分析 {format_stock_display(symbol, market)} 在指定日期的均线情况：")
    print("-" * 60)
    
    # 分析不同日期
    target_dates = ['2024-01-15', '2024-06-15', '2024-12-01']
    
    for target_date in target_dates:
        try:
            result = indicator.analyze_stock(
                symbol=symbol,
                market=market,
                ma_period=20,
                ma_type='SMA',
                tolerance_pct=5.0,
                direction='both',
                target_date=target_date
            )
            
            signal_text = "✓" if result['signal'] else "✗"
            print(f"{signal_text} {result['target_date']}: 价格 {result['current_price']:.2f}, SMA20 {result['ma_value']:.2f}, 偏离 {result['deviation_pct']:.2f}%")
            
        except Exception as e:
            print(f"✗ {target_date}: 分析失败 - {str(e)}")


def example_weekly_monthly_analysis():
    """周线和月线分析示例"""
    print("\n=== 周线和月线分析示例 ===")
    
    indicator = NearMAIndicator()
    symbol, market = '600036', 'cn'  # 招商银行
    
    print(f"\n分析 {format_stock_display(symbol, market)} 的周线和月线均线：")
    print("-" * 60)
    
    timeframes = [
        ('D', '日线', 20),
        ('W', '周线', 10),
        ('M', '月线', 6)
    ]
    
    for timeframe, desc, period in timeframes:
        try:
            result = indicator.analyze_stock(
                symbol=symbol,
                market=market,
                ma_period=period,
                ma_type='SMA',
                timeframe=timeframe,
                tolerance_pct=4.0,
                direction='both'
            )
            
            signal_text = "✓" if result['signal'] else "✗"
            print(f"{signal_text} {desc}SMA{period}: 偏离 {result['deviation_pct']:.2f}% - {result['reason']}")
            
        except Exception as e:
            print(f"✗ {desc}SMA{period}: 分析失败 - {str(e)}")


def main():
    """主函数"""
    print("价格接近均线指标 (NearMAIndicator) 使用示例")
    print("=" * 80)
    
    try:
        # 基本使用示例
        example_basic_usage()
        
        # EMA分析示例
        example_ema_analysis()
        
        # 方向性分析示例
        example_directional_analysis()
        
        # 多周期分析示例
        example_multiple_periods()
        
        # 指定日期分析示例
        example_target_date_analysis()
        
        # 周线和月线分析示例
        example_weekly_monthly_analysis()
        
        print("\n=== 示例运行完成 ===")
        
    except Exception as e:
        print(f"\n运行示例时发生错误: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
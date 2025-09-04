#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
两日涨幅检测指标使用示例

演示如何使用TwoDayGainIndicator来检测股票的两日涨幅。
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
from datetime import datetime, timedelta
from indicators.two_day_gain import TwoDayGainIndicator


def example_with_stock_data():
    """
    使用真实股票数据的示例
    """
    print("=== 使用真实股票数据测试两日涨幅检测指标 ===")
    
    # 创建指标实例
    indicator = TwoDayGainIndicator()
    
    try:
        # 分析指定股票（以平安银行为例）
        result = indicator.analyze_stock(
            symbol='000001',
            market='cn',
            target_gain_pct=9.5  # 检测是否有9.5%的涨幅
        )
        
        print(f"\n股票分析结果:")
        print(f"股票代码: {result.get('symbol', 'N/A')}")
        print(f"指标名称: {result.get('indicator_name', 'N/A')}")
        print(f"分析时间: {result.get('analysis_time', 'N/A')}")
        print(f"数据范围: {result.get('data_range', {}).get('start_date', 'N/A')} ~ {result.get('data_range', {}).get('end_date', 'N/A')}")
        print(f"总记录数: {result.get('data_range', {}).get('total_records', 'N/A')}")
        
        print(f"\n涨幅检测结果:")
        print(f"是否达到目标涨幅: {'是' if result.get('meets_target_gain', False) else '否'}")
        print(f"目标涨幅: {result.get('target_gain_pct', 0):.2f}%")
        print(f"实际涨幅: {result.get('actual_gain_pct', 0):.2f}%")
        print(f"涨幅金额: {result.get('gain_amount', 0):.2f}元")
        print(f"前一日收盘价: {result.get('prev_close', 0):.2f}元 ({result.get('prev_date', 'N/A')})")
        print(f"当前日收盘价: {result.get('curr_close', 0):.2f}元 ({result.get('curr_date', 'N/A')})")
        print(f"信号强度: {result.get('signal_strength', 0):.2f}")
        print(f"投资建议: {result.get('recommendation', 'N/A')}")
        
        if result.get('error', False):
            print(f"错误信息: {result.get('reason', 'N/A')}")
            
    except Exception as e:
        print(f"分析股票时发生错误: {str(e)}")


def example_with_mock_data():
    """
    使用模拟数据的示例
    """
    print("\n=== 使用模拟数据测试两日涨幅检测指标 ===")
    
    # 创建指标实例
    indicator = TwoDayGainIndicator()
    
    # 创建模拟的两日价格数据
    dates = pd.date_range(start='2025-01-20', periods=2, freq='D')
    mock_data = pd.DataFrame({
        'close': [10.00, 11.00],  # 第二天涨幅10%
        'open': [9.95, 10.95],
        'high': [10.20, 11.20],
        'low': [9.90, 10.90],
        'volume': [1000000, 1200000]
    }, index=dates)
    
    print(f"\n模拟数据:")
    print(mock_data)
    
    # 测试不同的目标涨幅
    target_gains = [5.0, 9.5, 10.0, 15.0]
    
    for target_gain in target_gains:
        print(f"\n--- 目标涨幅: {target_gain}% ---")
        result = indicator.calculate(mock_data, target_gain_pct=target_gain)
        
        print(f"是否达到目标涨幅: {'是' if result.get('meets_target_gain', False) else '否'}")
        print(f"实际涨幅: {result.get('actual_gain_pct', 0):.2f}%")
        print(f"涨幅金额: {result.get('gain_amount', 0):.2f}元")
        print(f"信号强度: {result.get('signal_strength', 0):.2f}")
        print(f"投资建议: {result.get('recommendation', 'N/A')}")


def example_direct_analysis():
    """
    直接分析两个价格的示例
    """
    print("\n=== 直接分析两个价格的示例 ===")
    
    # 创建指标实例
    indicator = TwoDayGainIndicator()
    
    # 测试不同的价格组合
    test_cases = [
        (10.00, 10.95, "涨幅9.5%"),
        (10.00, 11.00, "涨幅10%"),
        (10.00, 12.00, "涨幅20%"),
        (10.00, 9.50, "跌幅5%"),
        (10.00, 10.50, "涨幅5%")
    ]
    
    for prev_price, curr_price, description in test_cases:
        print(f"\n--- {description} ---")
        result = indicator.analyze_two_days(
            prev_close=prev_price,
            curr_close=curr_price,
            target_gain_pct=9.5
        )
        
        print(f"前一日收盘价: {result.get('prev_close', 0):.2f}元")
        print(f"当前日收盘价: {result.get('curr_close', 0):.2f}元")
        print(f"是否达到目标涨幅: {'是' if result.get('meets_target_gain', False) else '否'}")
        print(f"实际涨幅: {result.get('actual_gain_pct', 0):.2f}%")
        print(f"信号强度: {result.get('signal_strength', 0):.2f}")
        print(f"投资建议: {result.get('recommendation', 'N/A')}")


def main():
    """
    主函数
    """
    print("两日涨幅检测指标使用示例")
    print("=" * 50)
    
    # 运行示例
    example_with_mock_data()
    example_direct_analysis()
    example_with_stock_data()
    
    print("\n=== 示例运行完成 ===")


if __name__ == "__main__":
    main()
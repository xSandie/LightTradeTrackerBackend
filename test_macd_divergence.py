#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MACD背离指标测试脚本

测试MACD快慢线顶底背离指标的功能
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from indicators.macd_divergence import MACDDivergenceIndicator
from datetime import datetime, timedelta
import pandas as pd


def test_macd_divergence():
    """测试MACD背离指标"""
    print("=" * 60)
    print("MACD背离指标测试")
    print("=" * 60)
    
    # 创建指标实例
    indicator = MACDDivergenceIndicator()
    print(f"指标名称: {indicator.name}")
    print(f"指标描述: {indicator.description}")
    print()
    
    # 测试股票列表
    test_stocks = [
        ('000001', 'cn', '平安银行'),
        ('600036', 'cn', '招商银行'),
        ('000002', 'cn', '万科A'),
        ('600519', 'cn', '贵州茅台'),
        ('AAPL', 'us', 'Apple'),
    ]
    
    for symbol, market, name in test_stocks:
        print(f"\n分析 {symbol} ({market}) {name}...")
        print("-" * 50)
        
        try:
            # 分析股票
            results = indicator.analyze_stock(
                symbol=symbol,
                market=market,
                start_date=(datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d'),
                fast_period=12,
                slow_period=26,
                signal_period=9,
                lookback_days=90,
                peak_window=5
            )
            
            # 显示基本信息
            print(f"数据范围: {results['data_range']['start_date']} ~ {results['data_range']['end_date']}")
            print(f"数据记录: {results['data_range']['total_records']} 条")
            print()
            
            # 显示背离摘要
            summary = indicator.format_divergence_summary(results)
            print(f"背离摘要: {summary}")
            
            if results['has_divergence']:
                print(f"总背离数: {results['total_divergences']}")
                print(f"顶背离数: {results['bearish_count']}")
                print(f"底背离数: {results['bullish_count']}")
                print()
                
                # 显示最新MACD值
                latest = results['latest_macd']
                print(f"最新MACD值 ({latest['date'].strftime('%Y-%m-%d')}):")
                print(f"  MACD: {latest['macd']:.4f}")
                print(f"  信号线: {latest['signal']:.4f}")
                print(f"  柱状图: {latest['histogram']:.4f}")
                print()
                
                # 显示最近30天的背离信号
                recent_divergences = indicator.get_recent_divergences(results, days=30)
                recent_total = len(recent_divergences['bearish_divergences']) + len(recent_divergences['bullish_divergences'])
                
                if recent_total > 0:
                    print(f"最近30天背离信号 ({recent_total}个):")
                    
                    # 顶背离
                    for div in recent_divergences['bearish_divergences']:
                        print(f"  顶背离 - {div['date'].strftime('%Y-%m-%d')} (强度: {div['strength']:.2%})")
                        print(f"    价格: {div['price_peak1']['value']:.2f} -> {div['price_peak2']['value']:.2f}")
                        print(f"    MACD: {div['macd_peak1']['value']:.4f} -> {div['macd_peak2']['value']:.4f}")
                    
                    # 底背离
                    for div in recent_divergences['bullish_divergences']:
                        print(f"  底背离 - {div['date'].strftime('%Y-%m-%d')} (强度: {div['strength']:.2%})")
                        print(f"    价格: {div['price_trough1']['value']:.2f} -> {div['price_trough2']['value']:.2f}")
                        print(f"    MACD: {div['macd_trough1']['value']:.4f} -> {div['macd_trough2']['value']:.4f}")
                else:
                    print("最近30天无背离信号")
            
        except Exception as e:
            print(f"分析失败: {str(e)}")
            continue
    
    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)


def test_with_sample_data():
    """使用示例数据测试"""
    print("\n使用示例数据测试MACD背离检测...")
    print("-" * 50)
    
    # 创建示例数据（模拟顶背离情况）
    dates = pd.date_range(start='2024-01-01', periods=100, freq='D')
    
    # 模拟价格数据：后期价格更高但MACD更低（顶背离）
    np.random.seed(42)
    base_price = 100
    price_trend = np.linspace(0, 20, 100)  # 上升趋势
    noise = np.random.normal(0, 2, 100)
    close_prices = base_price + price_trend + noise
    
    # 确保价格是递增的（为了制造顶背离）
    for i in range(1, len(close_prices)):
        if close_prices[i] < close_prices[i-1]:
            close_prices[i] = close_prices[i-1] + np.random.uniform(0.1, 1.0)
    
    high_prices = close_prices + np.random.uniform(0, 2, 100)
    low_prices = close_prices - np.random.uniform(0, 2, 100)
    
    sample_data = pd.DataFrame({
        'date': dates,
        'close': close_prices,
        'high': high_prices,
        'low': low_prices,
        'volume': np.random.randint(1000000, 10000000, 100)
    })
    
    # 创建指标并计算
    indicator = MACDDivergenceIndicator()
    
    try:
        results = indicator.calculate(
            sample_data,
            fast_period=12,
            slow_period=26,
            signal_period=9,
            lookback_days=60,
            peak_window=3
        )
        
        print(f"示例数据分析结果:")
        print(f"背离摘要: {indicator.format_divergence_summary(results)}")
        
        if results['has_divergence']:
            print(f"发现 {results['total_divergences']} 个背离信号")
            print(f"顶背离: {results['bearish_count']} 个")
            print(f"底背离: {results['bullish_count']} 个")
        
        print(f"最新MACD: {results['latest_macd']['macd']:.4f}")
        print(f"最新信号线: {results['latest_macd']['signal']:.4f}")
        
    except Exception as e:
        print(f"示例数据测试失败: {str(e)}")


if __name__ == "__main__":
    import numpy as np
    
    # 运行测试
    test_macd_divergence()
    test_with_sample_data()
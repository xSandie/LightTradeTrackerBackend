#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MACD背离指标使用示例

展示如何使用MACD快慢线顶底背离指标进行股票分析
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from indicators.macd_divergence import MACDDivergenceIndicator
from datetime import datetime, timedelta
import pandas as pd


def analyze_single_stock(symbol: str, market: str, name: str = ""):
    """分析单只股票的MACD背离"""
    print(f"\n{'='*60}")
    print(f"分析 {symbol} ({market}) {name}")
    print(f"{'='*60}")
    
    # 创建指标实例
    indicator = MACDDivergenceIndicator()
    
    try:
        # 分析股票（获取最近一年的数据）
        results = indicator.analyze_stock(
            symbol=symbol,
            market=market,
            start_date=(datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d'),
            fast_period=12,      # 快线周期
            slow_period=26,      # 慢线周期
            signal_period=9,     # 信号线周期
            lookback_days=90,    # 背离检测回看天数
            peak_window=5        # 峰谷检测窗口
        )
        
        # 显示基本信息
        print(f"数据范围: {results['data_range']['start_date']} ~ {results['data_range']['end_date']}")
        print(f"数据记录: {results['data_range']['total_records']} 条")
        print()
        
        # 显示背离摘要
        summary = indicator.format_divergence_summary(results)
        print(f"📊 {summary}")
        
        if results['has_divergence']:
            print(f"\n📈 背离统计:")
            print(f"   总背离数: {results['total_divergences']}")
            print(f"   🔴 顶背离: {results['bearish_count']} 个 (看跌信号)")
            print(f"   🟢 底背离: {results['bullish_count']} 个 (看多信号)")
            
            # 显示最新MACD值
            latest = results['latest_macd']
            print(f"\n📊 最新MACD指标 ({latest['date'].strftime('%Y-%m-%d')}):")
            print(f"   MACD线: {latest['macd']:.4f}")
            print(f"   信号线: {latest['signal']:.4f}")
            print(f"   柱状图: {latest['histogram']:.4f}")
            
            # 判断当前趋势
            if latest['macd'] > latest['signal']:
                trend = "🟢 多头排列"
            else:
                trend = "🔴 空头排列"
            print(f"   当前趋势: {trend}")
            
            # 显示最近背离信号
            recent_divergences = indicator.get_recent_divergences(results, days=60)
            recent_total = len(recent_divergences['bearish_divergences']) + len(recent_divergences['bullish_divergences'])
            
            if recent_total > 0:
                print(f"\n🔍 最近60天背离信号 ({recent_total}个):")
                
                # 顶背离（看跌）
                for i, div in enumerate(recent_divergences['bearish_divergences'], 1):
                    print(f"\n   🔴 顶背离 #{i} - {div['date'].strftime('%Y-%m-%d')}")
                    print(f"      信号强度: {div['strength']:.1%}")
                    print(f"      价格变化: {div['price_peak1']['value']:.2f} → {div['price_peak2']['value']:.2f} (+{((div['price_peak2']['value']/div['price_peak1']['value'])-1)*100:.1f}%)")
                    print(f"      MACD变化: {div['macd_peak1']['value']:.4f} → {div['macd_peak2']['value']:.4f} ({((div['macd_peak2']['value']/div['macd_peak1']['value'])-1)*100:.1f}%)")
                    print(f"      📅 时间跨度: {div['price_peak1']['date'].strftime('%m-%d')} ~ {div['price_peak2']['date'].strftime('%m-%d')}")
                
                # 底背离（看多）
                for i, div in enumerate(recent_divergences['bullish_divergences'], 1):
                    print(f"\n   🟢 底背离 #{i} - {div['date'].strftime('%Y-%m-%d')}")
                    print(f"      信号强度: {div['strength']:.1%}")
                    print(f"      价格变化: {div['price_trough1']['value']:.2f} → {div['price_trough2']['value']:.2f} ({((div['price_trough2']['value']/div['price_trough1']['value'])-1)*100:.1f}%)")
                    print(f"      MACD变化: {div['macd_trough1']['value']:.4f} → {div['macd_trough2']['value']:.4f} ({((div['macd_trough2']['value']/div['macd_trough1']['value'])-1)*100:.1f}%)")
                    print(f"      📅 时间跨度: {div['price_trough1']['date'].strftime('%m-%d')} ~ {div['price_trough2']['date'].strftime('%m-%d')}")
            else:
                print(f"\n✅ 最近60天无背离信号")
            
            # 投资建议
            print(f"\n💡 投资建议:")
            if results['bearish_count'] > results['bullish_count']:
                print(f"   ⚠️  当前存在较多顶背离信号，建议谨慎操作")
            elif results['bullish_count'] > results['bearish_count']:
                print(f"   ✅ 当前存在较多底背离信号，可关注买入机会")
            else:
                print(f"   ℹ️  顶底背离信号相当，建议结合其他指标分析")
        else:
            print(f"\n✅ 未发现明显的MACD背离信号")
            
            # 显示最新MACD值
            latest = results['latest_macd']
            print(f"\n📊 最新MACD指标 ({latest['date'].strftime('%Y-%m-%d')}):")
            print(f"   MACD线: {latest['macd']:.4f}")
            print(f"   信号线: {latest['signal']:.4f}")
            print(f"   柱状图: {latest['histogram']:.4f}")
            
            if latest['macd'] > latest['signal']:
                trend = "🟢 多头排列"
            else:
                trend = "🔴 空头排列"
            print(f"   当前趋势: {trend}")
        
    except Exception as e:
        print(f"❌ 分析失败: {str(e)}")


def batch_analyze_stocks():
    """批量分析多只股票"""
    print("🚀 MACD背离指标批量分析")
    print("=" * 80)
    
    # 股票列表
    stocks = [
        ('000001', 'cn', '平安银行'),
        ('600036', 'cn', '招商银行'),
        ('000002', 'cn', '万科A'),
        ('600519', 'cn', '贵州茅台'),
        ('000858', 'cn', '五粮液'),
        ('AAPL', 'us', 'Apple'),
        ('MSFT', 'us', 'Microsoft'),
        ('TSLA', 'us', 'Tesla'),
    ]
    
    # 分析结果汇总
    summary_results = []
    
    for symbol, market, name in stocks:
        try:
            indicator = MACDDivergenceIndicator()
            results = indicator.analyze_stock(
                symbol=symbol,
                market=market,
                start_date=(datetime.now() - timedelta(days=180)).strftime('%Y-%m-%d'),
                lookback_days=60
            )
            
            # 获取最近30天的背离
            recent_divergences = indicator.get_recent_divergences(results, days=30)
            recent_bearish = len(recent_divergences['bearish_divergences'])
            recent_bullish = len(recent_divergences['bullish_divergences'])
            
            summary_results.append({
                'symbol': symbol,
                'market': market,
                'name': name,
                'total_divergences': results['total_divergences'],
                'bearish_count': results['bearish_count'],
                'bullish_count': results['bullish_count'],
                'recent_bearish': recent_bearish,
                'recent_bullish': recent_bullish,
                'latest_macd': results['latest_macd']['macd'],
                'latest_signal': results['latest_macd']['signal'],
                'trend': '🟢 多头' if results['latest_macd']['macd'] > results['latest_macd']['signal'] else '🔴 空头'
            })
            
        except Exception as e:
            print(f"❌ {symbol} ({market}) {name} 分析失败: {str(e)}")
    
    # 显示汇总结果
    print(f"\n📊 MACD背离分析汇总报告")
    print(f"{'='*100}")
    print(f"{'股票':<15} {'市场':<6} {'总背离':<8} {'顶背离':<8} {'底背离':<8} {'近30天':<10} {'当前趋势':<10} {'MACD':<10}")
    print(f"{'-'*100}")
    
    for result in summary_results:
        recent_signal = f"{result['recent_bearish']}↓{result['recent_bullish']}↑"
        print(f"{result['symbol']:<15} {result['market']:<6} {result['total_divergences']:<8} "
              f"{result['bearish_count']:<8} {result['bullish_count']:<8} {recent_signal:<10} "
              f"{result['trend']:<10} {result['latest_macd']:<10.4f}")
    
    # 筛选有价值的信号
    print(f"\n🎯 重点关注股票:")
    print(f"{'-'*50}")
    
    # 最近有底背离的股票（看多信号）
    bullish_stocks = [r for r in summary_results if r['recent_bullish'] > 0]
    if bullish_stocks:
        print(f"\n🟢 最近有底背离信号的股票 (看多):")
        for stock in bullish_stocks:
            print(f"   {stock['symbol']} ({stock['market']}) {stock['name']} - 最近{stock['recent_bullish']}个底背离")
    
    # 最近有顶背离的股票（看空信号）
    bearish_stocks = [r for r in summary_results if r['recent_bearish'] > 0]
    if bearish_stocks:
        print(f"\n🔴 最近有顶背离信号的股票 (看空):")
        for stock in bearish_stocks:
            print(f"   {stock['symbol']} ({stock['market']}) {stock['name']} - 最近{stock['recent_bearish']}个顶背离")
    
    if not bullish_stocks and not bearish_stocks:
        print(f"   ✅ 最近30天内无明显背离信号")


def main():
    """主函数"""
    print("🎯 MACD背离指标分析工具")
    print("=" * 50)
    print("1. 单股详细分析")
    print("2. 批量分析汇总")
    print("=" * 50)
    
    choice = input("请选择分析模式 (1/2): ").strip()
    
    if choice == '1':
        # 单股分析
        symbol = input("请输入股票代码: ").strip().upper()
        market = input("请输入市场 (cn/us/hk): ").strip().lower()
        name = input("请输入股票名称 (可选): ").strip()
        
        analyze_single_stock(symbol, market, name)
        
    elif choice == '2':
        # 批量分析
        batch_analyze_stocks()
        
    else:
        print("❌ 无效选择")
        return
    
    print(f"\n✅ 分析完成!")


if __name__ == "__main__":
    main()
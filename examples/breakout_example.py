#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
突破指标使用示例

演示如何使用BreakoutIndicator来检测股票的突破信号
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from indicators.breakout import BreakoutIndicator
from utils.stock_info import format_stock_display
import json


def test_breakout_indicator():
    """
    测试突破指标
    """
    print("=" * 60)
    print("突破指标测试")
    print("=" * 60)
    
    # 创建指标实例
    indicator = BreakoutIndicator()
    
    # 测试股票列表
    test_stocks = [
        ('000001', 'cn'),  # 平安银行
        ('000002', 'cn'),  # 万科A
        ('600036', 'cn'),  # 招商银行
        ('600519', 'cn'),  # 贵州茅台
    ]
    
    for symbol, market in test_stocks:
        try:
            print(f"\n分析股票: {format_stock_display(symbol, market, True)}")
            print("-" * 50)
            
            # 使用默认参数分析
            result = indicator.analyze_stock(
                symbol=symbol,
                market=market,
                consolidation_days=20,  # 20天横盘检测
                max_range_pct=10.0,     # 最大振幅10%
                breakout_days=5,        # 5天突破检测
                min_volume_ratio=1.2    # 成交量放大1.2倍
            )
            
            # 打印分析结果
            print_analysis_result(result)
            
        except Exception as e:
            print(f"分析失败: {str(e)}")
            continue
    
    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)


def print_analysis_result(result):
    """
    打印分析结果
    
    Args:
        result: 分析结果字典
    """
    print(f"分析日期: {result['analysis_date']}")
    print(f"突破信号: {'是' if result['is_breakout'] else '否'}")
    print(f"信号强度: {result['signal_strength']:.2f}")
    print(f"投资建议: {result['recommendation']}")
    
    # 横盘分析结果
    consolidation = result['consolidation']
    print(f"\n横盘分析:")
    print(f"  是否横盘: {'是' if consolidation['is_consolidating'] else '否'}")
    if consolidation['is_consolidating']:
        print(f"  振幅: {consolidation['range_pct']}%")
        print(f"  价格区间: {consolidation['low_price']} - {consolidation['high_price']}")
        print(f"  横盘期间: {consolidation['consolidation_period']}")
        print(f"  交易天数: {consolidation['trading_days']}天")
    else:
        print(f"  原因: {consolidation.get('reason', '未知')}")
    
    # 突破分析结果
    breakout = result['breakout']
    print(f"\n突破分析:")
    print(f"  是否突破: {'是' if breakout['is_breakout'] else '否'}")
    if breakout['is_breakout']:
        print(f"  价格突破: {'是' if breakout['has_price_breakout'] else '否'}")
        print(f"  成交量突破: {'是' if breakout['has_volume_breakout'] else '否'}")
        print(f"  横盘期最高价: {breakout['consolidation_high']}")
        print(f"  成交量倍数: {breakout['volume_ratio']}")
        print(f"  突破天数: {breakout['breakout_days_count']}天")
        print(f"  检测期间: {breakout['recent_period']}")
        
        # 突破详情
        if breakout['breakout_details']:
            print(f"  突破详情:")
            for detail in breakout['breakout_details']:
                print(f"    {detail['date']}: 收盘价{detail['close_price']}, "
                      f"突破{detail['breakout_amount']}({detail['breakout_pct']:.2f}%)")
    else:
        print(f"  原因: {breakout.get('reason', '未知')}")
    
    # 参数信息
    params = result['parameters']
    print(f"\n分析参数:")
    print(f"  横盘天数: {params.get('consolidation_days', 'N/A')}天")
    print(f"  最大振幅: {params.get('max_range_pct', 'N/A')}%")
    print(f"  突破天数: {params.get('breakout_days', 'N/A')}天")
    print(f"  成交量倍数: {params.get('min_volume_ratio', 'N/A')}")


def test_custom_parameters():
    """
    测试自定义参数
    """
    print("\n" + "=" * 60)
    print("自定义参数测试")
    print("=" * 60)
    
    indicator = BreakoutIndicator()
    
    # 测试不同的参数组合
    test_cases = [
        {
            'name': '严格突破（振幅5%，30天横盘）',
            'params': {
                'consolidation_days': 30,
                'max_range_pct': 5.0,
                'breakout_days': 3,
                'min_volume_ratio': 1.5
            }
        },
        {
            'name': '宽松突破（振幅15%，10天横盘）',
            'params': {
                'consolidation_days': 10,
                'max_range_pct': 15.0,
                'breakout_days': 7,
                'min_volume_ratio': 1.0
            }
        }
    ]
    
    symbol, market = '000001', 'cn'
    
    for test_case in test_cases:
        try:
            print(f"\n测试案例: {test_case['name']}")
            print("-" * 50)
            
            result = indicator.analyze_stock(
                symbol=symbol,
                market=market,
                **test_case['params']
            )
            
            print(f"突破信号: {'是' if result['is_breakout'] else '否'}")
            print(f"信号强度: {result['signal_strength']:.2f}")
            print(f"投资建议: {result['recommendation']}")
            
        except Exception as e:
            print(f"测试失败: {str(e)}")


def save_analysis_to_json():
    """
    将分析结果保存为JSON文件
    """
    print("\n" + "=" * 60)
    print("保存分析结果")
    print("=" * 60)
    
    indicator = BreakoutIndicator()
    
    try:
        result = indicator.analyze_stock(
            symbol='000001',
            market='cn',
            consolidation_days=20,
            max_range_pct=10.0,
            breakout_days=5,
            min_volume_ratio=1.2
        )
        
        # 转换numpy类型为Python原生类型
        def convert_numpy_types(obj):
            if isinstance(obj, dict):
                return {k: convert_numpy_types(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_numpy_types(v) for v in obj]
            elif hasattr(obj, 'item'):  # numpy scalar
                return obj.item()
            elif hasattr(obj, 'tolist'):  # numpy array
                return obj.tolist()
            else:
                return obj
        
        result_serializable = convert_numpy_types(result)
        
        # 保存到文件
        filename = f"breakout_analysis_{result['symbol']}_{result['analysis_date']}.json"
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(result_serializable, f, ensure_ascii=False, indent=2)
        
        print(f"分析结果已保存到: {filename}")
        
    except Exception as e:
        print(f"保存失败: {str(e)}")


if __name__ == "__main__":
    # 基础测试
    test_breakout_indicator()
    
    # 自定义参数测试
    test_custom_parameters()
    
    # 保存结果测试
    save_analysis_to_json()
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试窄幅整理指标
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from indicators.narrow_range import NarrowRangeIndicator
from config.database import DatabaseManager

def test_narrow_range():
    """测试窄幅整理指标"""
    try:
        # 初始化指标
        db_manager = DatabaseManager()
        indicator = NarrowRangeIndicator(db_manager)
        
        # 测试一个股票
        symbol = "000001"
        market = "cn"
        
        print(f"测试股票: {symbol} ({market})")
        
        # 分析股票
        result = indicator.analyze_stock(
            symbol=symbol,
            market=market,
            lookback_days=90,
            max_range_pct=10.0,
            min_trading_days=60,
            price_type='close'
        )
        
        print(f"分析结果: {result}")
        
        if result.get('signal'):
            print("✓ 符合窄幅整理条件")
        else:
            print("✗ 不符合窄幅整理条件")
            print(f"原因: {result.get('reason', '未知')}")
            
    except Exception as e:
        print(f"测试失败: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_narrow_range()
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试刷新有数据股票到最新状态的功能
"""

import sys
import os
from datetime import datetime

# 添加项目根目录到Python路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, project_root)

from config.database import db_manager
from services.stock_refresh_service import StockRefreshService

def test_refresh_existing_stocks():
    """测试刷新有数据的股票到最新状态"""
    print("=== 测试刷新有数据的股票到最新状态 ===")
    print(f"开始时间: {datetime.now()}")
    
    try:
        # 创建服务实例
        refresh_service = StockRefreshService(db_manager)
        
        # 测试1: 检查所有市场，最大落后1天
        print("\n1. 检查所有市场的股票（最大落后1天）...")
        result = refresh_service.refresh_existing_stocks_to_latest(
            max_days_behind=1,
            markets=None  # 检查所有市场
        )
        
        print(f"检查结果:")
        print(f"  - 总检查股票数: {result['total_stocks_checked']}")
        print(f"  - 需要刷新股票数: {result['stocks_need_refresh']}")
        print(f"  - 成功刷新股票数: {result['stocks_refreshed']}")
        print(f"  - 执行时间: {result['duration_seconds']:.2f} 秒")
        print(f"  - 执行状态: {'成功' if result['success'] else '失败'}")
        
        if result['errors']:
            print(f"  - 错误信息: {len(result['errors'])} 个错误")
            for error in result['errors'][:3]:  # 只显示前3个错误
                print(f"    * {error}")
        
        # 显示部分刷新结果
        if result['refresh_results']:
            print(f"\n刷新结果示例（前5个）:")
            for i, refresh_result in enumerate(result['refresh_results'][:5]):
                symbol = refresh_result.get('symbol', 'N/A')
                market = refresh_result.get('market', 'N/A')
                success = refresh_result.get('success', False)
                records_added = refresh_result.get('records_added', 0)
                records_updated = refresh_result.get('records_updated', 0)
                message = refresh_result.get('message', '')
                
                print(f"  {i+1}. {symbol} ({market}): {'成功' if success else '失败'}")
                print(f"     新增: {records_added}, 更新: {records_updated}")
                if message:
                    print(f"     消息: {message}")
        
        # 测试2: 只检查特定市场，最大落后3天
        print("\n\n2. 检查特定市场的股票（US市场，最大落后3天）...")
        result2 = refresh_service.refresh_existing_stocks_to_latest(
            max_days_behind=3,
            markets=['us']  # 只检查美股
        )
        
        print(f"检查结果:")
        print(f"  - 总检查股票数: {result2['total_stocks_checked']}")
        print(f"  - 需要刷新股票数: {result2['stocks_need_refresh']}")
        print(f"  - 成功刷新股票数: {result2['stocks_refreshed']}")
        print(f"  - 执行时间: {result2['duration_seconds']:.2f} 秒")
        print(f"  - 执行状态: {'成功' if result2['success'] else '失败'}")
        
        print("\n=== 测试完成 ===")
        
    except Exception as e:
        print(f"测试失败: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_refresh_existing_stocks()
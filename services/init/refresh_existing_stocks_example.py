#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
刷新有数据股票到最新状态的使用示例

这个脚本展示了如何使用 StockRefreshService 的 refresh_existing_stocks_to_latest 方法
来刷新已有日线数据的股票到最新状态。
"""

import sys
import os
from datetime import datetime

# 添加项目根目录到Python路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, project_root)

from config.database import db_manager
from services.stock_refresh_service import StockRefreshService

def main():
    """主函数"""
    print("=== 刷新有数据的股票到最新状态 ===")
    print(f"开始时间: {datetime.now()}")
    
    try:
        # 创建股票刷新服务实例
        refresh_service = StockRefreshService(db_manager)
        
        # 方式1: 刷新所有市场的股票（数据落后超过1天的）
        print("\n正在检查所有市场的股票数据...")
        result = refresh_service.refresh_existing_stocks_to_latest(
            max_days_behind=1,  # 数据落后超过1天的股票将被刷新
            markets=None        # None表示检查所有市场
        )
        
        # 显示结果
        print(f"\n刷新结果:")
        print(f"  检查股票总数: {result['total_stocks_checked']}")
        print(f"  需要刷新股票数: {result['stocks_need_refresh']}")
        print(f"  成功刷新股票数: {result['stocks_refreshed']}")
        print(f"  执行时间: {result['duration_seconds']:.2f} 秒")
        print(f"  执行状态: {'成功' if result['success'] else '失败'}")
        
        if result['errors']:
            print(f"\n遇到 {len(result['errors'])} 个错误:")
            for i, error in enumerate(result['errors'][:5], 1):  # 只显示前5个错误
                print(f"  {i}. {error}")
        
        # 显示成功刷新的股票统计
        if result['refresh_results']:
            success_count = sum(1 for r in result['refresh_results'] if r.get('success', False))
            total_new_records = sum(r.get('records_added', 0) for r in result['refresh_results'])
            total_updated_records = sum(r.get('records_updated', 0) for r in result['refresh_results'])
            
            print(f"\n数据统计:")
            print(f"  成功刷新: {success_count}/{len(result['refresh_results'])} 只股票")
            print(f"  新增记录: {total_new_records} 条")
            print(f"  更新记录: {total_updated_records} 条")
        
        print(f"\n完成时间: {datetime.now()}")
        print("=== 刷新完成 ===")
        
    except Exception as e:
        print(f"\n刷新失败: {str(e)}")
        import traceback
        traceback.print_exc()

def refresh_specific_markets():
    """刷新特定市场的股票示例"""
    print("\n=== 刷新特定市场示例 ===")
    
    try:
        refresh_service = StockRefreshService(db_manager)
        
        # 只刷新美股市场，数据落后超过2天的股票
        result = refresh_service.refresh_existing_stocks_to_latest(
            max_days_behind=2,
            markets=['us']  # 只检查美股市场
        )
        
        print(f"美股刷新结果:")
        print(f"  检查股票: {result['total_stocks_checked']} 只")
        print(f"  需要刷新: {result['stocks_need_refresh']} 只")
        print(f"  成功刷新: {result['stocks_refreshed']} 只")
        
    except Exception as e:
        print(f"刷新特定市场失败: {str(e)}")

if __name__ == "__main__":
    # 运行主要的刷新功能
    main()
    
    # 可选：运行特定市场刷新示例
    # refresh_specific_markets()
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
自选股票历史数据初始化脚本

功能:
1. 批量初始化自选股票列表的历史数据
2. 支持按来源、分类筛选
3. 支持自定义时间范围
4. 提供详细的进度和统计信息

使用方法:
    python init_watchlist_data.py
"""

import sys
import os
from datetime import datetime, timedelta

# # 添加项目路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db_operations import (
    init_database,
    get_watchlist_info
)
from init import (
    init_watchlist_data,
    batch_update_watchlist_data
)

def main():
    """主函数"""
    print("=" * 80)
    print("自选股票历史数据初始化工具")
    print("=" * 80)
    
    # 初始化数据库
    init_database()
    
    # 显示当前自选股票信息
    print("\n当前自选股票信息:")
    get_watchlist_info()
    
    print("\n" + "=" * 80)
    print("请选择操作:")
    print("1. 初始化所有自选股票的历史数据")
    print("2. 初始化指定来源的股票数据")
    print("3. 批量更新最新数据")
    print("4. 自定义初始化")
    print("0. 退出")
    
    choice = input("\n请输入选择 (0-4): ").strip()
    
    if choice == '1':
        init_all_stocks()
    elif choice == '2':
        init_by_source()
    elif choice == '3':
        batch_update()
    elif choice == '4':
        custom_init()
    elif choice == '0':
        print("退出程序")
    else:
        print("无效选择")

def init_all_stocks():
    """初始化所有自选股票的历史数据"""
    print("\n初始化所有自选股票的历史数据")
    print("-" * 50)
    
    # 获取时间范围
    start_date, end_date = get_date_range()
    
    if not start_date or not end_date:
        return
    
    # 询问是否强制更新
    force_update = input("是否强制更新已有数据? (y/N): ").strip().lower() == 'y'
    
    print(f"\n开始初始化所有自选股票数据...")
    
    # 执行初始化
    stats = init_watchlist_data(
        start_date=start_date,
        end_date=end_date,
        force_update=force_update
    )
    
    print_stats(stats)

def init_by_source():
    """按来源初始化股票数据"""
    print("\n按来源初始化股票数据")
    print("-" * 50)
    
    # 显示可用来源
    from database.db_operations import get_watchlist
    df = get_watchlist()
    if df.empty:
        print("没有找到自选股票")
        return
    
    sources = df['source'].unique()
    print("可用来源:")
    for i, source in enumerate(sources, 1):
        count = len(df[df['source'] == source])
        print(f"  {i}. {source} ({count} 只股票)")
    
    try:
        choice = int(input("\n请选择来源 (输入序号): ")) - 1
        if 0 <= choice < len(sources):
            selected_source = sources[choice]
        else:
            print("无效选择")
            return
    except ValueError:
        print("请输入有效数字")
        return
    
    # 获取时间范围
    start_date, end_date = get_date_range()
    
    if not start_date or not end_date:
        return
    
    # 询问是否强制更新
    force_update = input("是否强制更新已有数据? (y/N): ").strip().lower() == 'y'
    
    print(f"\n开始初始化来源为 '{selected_source}' 的股票数据...")
    
    # 执行初始化
    stats = init_watchlist_data(
        start_date=start_date,
        end_date=end_date,
        source=selected_source,
        force_update=force_update
    )
    
    print_stats(stats)

def batch_update():
    """批量更新最新数据"""
    print("\n批量更新最新数据")
    print("-" * 50)
    
    try:
        days_back = int(input("请输入要更新的天数 (默认30天): ") or "30")
    except ValueError:
        days_back = 30
    
    print(f"\n开始更新最近 {days_back} 天的数据...")
    
    # 执行批量更新
    stats = batch_update_watchlist_data(days_back=days_back)
    
    print_stats(stats)

def custom_init():
    """自定义初始化"""
    print("\n自定义初始化")
    print("-" * 50)
    
    # 获取时间范围
    start_date, end_date = get_date_range()
    
    if not start_date or not end_date:
        return
    
    # 选择来源（可选）
    source = input("指定来源 (留空表示所有来源): ").strip() or None
    
    # 选择分类（可选）
    category = input("指定分类 (留空表示所有分类): ").strip() or None
    
    # 询问是否强制更新
    force_update = input("是否强制更新已有数据? (y/N): ").strip().lower() == 'y'
    
    print(f"\n开始自定义初始化...")
    print(f"时间范围: {start_date} 至 {end_date}")
    print(f"来源: {source or '所有'}")
    print(f"分类: {category or '所有'}")
    print(f"强制更新: {'是' if force_update else '否'}")
    
    # 执行初始化
    stats = init_watchlist_data(
        start_date=start_date,
        end_date=end_date,
        source=source,
        category=category,
        force_update=force_update
    )
    
    print_stats(stats)

def get_date_range():
    """获取日期范围"""
    print("\n请输入时间范围:")
    print("1. 最近1年")
    print("2. 最近2年")
    print("3. 最近3年")
    print("4. 自定义")
    
    choice = input("请选择 (1-4): ").strip()
    
    today = datetime.now()
    
    if choice == '1':
        start_date = (today - timedelta(days=365)).strftime('%Y-%m-%d')
        end_date = today.strftime('%Y-%m-%d')
    elif choice == '2':
        start_date = (today - timedelta(days=730)).strftime('%Y-%m-%d')
        end_date = today.strftime('%Y-%m-%d')
    elif choice == '3':
        start_date = (today - timedelta(days=1095)).strftime('%Y-%m-%d')
        end_date = today.strftime('%Y-%m-%d')
    elif choice == '4':
        start_date = input("请输入开始日期 (YYYY-MM-DD): ").strip()
        end_date = input("请输入结束日期 (YYYY-MM-DD): ").strip()
        
        # 验证日期格式
        try:
            datetime.strptime(start_date, '%Y-%m-%d')
            datetime.strptime(end_date, '%Y-%m-%d')
        except ValueError:
            print("日期格式错误，请使用 YYYY-MM-DD 格式")
            return None, None
    else:
        print("无效选择")
        return None, None
    
    print(f"选择的时间范围: {start_date} 至 {end_date}")
    return start_date, end_date

def print_stats(stats):
    """打印统计信息"""
    print("\n" + "=" * 80)
    print("执行结果统计:")
    print(f"  成功: {stats['success']} 只")
    print(f"  失败: {stats['failed']} 只")
    print(f"  跳过: {stats['skipped']} 只")
    
    total = stats['success'] + stats['failed'] + stats['skipped']
    if total > 0:
        success_rate = (stats['success'] / total) * 100
        print(f"  成功率: {success_rate:.1f}%")
    
    # 显示成功的股票详情
    if stats['success'] > 0:
        print("\n成功初始化的股票:")
        for detail in stats['details']:
            if detail['status'] == 'success':
                print(f"  {detail['symbol']} ({detail['name']}): {detail['message']}")
                if 'date_range' in detail:
                    print(f"    数据范围: {detail['date_range']}")
    
    # 显示失败的股票
    if stats['failed'] > 0:
        print("\n失败的股票:")
        for detail in stats['details']:
            if detail['status'] == 'failed':
                print(f"  {detail['symbol']} ({detail['name']}): {detail['message']}")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n用户中断操作")
    except Exception as e:
        print(f"\n发生错误: {e}")
        import traceback
        traceback.print_exc()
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
import pandas as pd

# 添加项目根目录到Python路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, project_root)

from config.database import db_manager
from repositories.watchlist_repository import WatchlistRepository
from repositories.stock_repository import DailyStockRepository
from core.models import DailyStockDataDTO
from utils.data_fetcher import get_stock_data_smart
from utils.stock_info import get_stock_name
from services.data_service import DataService

def show_watchlist_info():
    """显示自选股票信息"""
    try:
        watchlist_repo = WatchlistRepository(db_manager)
        watchlists = watchlist_repo.get_all()
        
        if not watchlists:
            print("  暂无自选股票")
            return
        
        # 按来源统计（立即提取数据避免会话绑定问题）
        source_stats = {}
        for watchlist in watchlists:
            source = watchlist.source  # 立即访问属性
            if source not in source_stats:
                source_stats[source] = 0
            source_stats[source] += 1
        
        print(f"  总计: {len(watchlists)} 只股票")
        print("  按来源统计:")
        for source, count in source_stats.items():
            print(f"    {source}: {count} 只")
            
    except Exception as e:
        print(f"  获取自选股票信息失败: {e}")

def init_watchlist_data(start_date, end_date,market='cn', source=None, category=None, force_update=False):
    """初始化自选股票列表的历史数据
    
    Args:
        start_date (str): 开始日期，格式 'YYYY-MM-DD'
        end_date (str): 结束日期，格式 'YYYY-MM-DD'
        source (str, optional): 指定来源，如果为None则处理所有来源
        category (str, optional): 指定分类，如果为None则处理所有分类
        force_update (bool): 是否强制更新已有数据
    
    Returns:
        dict: 包含成功、失败、跳过的股票统计信息
    """
    try:
        # 获取自选股票列表
        watchlist_repo = WatchlistRepository(db_manager)
        stock_repo = DailyStockRepository(db_manager)
        
        # 获取自选股票列表并立即转换为字典格式
        watchlists = watchlist_repo.get_watchlist(
            source=source,
            category=category
        )

        if not watchlists:
            print("未找到符合条件的自选股票")
            return {'success': 0, 'failed': 0, 'skipped': 0, 'details': []}

        # 在会话内立即提取所有需要的数据
        watchlists_data = []
        for watchlist in watchlists:
            watchlists_data.append(watchlist.to_dict())

        print(f"开始初始化 {len(watchlists_data)} 只自选股票的历史数据")
        print(f"时间范围: {start_date} 至 {end_date}")
        print(f"强制更新: {'是' if force_update else '否'}")
        print("=" * 60)
        
        # 统计信息
        stats = {
            'success': 0,
            'failed': 0, 
            'skipped': 0,
            'details': []
        }
        
        # 逐个处理股票
        for index, watchlist_data in enumerate(watchlists_data):
            symbol = watchlist_data['symbol']
            name = watchlist_data['name']
            market = watchlist_data['market']
            
            try:
                print(f"[{index + 1}/{len(watchlists)}] 处理 {symbol} ({name})...")
                
                # 检查是否需要更新数据
                if not force_update:
                    try:
                        existing_data = stock_repo.get_ohlcv_dataframe(symbol, market, start_date, end_date)
                        if not existing_data.empty:
                            print(f"  ✓ 跳过 {symbol} - 数据已存在且完整")
                            stats['skipped'] += 1
                            stats['details'].append({
                                'symbol': symbol,
                                'name': name,
                                'status': 'skipped',
                                'message': '数据已存在且完整'
                            })
                            continue
                    except Exception as db_error:
                        print(f"  检查数据库数据失败: {db_error}")
                
                # 获取股票数据
                df = get_stock_data_smart(
                    symbol=symbol,
                    market=market,
                    start_date=start_date,
                    end_date=end_date,
                    force_update=force_update
                )
                
                if df.empty:
                    print(f"  ✗ 失败 {symbol} - 未获取到数据")
                    stats['failed'] += 1
                    stats['details'].append({
                        'symbol': symbol,
                        'name': name,
                        'status': 'failed',
                        'message': '未获取到数据'
                    })
                    continue
                
                # 保存数据到数据库
                # 将DataFrame转换为DailyStockDataDTO对象列表
                try:
                    stock_data_list = DataService.dataframe_to_stock_dto_list(df, symbol, market)
                    
                    # 使用stock_repository保存数据
                    stock_repo = DailyStockRepository(db_manager)
                    saved_records = stock_repo.save_stock_data(stock_data_list)
                    
                    print(f"  ✓ 保存 {symbol} - {len(saved_records)} 条记录到数据库")
                    
                except Exception as save_error:
                    print(f"  ✗ 保存失败 {symbol} - {str(save_error)}")
                    stats['failed'] += 1
                    stats['details'].append({
                        'symbol': symbol,
                        'name': name,
                        'status': 'failed',
                        'message': f'保存数据失败: {str(save_error)}'
                    })
                    continue
                
                print(f"  ✓ 成功 {symbol} - 获取 {len(df)} 条记录")
                stats['success'] += 1
                stats['details'].append({
                    'symbol': symbol,
                    'name': name,
                    'status': 'success',
                    'message': f'获取 {len(df)} 条记录',
                    'records': len(df),
                    'date_range': f"{df['date'].min().strftime('%Y-%m-%d')} 至 {df['date'].max().strftime('%Y-%m-%d')}"
                })
                
            except Exception as e:
                print(f"  ✗ 错误 {symbol} - {str(e)}")
                stats['failed'] += 1
                stats['details'].append({
                    'symbol': symbol,
                    'name': name,
                    'status': 'failed',
                    'message': str(e)
                })
        
        return stats
        
    except Exception as e:
        print(f"初始化过程发生错误: {e}")
        return {'success': 0, 'failed': 0, 'skipped': 0, 'details': []}

def batch_update_watchlist_data(source=None, category=None, days_back=30):
    """批量更新自选股票的最新数据
    
    Args:
        source (str, optional): 指定来源
        category (str, optional): 指定分类
        days_back (int): 向前更新多少天的数据
    
    Returns:
        dict: 更新统计信息
    """
    # 计算日期范围
    end_date = datetime.now().strftime('%Y-%m-%d')
    start_date = (datetime.now() - timedelta(days=days_back)).strftime('%Y-%m-%d')
    
    print(f"批量更新自选股票最新数据 (最近 {days_back} 天)")
    
    return init_watchlist_data(
        start_date=start_date,
        end_date=end_date,
        source=source,
        category=category,
        force_update=True
    )

def main():
    """主函数"""
    print("=" * 80)
    print("自选股票历史数据初始化工具")
    print("=" * 80)
    
    # 初始化数据库连接
    try:
        db_manager.create_tables()
        print("✓ 数据库连接成功")
    except Exception as e:
        print(f"✗ 数据库连接失败: {e}")
        return
    
    # 显示当前自选股票信息
    print("\n当前自选股票信息:")
    show_watchlist_info()
    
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
    try:
        watchlist_repo = WatchlistRepository(db_manager)
        watchlists = watchlist_repo.get_all()
        
        if not watchlists:
            print("没有找到自选股票")
            return
        
        # 统计各来源的股票数量（立即提取数据避免会话绑定问题）
        source_stats = {}
        for watchlist in watchlists:
            source = watchlist.source  # 立即访问属性
            if source not in source_stats:
                source_stats[source] = 0
            source_stats[source] += 1
        
        sources = list(source_stats.keys())
        print("可用来源:")
        for i, source in enumerate(sources, 1):
            count = source_stats[source]
            print(f"  {i}. {source} ({count} 只股票)")
    except Exception as e:
        print(f"获取自选股票列表失败: {e}")
        return
    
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
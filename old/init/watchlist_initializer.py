#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
自选股票数据初始化器

提供批量初始化自选股票历史数据的功能，支持灵活的筛选条件和自动化数据管理。
"""

from datetime import datetime, timedelta
from database.db_operations import (
    get_watchlist,
    need_update_data,
    save_to_database
)
from utils.smart_data_manager import get_stock_data_with_info

def init_watchlist_data(start_date, end_date, source=None, category=None, force_update=False):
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
    # 获取自选股票列表
    watchlist_df = get_watchlist(source=source, category=category)
    
    if watchlist_df.empty:
        print("未找到符合条件的自选股票")
        return {'success': 0, 'failed': 0, 'skipped': 0, 'details': []}
    
    print(f"开始初始化 {len(watchlist_df)} 只自选股票的历史数据")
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
    for index, row in watchlist_df.iterrows():
        symbol = row['symbol']
        name = row['name']
        market = row['market']
        
        try:
            print(f"[{index + 1}/{len(watchlist_df)}] 处理 {symbol} ({name})...")
            
            # 检查是否需要更新数据
            if not force_update and not need_update_data(symbol, market, start_date, end_date):
                print(f"  ✓ 跳过 {symbol} - 数据已存在且完整")
                stats['skipped'] += 1
                stats['details'].append({
                    'symbol': symbol,
                    'name': name,
                    'status': 'skipped',
                    'message': '数据已存在且完整'
                })
                continue
            
            # 获取股票数据
            df = get_stock_data_with_info(
                symbol=symbol,
                market=market,
                start_date=start_date,
                end_date=end_date,
                force_update=force_update,
                verbose=False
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
            save_to_database(df, symbol, market)
            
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
    
    # 输出统计结果
    print("\n" + "=" * 60)
    print("初始化完成统计:")
    print(f"  成功: {stats['success']} 只")
    print(f"  失败: {stats['failed']} 只")
    print(f"  跳过: {stats['skipped']} 只")
    print(f"  总计: {len(watchlist_df)} 只")
    
    # 显示失败的股票
    if stats['failed'] > 0:
        print("\n失败的股票:")
        for detail in stats['details']:
            if detail['status'] == 'failed':
                print(f"  {detail['symbol']} ({detail['name']}): {detail['message']}")
    
    return stats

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
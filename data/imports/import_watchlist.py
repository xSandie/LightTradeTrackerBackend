#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通用股票列表导入脚本

功能:
1. 初始化数据库表结构
2. 导入指定的股票列表文件
3. 支持通过股票代码判断是否已存在
4. 支持设置是否覆盖已存在的记录
5. 显示导入结果和统计信息

使用方法:
    直接修改main函数中的变量，然后运行脚本
"""

import sys
import os

# 添加项目根目录到路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, project_root)

import json
from datetime import datetime
from sqlalchemy import func
from config.database import db_manager
from core.models import Watchlist

def import_stock_list(json_file_path, source='富途牛牛', category='自选', overwrite=False):
    """
    导入股票列表到自选列表
    
    Args:
        json_file_path (str): JSON文件路径
        source (str): 数据来源，默认为'富途牛牛'
        category (str): 分类标签，默认为'自选'
        overwrite (bool): 是否覆盖已存在的记录，默认为False
    
    Returns:
        tuple: (insert_count, update_count, skip_count) 新增、更新和跳过的记录数
    """
    print("=" * 60)
    print("富途牛牛自选股票列表导入工具")
    print("=" * 60)
    
    # 1. 初始化数据库
    print("\n1. 初始化数据库表结构...")
    try:
        db_manager.create_tables()
        print("✓ 数据库初始化完成")
    except Exception as e:
        print(f"✗ 数据库初始化失败: {e}")
        raise
    
    # 2. 检查文件是否存在
    if not os.path.exists(json_file_path):
        # 如果是相对路径，尝试在当前目录查找
        current_dir_path = os.path.join(os.getcwd(), json_file_path)
        if os.path.exists(current_dir_path):
            json_file_path = current_dir_path
        else:
            raise FileNotFoundError(f"文件不存在: {json_file_path}")
    
    # 获取文件的绝对路径
    json_file_path = os.path.abspath(json_file_path)
    
    # 3. 读取JSON文件
    print(f"\n2. 读取股票列表文件...")
    print(f"   文件路径: {json_file_path}")
    
    try:
        with open(json_file_path, 'r', encoding='utf-8') as f:
            stock_data = json.load(f)
        print(f"✓ 文件读取成功，共 {len(stock_data)} 条记录")
    except Exception as e:
        print(f"✗ 文件读取失败: {e}")
        raise
    
    # 4. 导入自选股票列表
    notes = f'来源于{source}的自选股票列表，已去重并修正股票名称'
    
    print(f"\n3. 导入自选股票列表...")
    print(f"   数据来源: {source}")
    print(f"   分类标签: {category}")
    
    insert_count = 0
    update_count = 0
    skip_count = 0
    
    try:
        for item in stock_data:
            symbol = item.get('code', '').strip()
            name = item.get('name', '').strip()
            market = item.get('market', 'cn').strip()
            
            # 跳过空记录
            if not symbol or not name:
                continue
            
            try:
                with db_manager.get_session() as session:
                    # 首先检查是否已存在相同来源的记录
                    existing_same_source = session.query(Watchlist).filter_by(
                        symbol=symbol,
                        market=market,
                        source=source
                    ).first()
                    
                    if existing_same_source:
                        if overwrite:
                            # 覆盖现有记录
                            existing_same_source.name = name
                            existing_same_source.category = category
                            existing_same_source.notes = notes
                            existing_same_source.updated_at = datetime.now()
                            update_count += 1
                            print(f"   覆盖: {symbol} - {name} (来源: {source})")
                        else:
                            # 跳过已存在的记录
                            skip_count += 1
                            print(f"   跳过: {symbol} - {name} (已存在相同来源: {source})")
                    else:
                        # 检查是否存在其他来源的相同股票
                        existing_other_source = session.query(Watchlist).filter_by(
                            symbol=symbol,
                            market=market
                        ).first()
                        
                        # 创建新记录
                        new_item = Watchlist(
                            symbol=symbol,
                            name=name,
                            market=market,
                            source=source,
                            category=category,
                            notes=notes
                        )
                        session.add(new_item)
                        insert_count += 1
                        
                        if existing_other_source:
                            print(f"   新增: {symbol} - {name} (来源: {source}, 已存在其他来源: {existing_other_source.source})")
                        else:
                            print(f"   新增: {symbol} - {name} (来源: {source})")
                            
            except Exception as e:
                print(f"   错误: {symbol} - {name} - {str(e)}")
                continue
        
        print(f"\n✓ 导入完成")
        print(f"   新增记录: {insert_count} 条")
        print(f"   更新记录: {update_count} 条")
        print(f"   跳过记录: {skip_count} 条")
        
        return insert_count, update_count, skip_count
        
    except Exception as e:
        print(f"✗ 导入失败: {e}")
        raise

def show_import_results(source='富途牛牛'):
    """
    显示导入结果和统计信息
    
    Args:
        source (str): 数据来源
    """
    # 3. 显示统计信息
    print("\n4. 自选股票列表统计信息:")
    print("-" * 40)
    try:
        with db_manager.get_session() as session:
            # 按来源统计
            source_stats = session.query(
                Watchlist.source,
                func.count(Watchlist.id).label('count'),
                func.min(Watchlist.created_at).label('first_added'),
                func.max(Watchlist.updated_at).label('last_updated')
            ).group_by(Watchlist.source).all()
            
            print("按来源统计:")
            for stat in source_stats:
                print(f"  {stat.source}: {stat.count} 只股票, 首次添加: {stat.first_added.strftime('%Y-%m-%d %H:%M:%S')}, 最后更新: {stat.last_updated.strftime('%Y-%m-%d %H:%M:%S')}")
            
            # 按分类统计
            category_stats = session.query(
                Watchlist.category,
                func.count(Watchlist.id).label('count')
            ).group_by(Watchlist.category).all()
            
            print("\n按分类统计:")
            for stat in category_stats:
                print(f"  {stat.category}: {stat.count} 只股票")
                
    except Exception as e:
        print(f"✗ 获取统计信息失败: {e}")
    
    # 4. 显示部分导入的股票
    print(f"\n5. 导入的股票样例 (前10只):")
    print("-" * 40)
    try:
        with db_manager.get_session() as session:
            stocks = session.query(Watchlist).filter_by(source=source).limit(10).all()
            
            if stocks:
                print(f"{'股票代码':<12} {'股票名称':<20} {'来源':<15} {'分类':<10}")
                print("-" * 65)
                for stock in stocks:
                    print(f"{stock.symbol:<12} {stock.name:<20} {stock.source:<15} {stock.category:<10}")
                
                # 获取总数
                total_count = session.query(Watchlist).filter_by(source=source).count()
                if total_count > 10:
                    print(f"... 还有 {total_count - 10} 只股票")
            else:
                print("未找到导入的股票记录")
    except Exception as e:
        print(f"✗ 获取股票列表失败: {e}")

def main():
    """
    主函数 - 直接在这里修改配置参数
    """
    # ==================== 配置参数 ====================
    # 要导入的JSON文件路径
    json_file_path = '富途_美股_中文名称.json'
    
    # 数据来源
    source = '富途牛牛'
    
    # 分类标签
    category = '美股自选'
    
    # 是否覆盖已存在的记录（True=覆盖，False=跳过）
    overwrite = False
    
    # ================================================
    
    print("=" * 60)
    print("通用股票列表导入工具")
    print("=" * 60)
    print(f"文件路径: {json_file_path}")
    print(f"数据来源: {source}")
    print(f"分类标签: {category}")
    print(f"覆盖模式: {'是' if overwrite else '否'}")
    print("=" * 60)
    
    try:
        # 导入股票列表
        insert_count, update_count, skip_count = import_stock_list(
            json_file_path=json_file_path,
            source=source,
            category=category,
            overwrite=overwrite
        )
        
        # 显示导入结果
        show_import_results(source=source)
        
        print("\n" + "=" * 60)
        print("导入完成！")
        print(f"总计: 新增 {insert_count} 条，更新 {update_count} 条，跳过 {skip_count} 条")
        print("\n使用说明:")
        print("- 可以通过修改main函数中的配置参数来导入不同的文件")
        print("- 设置overwrite=True可以覆盖已存在的记录")
        print("- 设置overwrite=False会跳过已存在的记录")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ 程序执行失败: {e}")
        sys.exit(1)

def show_usage():
    """
    显示使用示例
    """
    print("\n使用示例:")
    print("-" * 30)
    print("# 查询所有自选股票")
    print("from config.database import db_manager")
    print("from core.models import Watchlist")
    print("with db_manager.get_session() as session:")
    print("    stocks = session.query(Watchlist).all()")
    print("    for stock in stocks:")
    print("        print(stock.symbol, stock.name)")
    print()
    print("# 查询特定来源的股票")
    print("with db_manager.get_session() as session:")
    print("    stocks = session.query(Watchlist).filter_by(source='富途牛牛').all()")
    print("    for stock in stocks:")
    print("        print(stock.symbol, stock.name)")
    print()
    print("# 使用Repository模式")
    print("from repositories.watchlist_repository import WatchlistRepository")
    print("repo = WatchlistRepository()")
    print("stocks = repo.get_by_source('富途牛牛')")
    print("print(stocks)")

if __name__ == "__main__":
    main()
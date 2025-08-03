#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
中信证券自选股票列表导入脚本

功能:
1. 初始化数据库表结构
2. 导入中信证券手机客户端的自选股票列表
3. 显示导入结果和统计信息
"""

import sys
import os

# 添加项目根目录到路径
sys.path.append('/Users/xiangshuhan/Documents/code/python/projects/investing')

from old.database.db_operations import (
    init_database, 
    import_watchlist_from_json, 
    get_watchlist_info,
    get_watchlist
)

def main():
    """主函数"""
    print("=" * 60)
    print("中信证券自选股票列表导入工具")
    print("=" * 60)
    
    # 1. 初始化数据库
    print("\n1. 初始化数据库表结构...")
    try:
        init_database()
        print("✓ 数据库初始化完成")
    except Exception as e:
        print(f"✗ 数据库初始化失败: {e}")
        return
    
    # 2. 导入自选股票列表
    json_file_path = '/Users/xiangshuhan/Documents/code/python/projects/investing/ashare/database/tmp/中信_去重_修正.json'
    source = '中信证券手机客户端'
    category = '券商推荐'
    notes = '来源于中信证券手机客户端的自选股票列表，已去重并修正股票名称'
    
    print(f"\n2. 导入自选股票列表...")
    print(f"   文件路径: {json_file_path}")
    print(f"   数据来源: {source}")
    print(f"   分类标签: {category}")
    
    try:
        if not os.path.exists(json_file_path):
            print(f"✗ 文件不存在: {json_file_path}")
            return
        
        insert_count, update_count = import_watchlist_from_json(
            json_file_path=json_file_path,
            source=source,
            category=category,
            notes=notes
        )
        
        print(f"✓ 导入成功")
        print(f"   新增记录: {insert_count} 条")
        print(f"   更新记录: {update_count} 条")
        
    except Exception as e:
        print(f"✗ 导入失败: {e}")
        return
    
    # 3. 显示统计信息
    print("\n3. 自选股票列表统计信息:")
    print("-" * 40)
    try:
        get_watchlist_info()
    except Exception as e:
        print(f"✗ 获取统计信息失败: {e}")
    
    # 4. 显示部分导入的股票
    print("\n4. 导入的股票样例 (前10只):")
    print("-" * 40)
    try:
        df = get_watchlist(source=source)
        if not df.empty:
            print(f"{'股票代码':<10} {'股票名称':<15} {'来源':<20} {'分类':<10}")
            print("-" * 60)
            for i, row in df.head(10).iterrows():
                print(f"{row['symbol']:<10} {row['name']:<15} {row['source']:<20} {row['category']:<10}")
            
            if len(df) > 10:
                print(f"... 还有 {len(df) - 10} 只股票")
        else:
            print("未找到导入的股票记录")
    except Exception as e:
        print(f"✗ 获取股票列表失败: {e}")
    
    print("\n" + "=" * 60)
    print("导入完成！")
    print("\n使用说明:")
    print("- 可以通过 get_watchlist() 函数查询自选股票")
    print("- 可以通过 get_watchlist_info() 查看统计信息")
    print("- 可以通过 delete_watchlist() 删除特定来源的股票")
    print("=" * 60)

def show_usage():
    """显示使用示例"""
    print("\n使用示例:")
    print("-" * 30)
    print("# 查询所有自选股票")
    print("from ashare.database.db_operations import get_watchlist")
    print("df = get_watchlist()")
    print("print(df)")
    print()
    print("# 查询特定来源的股票")
    print("df = get_watchlist(source='中信证券手机客户端')")
    print("print(df)")
    print()
    print("# 查看统计信息")
    print("from ashare.database.db_operations import get_watchlist_info")
    print("get_watchlist_info()")

if __name__ == "__main__":
    main()
    show_usage()
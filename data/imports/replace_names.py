#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
将美股_中文.json中的中文名称替换富途_美股_修正.json中对应股票的英文名称
"""

import json
import os

def replace_stock_names():
    """替换股票名称"""
    # 文件路径
    futu_file = '富途_美股_修正.json'
    chinese_file = '美股_中文.json'
    output_file = '富途_美股_中文名称.json'
    
    try:
        # 读取富途美股数据
        with open(futu_file, 'r', encoding='utf-8') as f:
            futu_data = json.load(f)
        print(f"读取富途美股数据: {len(futu_data)} 条记录")
        
        # 读取中文名称映射
        with open(chinese_file, 'r', encoding='utf-8') as f:
            chinese_data = json.load(f)
        print(f"读取中文名称映射: {len(chinese_data)} 条记录")
        
        # 创建代码到中文名称的映射字典
        chinese_name_map = {}
        for item in chinese_data:
            code = item.get('code', '').strip()
            name_cn = item.get('name_cn', '').strip()
            if code and name_cn:
                chinese_name_map[code] = name_cn
        
        print(f"创建中文名称映射字典: {len(chinese_name_map)} 条")
        
        # 替换名称
        updated_count = 0
        updated_data = []
        
        for item in futu_data:
            code = item.get('code', '').strip()
            original_name = item.get('name', '').strip()
            market = item.get('market', 'en')
            
            # 如果在中文映射中找到对应的代码，则替换名称
            if code in chinese_name_map:
                new_name = chinese_name_map[code]
                updated_item = {
                    'code': code,
                    'name': new_name,
                    'market': market
                }
                updated_count += 1
                print(f"  替换: {code} - {original_name} -> {new_name}")
            else:
                # 保持原名称
                updated_item = {
                    'code': code,
                    'name': original_name,
                    'market': market
                }
            
            updated_data.append(updated_item)
        
        # 按股票代码排序
        updated_data.sort(key=lambda x: x['code'])
        
        # 保存更新后的数据
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(updated_data, f, ensure_ascii=False, indent=2)
        
        print(f"\n替换完成:")
        print(f"  总记录数: {len(updated_data)} 条")
        print(f"  成功替换: {updated_count} 条")
        print(f"  未替换: {len(updated_data) - updated_count} 条")
        print(f"  输出文件: {output_file}")
        
        return len(updated_data)
        
    except Exception as e:
        print(f"错误: {e}")
        return None

def main():
    """主函数"""
    print("开始替换股票名称...")
    result = replace_stock_names()
    if result:
        print(f"\n处理完成，共处理 {result} 条记录")
    else:
        print("\n处理失败")

if __name__ == '__main__':
    main()
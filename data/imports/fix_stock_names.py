#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票名称修正工具 - 简化版
专门用于处理富途美股数据的去重和名称修正
"""

import json
import os
import sys

# 添加项目根目录到 Python 路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

try:
    from utils.stock_info import get_stock_name
except ImportError:
    print("警告: 无法导入 stock_info 模块，将使用内置验证方法")
    get_stock_name = None


def fix_futu_stocks(input_file, output_file=None):
    """修正富途美股数据 - 去重和名称修正"""
    if output_file is None:
        base_name = os.path.splitext(input_file)[0]
        output_file = f"{base_name}_修正.json"
    
    try:
        # 读取JSON文件
        with open(input_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        print(f"原始数据: {len(data)} 条记录")
        
        # 去重 - 基于股票代码
        seen_codes = set()
        unique_data = []
        duplicates = []
        
        for item in data:
            code = item.get('code', '').strip()
            if code and code not in seen_codes:
                seen_codes.add(code)
                unique_data.append(item)
            else:
                duplicates.append(item)
        
        print(f"去重后: {len(unique_data)} 条记录")
        if duplicates:
            print(f"发现重复记录: {len(duplicates)} 条")
            for dup in duplicates:
                print(f"  重复: {dup.get('code')} - {dup.get('name')}")
        
        # 数据清理和名称修正
        cleaned_data = []
        corrected_count = 0
        failed_corrections = []
        
        # 按市场类型分组
        market_groups = {}
        for item in unique_data:
            code = item.get('code', '').strip()
            original_name = item.get('name', '').strip()
            market = item.get('market', 'en').strip()
            
            # 跳过空记录
            if not code or not original_name:
                continue
            
            # 根据市场类型分组
            market_type = 'us' if market == 'en' else market
            if market_type not in market_groups:
                market_groups[market_type] = []
            market_groups[market_type].append({
                'code': code,
                'original_name': original_name,
                'market': market
            })
        
        # 批量获取股票名称
        from utils.stock_info import get_stock_names_batch
        
        for market_type, items in market_groups.items():
            print(f"\n处理 {market_type} 市场股票 ({len(items)} 条)...")
            
            # 提取股票代码列表
            codes = [item['code'] for item in items]
            
            try:
                # 批量获取股票名称
                batch_names = get_stock_names_batch(codes, market_type)
                
                # 匹配和更新名称
                for item in items:
                    code = item['code']
                    original_name = item['original_name']
                    market = item['market']
                    
                    corrected_name = original_name
                    if code in batch_names:
                        new_name = batch_names[code]
                        if new_name and new_name != code and new_name != original_name:
                            corrected_name = new_name
                            corrected_count += 1
                            print(f"  修正: {code} - {original_name} -> {corrected_name}")
                    
                    cleaned_item = {
                        'code': code,
                        'name': corrected_name,
                        'market': market
                    }
                    cleaned_data.append(cleaned_item)
                    
            except Exception as e:
                print(f"批量获取 {market_type} 市场股票名称失败: {e}")
                # 如果批量获取失败，回退到原始名称
                for item in items:
                    cleaned_item = {
                        'code': item['code'],
                        'name': item['original_name'],
                        'market': item['market']
                    }
                    cleaned_data.append(cleaned_item)
                    failed_corrections.append({
                        'code': item['code'],
                        'original_name': item['original_name'],
                        'reason': f'批量获取失败: {str(e)}'
                    })
        
        # 按股票代码排序
        cleaned_data.sort(key=lambda x: x['code'])
        
        # 保存修正后的数据
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(cleaned_data, f, ensure_ascii=False, indent=2)
        
        # 输出修正失败的记录
        if failed_corrections:
            print(f"\n修正失败的记录 ({len(failed_corrections)} 条):")
            for item in failed_corrections:
                print(f"  {item['code']} - {item['original_name']} ({item['reason']})")
        
        print(f"\n修正完成:")
        print(f"  原始记录: {len(data)} 条")
        print(f"  去重后: {len(unique_data)} 条")
        print(f"  最终记录: {len(cleaned_data)} 条")
        print(f"  成功修正: {corrected_count} 条")
        if failed_corrections:
            print(f"  修正失败: {len(failed_corrections)} 条")
        print(f"  输出文件: {output_file}")
        
        return len(cleaned_data)
        
    except Exception as e:
        print(f"错误: {e}")
        return None


def main(input_file=None, output_file=None):
    """主函数"""
    if input_file is None:
        input_file = "/Users/xiangshuhan/Documents/code/python/projects/investing/data/imports/富途_美股.json"
    
    return fix_futu_stocks(input_file, output_file)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
        output_file = sys.argv[2] if len(sys.argv) > 2 else None
        main(input_file, output_file)
    else:
        main()
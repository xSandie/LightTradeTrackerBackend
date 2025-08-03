#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票名称修正工具使用示例

展示如何使用通用的股票代码和名称修正工具。
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

from data.imports.fix_stock_names import (
    StockNameValidator, StockDataProcessor, StockNameFixer,
    StockRecord, DataFormat
)


def example_basic_usage():
    """基本使用示例"""
    print("=== 基本使用示例 ===")
    
    # 创建示例数据
    sample_data = [
        {'code': '000001', 'name': '平安银行'},
        {'code': '000002', 'name': '万科Ａ'},  # 全角字符
        {'code': '600036', 'name': '招商银行 '},  # 尾部空格
        {'code': '600519', 'name': '贵州茅台'},
    ]
    
    # 保存示例数据
    import json
    sample_file = Path('data/imports/sample_stocks.json')
    sample_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(sample_file, 'w', encoding='utf-8') as f:
        json.dump(sample_data, f, ensure_ascii=False, indent=2)
    
    # 初始化组件
    validator = StockNameValidator()
    processor = StockDataProcessor(validator)
    fixer = StockNameFixer(validator, processor)
    
    # 加载数据
    records = processor.load_data(sample_file, DataFormat.JSON)
    print(f"加载了 {len(records)} 条记录")
    
    # 检测不匹配（注意：需要有效的股票名称验证API）
    mismatches = fixer.detect_mismatches(records, market='cn', min_confidence=0.9)
    
    if mismatches:
        print(f"发现 {len(mismatches)} 条不匹配记录")
        
        # 生成报告
        report = fixer.generate_report(mismatches)
        print("\n分析报告:")
        print(report)
        
        # 修正记录
        fixed_records, fixed_count = fixer.fix_records(records, mismatches, auto_fix=True)
        
        # 保存修正后的数据
        output_file = Path('data/imports/sample_stocks_fixed.json')
        processor.save_data(fixed_records, output_file, DataFormat.JSON)
        
        print(f"\n修正完成，共修正 {fixed_count} 条记录")
        print(f"修正后的数据已保存到: {output_file}")
    else:
        print("未发现名称不匹配的记录")


def example_csv_processing():
    """CSV文件处理示例"""
    print("\n=== CSV文件处理示例 ===")
    
    # 创建CSV示例数据
    import csv
    
    csv_file = Path('data/imports/sample_stocks.csv')
    csv_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(csv_file, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['code', 'name', 'market', 'source'])
        writer.writerow(['000001', '平安银行', 'cn', 'sample'])
        writer.writerow(['000002', '万科Ａ', 'cn', 'sample'])  # 全角字符
        writer.writerow(['600036', '招商银行 ', 'cn', 'sample'])  # 尾部空格
        writer.writerow(['AAPL', 'Apple Inc.', 'us', 'sample'])
    
    # 处理CSV数据
    processor = StockDataProcessor()
    records = processor.load_data(csv_file, DataFormat.CSV)
    
    print(f"从CSV加载了 {len(records)} 条记录")
    for record in records:
        print(f"  {record.code}: {record.name} ({record.market})")
    
    # 保存为JSON格式
    json_output = Path('data/imports/converted_from_csv.json')
    processor.save_data(records, json_output, DataFormat.JSON)
    print(f"\n已转换并保存为JSON格式: {json_output}")


def example_name_validation():
    """名称验证示例"""
    print("\n=== 名称验证示例 ===")
    
    validator = StockNameValidator()
    
    # 测试名称标准化
    test_names = [
        '万科Ａ',  # 全角字符
        '招商银行 ',  # 尾部空格
        '中国　平安',  # 全角空格
        'Apple  Inc.',  # 多个空格
    ]
    
    print("名称标准化测试:")
    for name in test_names:
        normalized = validator.normalize_name(name)
        print(f"  原始: '{name}' -> 标准化: '{normalized}'")
    
    # 测试相似度计算
    print("\n相似度计算测试:")
    name_pairs = [
        ('万科Ａ', '万科A'),
        ('招商银行 ', '招商银行'),
        ('中国平安', '中国　平安'),
        ('苹果公司', 'Apple Inc.'),
    ]
    
    for name1, name2 in name_pairs:
        similarity = validator.calculate_similarity(name1, name2)
        mismatch_type = validator.analyze_mismatch_type(name1, name2)
        print(f"  '{name1}' vs '{name2}': 相似度={similarity:.2f}, 类型={mismatch_type.value}")


def example_batch_processing():
    """批量处理示例"""
    print("\n=== 批量处理示例 ===")
    
    # 模拟大量数据
    large_dataset = []
    for i in range(100):
        large_dataset.append({
            'code': f'{i:06d}',
            'name': f'股票{i}',
            'market': 'cn',
            'source': 'batch_test'
        })
    
    # 添加一些有问题的数据
    large_dataset.extend([
        {'code': '000001', 'name': '平安银行　', 'market': 'cn', 'source': 'batch_test'},  # 全角空格
        {'code': '000002', 'name': '万科Ａ', 'market': 'cn', 'source': 'batch_test'},  # 全角字符
    ])
    
    # 保存大数据集
    large_file = Path('data/imports/large_dataset.json')
    import json
    with open(large_file, 'w', encoding='utf-8') as f:
        json.dump(large_dataset, f, ensure_ascii=False, indent=2)
    
    print(f"创建了包含 {len(large_dataset)} 条记录的大数据集")
    
    # 批量处理
    processor = StockDataProcessor()
    fixer = StockNameFixer()
    
    records = processor.load_data(large_file, DataFormat.JSON)
    print(f"加载完成，开始检测...")
    
    # 注意：这里会尝试验证所有股票名称，可能需要较长时间
    # 在实际使用中，可以设置更高的min_confidence来减少检测数量
    mismatches = fixer.detect_mismatches(records, min_confidence=0.95)
    
    if mismatches:
        print(f"在 {len(records)} 条记录中发现 {len(mismatches)} 条不匹配")
        
        # 生成详细报告
        report_file = Path('data/imports/batch_analysis_report.txt')
        fixer.generate_report(mismatches, report_file)
        print(f"详细报告已保存到: {report_file}")
    else:
        print("批量检测完成，未发现问题")


def cleanup_example_files():
    """清理示例文件"""
    example_files = [
        'data/imports/sample_stocks.json',
        'data/imports/sample_stocks_fixed.json',
        'data/imports/sample_stocks.csv',
        'data/imports/converted_from_csv.json',
        'data/imports/large_dataset.json',
        'data/imports/batch_analysis_report.txt',
    ]
    
    for file_path in example_files:
        file_obj = Path(file_path)
        if file_obj.exists():
            file_obj.unlink()
            print(f"已删除: {file_path}")


if __name__ == "__main__":
    print("股票名称修正工具使用示例")
    print("=" * 50)
    
    try:
        # 运行示例
        example_basic_usage()
        example_csv_processing()
        example_name_validation()
        
        # 批量处理示例（可能需要较长时间）
        # example_batch_processing()
        
        print("\n=== 所有示例运行完成 ===")
        
        # 询问是否清理示例文件
        response = input("\n是否删除示例文件？(y/N): ")
        if response.lower() == 'y':
            cleanup_example_files()
            print("示例文件已清理")
        
    except Exception as e:
        print(f"运行示例时出错: {e}")
        import traceback
        traceback.print_exc()
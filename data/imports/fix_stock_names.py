#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通用股票代码和名称修正工具

提供股票数据中代码和名称不匹配问题的检测、分析和修正功能。
支持多种数据源格式和灵活的配置选项。
"""

import json
import csv
import sys
import re
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple, Union
from dataclasses import dataclass
from enum import Enum
import logging

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

try:
    from old.utils.stock_info import get_stock_name
except ImportError:
    print("警告: 无法导入 stock_info 模块，将使用内置验证方法")
    get_stock_name = None


class DataFormat(Enum):
    """支持的数据格式"""
    JSON = "json"
    CSV = "csv"
    TXT = "txt"


class MismatchType(Enum):
    """不匹配类型"""
    CHAR_WIDTH = "半角/全角字符差异"
    WHITESPACE = "空格差异"
    LENGTH_DIFF = "名称长度不同"
    COMPLETELY_DIFF = "名称完全不同"
    SPECIAL_CHARS = "特殊字符差异"
    CASE_DIFF = "大小写差异"


@dataclass
class StockRecord:
    """股票记录数据结构"""
    code: str
    name: str
    market: Optional[str] = None
    source: Optional[str] = None
    index: Optional[int] = None
    extra_data: Optional[Dict[str, Any]] = None


@dataclass
class MismatchRecord:
    """不匹配记录数据结构"""
    code: str
    original_name: str
    correct_name: str
    mismatch_type: MismatchType
    confidence: float
    index: Optional[int] = None
    suggestion: Optional[str] = None


class StockNameValidator:
    """股票名称验证器"""
    
    def __init__(self, use_external_api: bool = True):
        self.use_external_api = use_external_api
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # 常见的名称标准化规则
        self.normalization_rules = [
            (r'[Ａ-Ｚａ-ｚ０-９]', self._full_to_half_width),  # 全角转半角
            (r'\s+', ' '),  # 多个空格合并为一个
            (r'^\s+|\s+$', ''),  # 去除首尾空格
        ]
    
    def _full_to_half_width(self, match):
        """全角字符转半角"""
        char = match.group()
        code = ord(char)
        if 0xFF01 <= code <= 0xFF5E:
            return chr(code - 0xFEE0)
        elif code == 0x3000:
            return ' '
        return char
    
    def normalize_name(self, name: str) -> str:
        """标准化股票名称"""
        normalized = name
        for pattern, replacement in self.normalization_rules:
            if callable(replacement):
                normalized = re.sub(pattern, replacement, normalized)
            else:
                normalized = re.sub(pattern, replacement, normalized)
        return normalized.strip()
    
    def get_correct_name(self, code: str, market: str = 'cn') -> Optional[str]:
        """获取正确的股票名称"""
        if self.use_external_api and get_stock_name:
            try:
                return get_stock_name(code, market)
            except Exception as e:
                self.logger.warning(f"获取股票名称失败 {code}: {e}")
        
        # 如果外部API不可用，返回None
        return None
    
    def analyze_mismatch_type(self, original: str, correct: str) -> MismatchType:
        """分析不匹配类型"""
        # 标准化后比较
        norm_original = self.normalize_name(original)
        norm_correct = self.normalize_name(correct)
        
        if norm_original == norm_correct:
            if original != correct:
                if re.search(r'[Ａ-Ｚａ-ｚ０-９]', original) or re.search(r'[Ａ-Ｚａ-ｚ０-９]', correct):
                    return MismatchType.CHAR_WIDTH
                elif original.replace(' ', '') == correct.replace(' ', ''):
                    return MismatchType.WHITESPACE
                else:
                    return MismatchType.SPECIAL_CHARS
        
        if original.lower() == correct.lower():
            return MismatchType.CASE_DIFF
        
        if len(original) != len(correct):
            return MismatchType.LENGTH_DIFF
        
        return MismatchType.COMPLETELY_DIFF
    
    def calculate_similarity(self, name1: str, name2: str) -> float:
        """计算名称相似度"""
        # 简单的相似度计算
        norm1 = self.normalize_name(name1)
        norm2 = self.normalize_name(name2)
        
        if norm1 == norm2:
            return 1.0
        
        # 计算编辑距离相似度
        max_len = max(len(norm1), len(norm2))
        if max_len == 0:
            return 1.0
        
        edit_distance = self._levenshtein_distance(norm1, norm2)
        return 1.0 - (edit_distance / max_len)
    
    def _levenshtein_distance(self, s1: str, s2: str) -> int:
        """计算编辑距离"""
        if len(s1) < len(s2):
            return self._levenshtein_distance(s2, s1)
        
        if len(s2) == 0:
            return len(s1)
        
        previous_row = list(range(len(s2) + 1))
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row
        
        return previous_row[-1]


class StockDataProcessor:
    """股票数据处理器"""
    
    def __init__(self, validator: Optional[StockNameValidator] = None):
        self.validator = validator or StockNameValidator()
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def load_data(self, file_path: Union[str, Path], 
                  data_format: DataFormat = DataFormat.JSON,
                  encoding: str = 'utf-8') -> List[StockRecord]:
        """加载股票数据"""
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        if data_format == DataFormat.JSON:
            return self._load_json(file_path, encoding)
        elif data_format == DataFormat.CSV:
            return self._load_csv(file_path, encoding)
        else:
            raise ValueError(f"不支持的数据格式: {data_format}")
    
    def _load_json(self, file_path: Path, encoding: str) -> List[StockRecord]:
        """加载JSON格式数据"""
        with open(file_path, 'r', encoding=encoding) as f:
            data = json.load(f)
        
        records = []
        for i, item in enumerate(data):
            if isinstance(item, dict):
                record = StockRecord(
                    code=item.get('code', ''),
                    name=item.get('name', ''),
                    market=item.get('market'),
                    source=item.get('source'),
                    index=i,
                    extra_data={k: v for k, v in item.items() 
                              if k not in ['code', 'name', 'market', 'source']}
                )
                records.append(record)
        
        return records
    
    def _load_csv(self, file_path: Path, encoding: str) -> List[StockRecord]:
        """加载CSV格式数据"""
        records = []
        with open(file_path, 'r', encoding=encoding, newline='') as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader):
                record = StockRecord(
                    code=row.get('code', ''),
                    name=row.get('name', ''),
                    market=row.get('market'),
                    source=row.get('source'),
                    index=i,
                    extra_data={k: v for k, v in row.items() 
                              if k not in ['code', 'name', 'market', 'source']}
                )
                records.append(record)
        
        return records
    
    def save_data(self, records: List[StockRecord], 
                  file_path: Union[str, Path],
                  data_format: DataFormat = DataFormat.JSON,
                  encoding: str = 'utf-8') -> None:
        """保存股票数据"""
        file_path = Path(file_path)
        
        if data_format == DataFormat.JSON:
            self._save_json(records, file_path, encoding)
        elif data_format == DataFormat.CSV:
            self._save_csv(records, file_path, encoding)
        else:
            raise ValueError(f"不支持的数据格式: {data_format}")
    
    def _save_json(self, records: List[StockRecord], file_path: Path, encoding: str) -> None:
        """保存为JSON格式"""
        data = []
        for record in records:
            item = {
                'code': record.code,
                'name': record.name
            }
            if record.market:
                item['market'] = record.market
            if record.source:
                item['source'] = record.source
            if record.extra_data:
                item.update(record.extra_data)
            data.append(item)
        
        with open(file_path, 'w', encoding=encoding) as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def _save_csv(self, records: List[StockRecord], file_path: Path, encoding: str) -> None:
        """保存为CSV格式"""
        if not records:
            return
        
        # 收集所有字段名
        fieldnames = ['code', 'name']
        if any(r.market for r in records):
            fieldnames.append('market')
        if any(r.source for r in records):
            fieldnames.append('source')
        
        # 添加额外字段
        extra_fields = set()
        for record in records:
            if record.extra_data:
                extra_fields.update(record.extra_data.keys())
        fieldnames.extend(sorted(extra_fields))
        
        with open(file_path, 'w', encoding=encoding, newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for record in records:
                row = {
                    'code': record.code,
                    'name': record.name
                }
                if record.market:
                    row['market'] = record.market
                if record.source:
                    row['source'] = record.source
                if record.extra_data:
                    row.update(record.extra_data)
                writer.writerow(row)


class StockNameFixer:
    """股票名称修正器"""
    
    def __init__(self, validator: Optional[StockNameValidator] = None,
                 processor: Optional[StockDataProcessor] = None):
        self.validator = validator or StockNameValidator()
        self.processor = processor or StockDataProcessor(self.validator)
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def detect_mismatches(self, records: List[StockRecord],
                         market: str = 'cn',
                         min_confidence: float = 0.8) -> List[MismatchRecord]:
        """检测名称不匹配的记录"""
        mismatches = []
        
        self.logger.info(f"开始检测 {len(records)} 条记录的名称匹配情况...")
        
        for i, record in enumerate(records):
            if not record.code or not record.name:
                continue
            
            # 获取正确名称
            correct_name = self.validator.get_correct_name(record.code, market)
            if not correct_name:
                continue
            
            # 计算相似度
            similarity = self.validator.calculate_similarity(record.name, correct_name)
            
            if similarity < min_confidence:
                mismatch_type = self.validator.analyze_mismatch_type(record.name, correct_name)
                
                mismatch = MismatchRecord(
                    code=record.code,
                    original_name=record.name,
                    correct_name=correct_name,
                    mismatch_type=mismatch_type,
                    confidence=similarity,
                    index=record.index or i,
                    suggestion=self._generate_suggestion(mismatch_type)
                )
                mismatches.append(mismatch)
        
        self.logger.info(f"检测完成，发现 {len(mismatches)} 条不匹配记录")
        return mismatches
    
    def _generate_suggestion(self, mismatch_type: MismatchType) -> str:
        """生成修正建议"""
        suggestions = {
            MismatchType.CHAR_WIDTH: "建议统一使用半角字符",
            MismatchType.WHITESPACE: "建议规范化空格使用",
            MismatchType.LENGTH_DIFF: "建议检查名称完整性",
            MismatchType.COMPLETELY_DIFF: "建议手动确认股票代码和名称",
            MismatchType.SPECIAL_CHARS: "建议检查特殊字符使用",
            MismatchType.CASE_DIFF: "建议统一大小写格式"
        }
        return suggestions.get(mismatch_type, "建议手动检查")
    
    def fix_records(self, records: List[StockRecord],
                   mismatches: List[MismatchRecord],
                   auto_fix: bool = True,
                   exclude_codes: Optional[List[str]] = None) -> Tuple[List[StockRecord], int]:
        """修正记录"""
        exclude_codes = exclude_codes or []
        fixed_count = 0
        
        # 创建修正映射
        fix_map = {}
        for mismatch in mismatches:
            if mismatch.code not in exclude_codes:
                if auto_fix or mismatch.confidence > 0.5:
                    fix_map[mismatch.code] = mismatch.correct_name
        
        # 应用修正
        fixed_records = []
        for record in records:
            if record.code in fix_map:
                # 创建修正后的记录
                fixed_record = StockRecord(
                    code=record.code,
                    name=fix_map[record.code],
                    market=record.market,
                    source=record.source,
                    index=record.index,
                    extra_data=record.extra_data
                )
                fixed_records.append(fixed_record)
                fixed_count += 1
                self.logger.info(f"[修正] {record.code}: '{record.name}' -> '{fix_map[record.code]}'")
            else:
                fixed_records.append(record)
        
        return fixed_records, fixed_count
    
    def generate_report(self, mismatches: List[MismatchRecord],
                       output_path: Optional[Union[str, Path]] = None) -> str:
        """生成修正报告"""
        report_lines = []
        report_lines.append("股票名称不匹配分析报告")
        report_lines.append("=" * 50)
        report_lines.append(f"总计发现 {len(mismatches)} 条不匹配记录\n")
        
        # 按类型分组统计
        type_stats = {}
        for mismatch in mismatches:
            mismatch_type = mismatch.mismatch_type
            if mismatch_type not in type_stats:
                type_stats[mismatch_type] = []
            type_stats[mismatch_type].append(mismatch)
        
        report_lines.append("不匹配类型统计:")
        report_lines.append("-" * 30)
        for mismatch_type, items in type_stats.items():
            report_lines.append(f"{mismatch_type.value}: {len(items)} 条")
        
        report_lines.append("\n详细记录:")
        report_lines.append("-" * 30)
        
        for mismatch in mismatches:
            report_lines.append(f"代码: {mismatch.code}")
            report_lines.append(f"  原名称: {mismatch.original_name}")
            report_lines.append(f"  正确名称: {mismatch.correct_name}")
            report_lines.append(f"  不匹配类型: {mismatch.mismatch_type.value}")
            report_lines.append(f"  相似度: {mismatch.confidence:.2f}")
            report_lines.append(f"  建议: {mismatch.suggestion}")
            report_lines.append("")
        
        report = "\n".join(report_lines)
        
        if output_path:
            output_path = Path(output_path)
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(report)
            self.logger.info(f"报告已保存到: {output_path}")
        
        return report


def main():
    """主函数 - 命令行接口"""
    import argparse
    
    parser = argparse.ArgumentParser(description='股票代码和名称修正工具')
    parser.add_argument('input_file', help='输入文件路径')
    parser.add_argument('-o', '--output', help='输出文件路径')
    parser.add_argument('-f', '--format', choices=['json', 'csv'], default='json', help='数据格式')
    parser.add_argument('-m', '--market', default='cn', help='市场类型')
    parser.add_argument('--min-confidence', type=float, default=0.8, help='最小置信度阈值')
    parser.add_argument('--auto-fix', action='store_true', help='自动修正')
    parser.add_argument('--exclude', nargs='*', help='排除的股票代码')
    parser.add_argument('--report', help='生成报告文件路径')
    parser.add_argument('--dry-run', action='store_true', help='仅检测不修正')
    
    args = parser.parse_args()
    
    # 设置日志
    logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
    
    try:
        # 初始化组件
        validator = StockNameValidator()
        processor = StockDataProcessor(validator)
        fixer = StockNameFixer(validator, processor)
        
        # 加载数据
        data_format = DataFormat.JSON if args.format == 'json' else DataFormat.CSV
        records = processor.load_data(args.input_file, data_format)
        print(f"加载了 {len(records)} 条记录")
        
        # 检测不匹配
        mismatches = fixer.detect_mismatches(
            records, 
            market=args.market,
            min_confidence=args.min_confidence
        )
        
        if not mismatches:
            print("未发现名称不匹配的记录")
            return
        
        # 生成报告
        if args.report:
            fixer.generate_report(mismatches, args.report)
        
        # 修正记录
        if not args.dry_run:
            fixed_records, fixed_count = fixer.fix_records(
                records,
                mismatches,
                auto_fix=args.auto_fix,
                exclude_codes=args.exclude
            )
            
            # 保存修正后的数据
            output_file = args.output or f"{Path(args.input_file).stem}_fixed{Path(args.input_file).suffix}"
            processor.save_data(fixed_records, output_file, data_format)
            
            print(f"修正完成，共修正 {fixed_count} 条记录")
            print(f"修正后的数据已保存到: {output_file}")
        else:
            print(f"检测模式：发现 {len(mismatches)} 条不匹配记录")
    
    except Exception as e:
        print(f"错误: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
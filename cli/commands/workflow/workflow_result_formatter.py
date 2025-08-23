#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工作流结果格式化工具

提供多种格式的工作流结果输出功能，包括控制台打印、JSON保存、CSV导出等。
"""

import json
import csv
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path

from .base_workflow import WorkflowResult, StockFilterResult


class WorkflowResultFormatter:
    """工作流结果格式化器"""
    
    def __init__(self):
        pass
    
    def print_console_summary(self, result: WorkflowResult, 
                            show_details: bool = True,
                            max_stocks: int = 20) -> None:
        """打印控制台摘要
        
        Args:
            result: 工作流结果
            show_details: 是否显示详细信息
            max_stocks: 最大显示股票数量
        """
        print(f"\n{'='*60}")
        print(f"工作流执行结果: {result.workflow_name}")
        print(f"{'='*60}")
        
        # 基本统计信息
        print(f"\n📊 执行统计:")
        print(f"  扫描股票数量: {result.total_scanned}")
        print(f"  符合条件股票: {result.total_qualified}")
        print(f"  合格率: {result.qualification_rate:.2f}%")
        print(f"  执行时间: {result.execution_stats.get('execution_time_seconds', 0):.2f}秒")
        print(f"  扫描时间: {result.scan_time.strftime('%Y-%m-%d %H:%M:%S')}")
        
        # 指标信息
        print(f"\n🎯 使用指标 ({len(result.indicator_configs)}个):")
        for i, config in enumerate(result.indicator_configs, 1):
            required_str = "✓" if config.required else "○"
            weight_str = "⭐" * config.weight.value
            print(f"  {i}. {required_str} {config.indicator.name} {weight_str}")
        
        # 参数信息
        params = result.workflow_parameters
        print(f"\n⚙️ 执行参数:")
        print(f"  扫描范围: {params.scan_scope}")
        if params.source:
            print(f"  数据源: {params.source}")
        if params.market:
            print(f"  市场: {params.market}")
        print(f"  筛选逻辑: {params.filter_logic.value.upper()}")
        if params.min_score_threshold:
            print(f"  最小评分阈值: {params.min_score_threshold}")
        
        # 符合条件的股票
        if result.qualified_stocks:
            print(f"\n🏆 符合条件的股票 (显示前{min(max_stocks, len(result.qualified_stocks))}只):")
            print(f"{'序号':<4} {'股票代码':<10} {'股票名称':<15} {'加权评分':<8} {'通过率':<8} {'通过指标':<20}")
            print("-" * 80)
            
            for i, stock in enumerate(result.qualified_stocks[:max_stocks], 1):
                passed_indicators = ", ".join(stock.passed_indicators[:3])  # 只显示前3个
                if len(stock.passed_indicators) > 3:
                    passed_indicators += "..."
                
                print(f"{i:<4} {stock.symbol:<10} {stock.name[:12]:<15} "
                      f"{stock.weighted_score:<8.2f} {stock.pass_rate:<8.1f}% {passed_indicators:<20}")
            
            if len(result.qualified_stocks) > max_stocks:
                print(f"... 还有 {len(result.qualified_stocks) - max_stocks} 只股票")
        else:
            print("\n❌ 未找到符合条件的股票")
        
        # 详细信息
        if show_details and result.qualified_stocks:
            print(f"\n📋 详细信息 (前5只股票):")
            for i, stock in enumerate(result.qualified_stocks[:5], 1):
                print(f"\n{i}. {stock.display_name}")
                print(f"   加权评分: {stock.weighted_score:.2f} | 总评分: {stock.total_score:.2f} | 通过率: {stock.pass_rate:.1f}%")
                
                if stock.passed_indicators:
                    print(f"   ✅ 通过指标: {', '.join(stock.passed_indicators)}")
                
                if stock.failed_indicators:
                    print(f"   ❌ 未通过指标: {', '.join(stock.failed_indicators)}")
        
        print(f"\n{'='*60}")
    
    def save_to_json(self, result: WorkflowResult, file_path: str) -> None:
        """保存为JSON格式
        
        Args:
            result: 工作流结果
            file_path: 输出文件路径
        """
        data = result.to_dict()
        
        # 确保目录存在
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"结果已保存到: {file_path}")
    
    def save_to_csv(self, result: WorkflowResult, file_path: str) -> None:
        """保存为CSV格式
        
        Args:
            result: 工作流结果
            file_path: 输出文件路径
        """
        # 确保目录存在
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)
        
        with open(file_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # 写入表头
            headers = [
                '序号', '股票代码', '市场', '股票名称', '显示名称',
                '加权评分', '总评分', '通过率(%)', 
                '通过指标数', '失败指标数', '通过指标', '失败指标'
            ]
            writer.writerow(headers)
            
            # 写入数据
            for i, stock in enumerate(result.qualified_stocks, 1):
                row = [
                    i,
                    stock.symbol,
                    stock.market,
                    stock.name,
                    stock.display_name,
                    f"{stock.weighted_score:.2f}",
                    f"{stock.total_score:.2f}",
                    f"{stock.pass_rate:.1f}",
                    len(stock.passed_indicators),
                    len(stock.failed_indicators),
                    '; '.join(stock.passed_indicators),
                    '; '.join(stock.failed_indicators)
                ]
                writer.writerow(row)
        
        print(f"CSV结果已保存到: {file_path}")
    
    def save_detailed_json(self, result: WorkflowResult, file_path: str) -> None:
        """保存详细的JSON格式（包含所有指标结果）
        
        Args:
            result: 工作流结果
            file_path: 输出文件路径
        """
        data = result.to_dict()
        
        # 添加详细的指标结果
        for stock_data in data['qualified_stocks']:
            stock = next(s for s in result.qualified_stocks if s.symbol == stock_data['symbol'])
            stock_data['detailed_indicator_results'] = stock.indicator_results
        
        # 确保目录存在
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"详细结果已保存到: {file_path}")
    
    def generate_auto_filename(self, result: WorkflowResult, 
                              format_type: str = 'json',
                              base_dir: str = '.') -> str:
        """生成自动文件名
        
        Args:
            result: 工作流结果
            format_type: 文件格式类型
            base_dir: 基础目录
            
        Returns:
            str: 生成的文件路径
        """
        timestamp = result.scan_time.strftime('%Y%m%d_%H%M%S')
        workflow_name = result.workflow_name.replace(' ', '_').replace('/', '_')
        filename = f"{workflow_name}_workflow_{timestamp}.{format_type}"
        return str(Path(base_dir) / filename)
    
    def export_summary_report(self, result: WorkflowResult, file_path: str) -> None:
        """导出摘要报告（文本格式）
        
        Args:
            result: 工作流结果
            file_path: 输出文件路径
        """
        # 确保目录存在
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(f"工作流执行报告\n")
            f.write(f"{'='*50}\n\n")
            
            # 基本信息
            f.write(f"工作流名称: {result.workflow_name}\n")
            f.write(f"执行时间: {result.scan_time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"执行耗时: {result.execution_stats.get('execution_time_seconds', 0):.2f}秒\n\n")
            
            # 统计信息
            f.write(f"统计信息:\n")
            f.write(f"  扫描股票数量: {result.total_scanned}\n")
            f.write(f"  符合条件股票: {result.total_qualified}\n")
            f.write(f"  合格率: {result.qualification_rate:.2f}%\n\n")
            
            # 使用的指标
            f.write(f"使用指标 ({len(result.indicator_configs)}个):\n")
            for i, config in enumerate(result.indicator_configs, 1):
                required_str = "必需" if config.required else "可选"
                f.write(f"  {i}. {config.indicator.name} (权重: {config.weight.name}, {required_str})\n")
            f.write("\n")
            
            # 执行参数
            params = result.workflow_parameters
            f.write(f"执行参数:\n")
            f.write(f"  扫描范围: {params.scan_scope}\n")
            if params.source:
                f.write(f"  数据源: {params.source}\n")
            if params.market:
                f.write(f"  市场: {params.market}\n")
            f.write(f"  筛选逻辑: {params.filter_logic.value.upper()}\n")
            if params.min_score_threshold:
                f.write(f"  最小评分阈值: {params.min_score_threshold}\n")
            f.write("\n")
            
            # 符合条件的股票
            if result.qualified_stocks:
                f.write(f"符合条件的股票 ({len(result.qualified_stocks)}只):\n")
                f.write(f"{'序号':<4} {'股票代码':<10} {'股票名称':<15} {'加权评分':<8} {'通过率':<8}\n")
                f.write("-" * 60 + "\n")
                
                for i, stock in enumerate(result.qualified_stocks, 1):
                    f.write(f"{i:<4} {stock.symbol:<10} {stock.name[:12]:<15} "
                           f"{stock.weighted_score:<8.2f} {stock.pass_rate:<8.1f}%\n")
            else:
                f.write("未找到符合条件的股票\n")
        
        print(f"摘要报告已保存到: {file_path}")
    
    def print_indicator_analysis(self, result: WorkflowResult) -> None:
        """打印指标分析统计
        
        Args:
            result: 工作流结果
        """
        if not result.qualified_stocks:
            print("\n❌ 无符合条件的股票，无法进行指标分析")
            return
        
        print(f"\n📈 指标分析统计:")
        print("-" * 50)
        
        # 统计每个指标的通过情况
        indicator_stats = {}
        for config in result.indicator_configs:
            indicator_name = config.indicator.name
            passed_count = sum(1 for stock in result.qualified_stocks 
                             if indicator_name in stock.passed_indicators)
            total_count = len(result.qualified_stocks)
            pass_rate = (passed_count / total_count * 100) if total_count > 0 else 0
            
            indicator_stats[indicator_name] = {
                'passed': passed_count,
                'total': total_count,
                'pass_rate': pass_rate,
                'weight': config.weight.name,
                'required': config.required
            }
        
        # 按通过率排序显示
        sorted_indicators = sorted(indicator_stats.items(), 
                                 key=lambda x: x[1]['pass_rate'], 
                                 reverse=True)
        
        print(f"{'指标名称':<20} {'通过数':<8} {'总数':<8} {'通过率':<10} {'权重':<8} {'类型':<6}")
        print("-" * 70)
        
        for indicator_name, stats in sorted_indicators:
            required_str = "必需" if stats['required'] else "可选"
            print(f"{indicator_name[:18]:<20} {stats['passed']:<8} {stats['total']:<8} "
                  f"{stats['pass_rate']:<10.1f}% {stats['weight']:<8} {required_str:<6}")
        
        print("-" * 70)


class WorkflowResultAnalyzer:
    """工作流结果分析器"""
    
    def __init__(self):
        pass
    
    def analyze_indicator_correlation(self, result: WorkflowResult) -> Dict[str, Any]:
        """分析指标相关性
        
        Args:
            result: 工作流结果
            
        Returns:
            Dict[str, Any]: 相关性分析结果
        """
        if len(result.indicator_configs) < 2 or not result.qualified_stocks:
            return {'error': '需要至少2个指标和符合条件的股票才能进行相关性分析'}
        
        indicator_names = [config.indicator.name for config in result.indicator_configs]
        correlation_matrix = {}
        
        # 计算指标间的共现率
        for i, indicator1 in enumerate(indicator_names):
            correlation_matrix[indicator1] = {}
            for j, indicator2 in enumerate(indicator_names):
                if i == j:
                    correlation_matrix[indicator1][indicator2] = 1.0
                else:
                    # 计算两个指标同时通过的股票数量
                    both_passed = sum(1 for stock in result.qualified_stocks
                                    if indicator1 in stock.passed_indicators 
                                    and indicator2 in stock.passed_indicators)
                    
                    # 计算至少一个指标通过的股票数量
                    either_passed = sum(1 for stock in result.qualified_stocks
                                      if indicator1 in stock.passed_indicators 
                                      or indicator2 in stock.passed_indicators)
                    
                    # 计算Jaccard相似系数
                    correlation = both_passed / either_passed if either_passed > 0 else 0
                    correlation_matrix[indicator1][indicator2] = correlation
        
        return {
            'correlation_matrix': correlation_matrix,
            'indicator_names': indicator_names
        }
    
    def get_top_combinations(self, result: WorkflowResult, 
                           min_indicators: int = 2) -> List[Dict[str, Any]]:
        """获取最佳指标组合
        
        Args:
            result: 工作流结果
            min_indicators: 最少指标数量
            
        Returns:
            List[Dict[str, Any]]: 指标组合列表
        """
        if not result.qualified_stocks:
            return []
        
        from itertools import combinations
        
        indicator_names = [config.indicator.name for config in result.indicator_configs]
        combinations_stats = []
        
        # 生成所有可能的指标组合
        for r in range(min_indicators, len(indicator_names) + 1):
            for combo in combinations(indicator_names, r):
                # 统计同时通过这些指标的股票数量
                matching_stocks = []
                for stock in result.qualified_stocks:
                    if all(indicator in stock.passed_indicators for indicator in combo):
                        matching_stocks.append(stock)
                
                if matching_stocks:
                    avg_score = sum(stock.weighted_score for stock in matching_stocks) / len(matching_stocks)
                    combinations_stats.append({
                        'indicators': list(combo),
                        'stock_count': len(matching_stocks),
                        'avg_weighted_score': avg_score,
                        'stocks': [stock.symbol for stock in matching_stocks]
                    })
        
        # 按平均评分排序
        combinations_stats.sort(key=lambda x: x['avg_weighted_score'], reverse=True)
        
        return combinations_stats[:10]  # 返回前10个组合
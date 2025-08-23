#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工作流示例

展示如何使用多指标股票筛选工作流系统的各种功能。
"""

import logging
from datetime import datetime
from typing import List, Dict, Any

# 导入工作流相关模块
from .. import (
    create_workflow_engine,
    create_workflow_builder,
    create_multi_indicator_workflow,
    WorkflowParameters,
    IndicatorConfig,
    IndicatorWeight,
    FilterLogic,
    WorkflowConfigManager
)

# 导入指标（这里使用示例，实际使用时需要导入真实的指标类）

from .....indicators.ma.price_below_ma import PriceBelowMAIndicator
from .....indicators.breakout import BreakoutIndicator



class WorkflowExamples:
    """工作流示例集合"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.engine = create_workflow_engine()
        self.config_manager = WorkflowConfigManager()
    
    def example_1_basic_multi_indicator_workflow(self):
        """示例1: 基础多指标工作流
        
        演示如何创建和执行一个包含多个指标的基础工作流。
        """
        print("\n" + "="*60)
        print("示例1: 基础多指标工作流")
        print("="*60)
        
        # 创建指标
        ma_indicator = PriceBelowMAIndicator(period=20, timeframe='D')
        breakout_indicator = BreakoutIndicator(period=20, threshold=0.05)
        
        # 创建指标配置
        indicator_configs = [
            IndicatorConfig(
                indicator=ma_indicator,
                weight=IndicatorWeight.HIGH,
                required=True  # 必需指标
            ),
            IndicatorConfig(
                indicator=breakout_indicator,
                weight=IndicatorWeight.MEDIUM,
                required=False
            )
        ]
        
        # 创建工作流参数
        parameters = WorkflowParameters(
            indicator_configs=indicator_configs,
            scan_scope='all',  # 扫描全部股票
            filter_logic=FilterLogic.AND,  # AND逻辑：所有必需指标都要通过
            min_score_threshold=0.6,  # 最小评分阈值
            refresh_data=True
        )
        
        # 创建并执行工作流
        workflow = create_multi_indicator_workflow("基础多指标筛选")
        
        try:
            result = self.engine.execute_workflow(
                workflow=workflow,
                parameters=parameters,
                show_progress=True,
                save_result=True
            )
            
            # 显示结果摘要
            self.engine.formatter.print_console_summary(result, show_details=True)
            
            print(f"\n✅ 示例1执行完成，找到 {result.total_qualified} 只符合条件的股票")
            
        except Exception as e:
            print(f"❌ 示例1执行失败: {str(e)}")
    
    def example_2_workflow_builder_pattern(self):
        """示例2: 使用构建器模式创建工作流
        
        演示如何使用WorkflowBuilder来构建复杂的工作流配置。
        """
        print("\n" + "="*60)
        print("示例2: 工作流构建器模式")
        print("="*60)
        
        # 使用构建器模式创建工作流
        builder = create_workflow_builder()
        
        parameters = (builder
            .set_name("技术分析工作流")
            .add_indicator(PriceBelowMAIndicator(period=10), weight='high', required=True)
            .add_indicator(PriceBelowMAIndicator(period=20), weight='medium', required=False)
            .add_indicator(BreakoutIndicator(period=20), weight='high', required=False)
            .set_scan_scope('watchlist')  # 只扫描自选股
            .set_filter_logic('or')  # OR逻辑：任一指标通过即可
            .set_min_score_threshold(0.5)
            .add_custom_param('max_results', 50)  # 最多返回50只股票
            .build_parameters()
        )
        
        # 执行工作流
        workflow = create_multi_indicator_workflow("技术分析工作流")
        
        try:
            result = self.engine.execute_workflow(
                workflow=workflow,
                parameters=parameters,
                show_progress=True
            )
            
            # 分析指标性能
            performance = workflow.analyze_indicator_performance(result)
            print("\n📊 指标性能分析:")
            for indicator_name, perf in performance.items():
                print(f"  {indicator_name}: 通过率 {perf['pass_rate']:.1f}%, "
                      f"平均得分 {perf['average_score']:.2f}")
            
            # 获取优化建议
            suggestions = workflow.suggest_optimization(result)
            if suggestions:
                print("\n💡 优化建议:")
                for suggestion in suggestions:
                    print(f"  {suggestion}")
            
            print(f"\n✅ 示例2执行完成，找到 {result.total_qualified} 只符合条件的股票")
            
        except Exception as e:
            print(f"❌ 示例2执行失败: {str(e)}")
    
    def example_3_config_management(self):
        """示例3: 配置管理
        
        演示如何保存、加载和管理工作流配置。
        """
        print("\n" + "="*60)
        print("示例3: 配置管理")
        print("="*60)
        
        # 创建一个工作流配置
        indicator_configs = [
            IndicatorConfig(
                indicator=PriceBelowMAIndicator(period=20),
                weight=IndicatorWeight.HIGH,
                required=True
            ),
            IndicatorConfig(
                indicator=BreakoutIndicator(period=15, threshold=0.03),
                weight=IndicatorWeight.MEDIUM,
                required=False
            )
        ]
        
        parameters = WorkflowParameters(
            indicator_configs=indicator_configs,
            scan_scope='market',
            market='A股',
            filter_logic=FilterLogic.AND,
            min_score_threshold=0.7,
            refresh_data=True,
            custom_params={'max_results': 30}
        )
        
        # 保存配置
        try:
            config_path = self.config_manager.save_config(
                config_name="conservative_strategy",
                parameters=parameters,
                format_type='json'
            )
            print(f"✅ 配置已保存: {config_path}")
            
            # 加载配置
            loaded_config = self.config_manager.load_config("conservative_strategy")
            print(f"✅ 配置已加载: {loaded_config.metadata.name}")
            
            # 转换为工作流参数
            loaded_parameters = self.config_manager.config_to_parameters(loaded_config)
            print(f"✅ 配置转换完成，包含 {len(loaded_parameters.indicator_configs)} 个指标")
            
            # 列出所有配置
            configs = self.config_manager.list_configs()
            print(f"\n📋 可用配置 ({len(configs)}个):")
            for config in configs:
                print(f"  - {config['name']}: {config['indicator_count']}个指标")
            
            # 执行加载的配置
            workflow = create_multi_indicator_workflow("保守策略工作流")
            result = self.engine.execute_workflow(
                workflow=workflow,
                parameters=loaded_parameters,
                show_progress=True
            )
            
            print(f"\n✅ 示例3执行完成，找到 {result.total_qualified} 只符合条件的股票")
            
        except Exception as e:
            print(f"❌ 示例3执行失败: {str(e)}")
    
    def example_4_batch_execution(self):
        """示例4: 批量执行工作流
        
        演示如何批量执行多个不同的工作流配置。
        """
        print("\n" + "="*60)
        print("示例4: 批量执行工作流")
        print("="*60)
        
        # 定义多个工作流配置
        workflow_configs = [
            {
                'name': '短期技术分析',
                'workflow_type': 'multi_indicator',
                'parameters': {
                    'indicator_configs': [
                        IndicatorConfig(
                            indicator=PriceBelowMAIndicator(period=5),
                            weight=IndicatorWeight.HIGH,
                            required=True
                        ),
                        IndicatorConfig(
                            indicator=BreakoutIndicator(period=10),
                            weight=IndicatorWeight.MEDIUM,
                            required=False
                        )
                    ],
                    'scan_scope': 'all',
                    'filter_logic': FilterLogic.AND,
                    'min_score_threshold': 0.6,
                    'refresh_data': False,
                    'custom_params': {'max_results': 20}
                }
            },
            {
                'name': '中期趋势分析',
                'workflow_type': 'multi_indicator',
                'parameters': {
                    'indicator_configs': [
                        IndicatorConfig(
                            indicator=PriceBelowMAIndicator(period=20),
                            weight=IndicatorWeight.HIGH,
                            required=True
                        )
                    ],
                    'scan_scope': 'watchlist',
                    'filter_logic': FilterLogic.OR,
                    'min_score_threshold': 0.5,
                    'refresh_data': False,
                    'custom_params': {'max_results': 30}
                }
            }
        ]
        
        try:
            # 批量执行
            results = self.engine.batch_execute(
                workflow_configs=workflow_configs,
                show_progress=True,
                save_results=True
            )
            
            # 汇总结果
            print("\n📊 批量执行结果汇总:")
            total_qualified = 0
            for i, result in enumerate(results, 1):
                print(f"  {i}. {result.workflow_name}: {result.total_qualified} 只股票")
                total_qualified += result.total_qualified
            
            print(f"\n✅ 示例4执行完成，总共找到 {total_qualified} 只符合条件的股票")
            
            # 显示引擎统计
            self.engine.print_stats()
            
        except Exception as e:
            print(f"❌ 示例4执行失败: {str(e)}")
    
    def example_5_smart_workflow(self):
        """示例5: 智能工作流
        
        演示如何使用智能工作流的自适应功能。
        """
        print("\n" + "="*60)
        print("示例5: 智能工作流")
        print("="*60)
        
        try:
            from ..multi_indicator_workflow import SmartMultiIndicatorWorkflow
            
            # 创建智能工作流
            smart_workflow = SmartMultiIndicatorWorkflow(
                name="智能技术分析工作流",
                enable_adaptive_weights=True,
                enable_dynamic_thresholds=True
            )
            
            # 创建参数
            indicator_configs = [
                IndicatorConfig(
                    indicator=PriceBelowMAIndicator(period=20),
                    weight=IndicatorWeight.HIGH,
                    required=True
                ),
                IndicatorConfig(
                    indicator=BreakoutIndicator(period=20),
                    weight=IndicatorWeight.MEDIUM,
                    required=False
                )
            ]
            
            parameters = WorkflowParameters(
                indicator_configs=indicator_configs,
                scan_scope='all',
                filter_logic=FilterLogic.AND,
                min_score_threshold=0.6,
                refresh_data=False
            )
            
            # 执行多次以积累学习数据
            print("🧠 执行智能学习过程...")
            for i in range(3):
                print(f"\n第 {i+1} 次执行:")
                result = self.engine.execute_workflow(
                    workflow=smart_workflow,
                    parameters=parameters,
                    show_progress=False
                )
                
                # 让工作流从结果中学习
                smart_workflow.learn_from_execution(result)
                print(f"  找到 {result.total_qualified} 只股票")
            
            # 获取学习洞察
            insights = smart_workflow.get_learning_insights()
            print("\n🎯 学习洞察:")
            print(f"  总执行次数: {insights['total_executions']}")
            print(f"  平均符合条件股票数: {insights['avg_qualified_stocks']:.1f}")
            print(f"  平均合格率: {insights['avg_qualification_rate']:.1f}%")
            
            if 'most_effective_indicators' in insights:
                print("\n📈 最有效指标排名:")
                for indicator in insights['most_effective_indicators'][:3]:
                    print(f"  {indicator['indicator']}: 效果 {indicator['avg_effectiveness']:.2f}")
            
            if insights.get('optimization_suggestions'):
                print("\n💡 优化建议:")
                for suggestion in insights['optimization_suggestions']:
                    print(f"  {suggestion}")
            
            print(f"\n✅ 示例5执行完成")
            
        except Exception as e:
            print(f"❌ 示例5执行失败: {str(e)}")
    
    def run_all_examples(self):
        """运行所有示例"""
        print("\n🚀 开始运行工作流示例集合")
        print("="*80)
        
        examples = [
            self.example_1_basic_multi_indicator_workflow,
            self.example_2_workflow_builder_pattern,
            self.example_3_config_management,
            self.example_4_batch_execution,
            self.example_5_smart_workflow
        ]
        
        for i, example in enumerate(examples, 1):
            try:
                print(f"\n🔄 运行示例 {i}/{len(examples)}...")
                example()
                print(f"✅ 示例 {i} 完成")
            except Exception as e:
                print(f"❌ 示例 {i} 失败: {str(e)}")
                self.logger.error(f"示例 {i} 执行失败", exc_info=True)
        
        print("\n🎉 所有示例执行完成！")
        print("="*80)


def main():
    """主函数 - 运行示例"""
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # 创建并运行示例
    examples = WorkflowExamples()
    
    print("工作流系统示例")
    print("选择要运行的示例:")
    print("1. 基础多指标工作流")
    print("2. 工作流构建器模式")
    print("3. 配置管理")
    print("4. 批量执行工作流")
    print("5. 智能工作流")
    print("0. 运行所有示例")
    
    try:
        choice = input("\n请输入选择 (0-5): ").strip()
        
        if choice == '1':
            examples.example_1_basic_multi_indicator_workflow()
        elif choice == '2':
            examples.example_2_workflow_builder_pattern()
        elif choice == '3':
            examples.example_3_config_management()
        elif choice == '4':
            examples.example_4_batch_execution()
        elif choice == '5':
            examples.example_5_smart_workflow()
        elif choice == '0':
            examples.run_all_examples()
        else:
            print("无效选择")
            
    except KeyboardInterrupt:
        print("\n\n👋 用户取消操作")
    except Exception as e:
        print(f"\n❌ 执行失败: {str(e)}")


if __name__ == '__main__':
    main()
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工作流系统快速入门脚本

这个脚本提供了一个简单的交互式界面，帮助用户快速上手多指标股票筛选工作流系统。
"""

import sys
import os
from typing import List, Dict, Any

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

try:
    from . import (
        create_workflow_engine,
        create_workflow_builder,
        create_multi_indicator_workflow,
        WorkflowParameters,
        IndicatorConfig,
        IndicatorWeight,
        FilterLogic,
        WorkflowConfigManager
    )
except ImportError:
    print("❌ 无法导入工作流模块，请检查安装")
    sys.exit(1)

# 尝试导入一些常用指标
try:
    from ....indicators.ma.price_below_ma import PriceBelowMAIndicator
    from ....indicators.breakout import BreakoutIndicator
    INDICATORS_AVAILABLE = True
except ImportError:
    print("⚠️  无法导入指标模块，将使用模拟指标")
    INDICATORS_AVAILABLE = False
    
    # 创建模拟指标用于演示
    from ...indicators.base_indicator import BaseIndicator
    
    class PriceBelowMAIndicator(BaseIndicator):
        def __init__(self, period: int = 20, timeframe: str = 'D'):
            super().__init__()
            self.name = f"价格低于{period}日均线"
            self.params = {'period': period, 'timeframe': timeframe}
        
        def calculate(self, stock):
            return {
                'passed': True,
                'score': 0.8,
                'current_price': 10.5,
                'ma_price': 11.2,
                'deviation': -6.25
            }
    
    class BreakoutIndicator(BaseIndicator):
        def __init__(self, period: int = 20, threshold: float = 0.05):
            super().__init__()
            self.name = f"{period}日突破指标"
            self.params = {'period': period, 'threshold': threshold}
        
        def calculate(self, stock):
            return {
                'passed': True,
                'score': 0.9,
                'breakout_type': 'upward',
                'strength': 0.08
            }
    
    class VolumeIndicator(BaseIndicator):
        def __init__(self, multiplier: float = 2.0):
            super().__init__()
            self.name = f"成交量放大{multiplier}倍"
            self.params = {'multiplier': multiplier}
        
        def calculate(self, stock):
            return {
                'passed': False,
                'score': 0.3,
                'volume_ratio': 1.5,
                'avg_volume': 1000000
            }


class QuickStartGuide:
    """快速入门指南"""
    
    def __init__(self):
        self.engine = create_workflow_engine()
        self.config_manager = WorkflowConfigManager()
        
        # 预定义的指标选项
        self.available_indicators = {
            '1': {
                'name': '价格低于20日均线',
                'class': PriceBelowMAIndicator,
                'params': {'period': 20, 'timeframe': 'D'},
                'description': '筛选当前价格低于20日移动平均线的股票'
            },
            '2': {
                'name': '价格低于10日均线',
                'class': PriceBelowMAIndicator,
                'params': {'period': 10, 'timeframe': 'D'},
                'description': '筛选当前价格低于10日移动平均线的股票'
            },
            '3': {
                'name': '20日突破指标',
                'class': BreakoutIndicator,
                'params': {'period': 20, 'threshold': 0.05},
                'description': '检测20日内的价格突破（阈值5%）'
            },
            '4': {
                'name': '成交量放大2倍',
                'class': VolumeIndicator,
                'params': {'multiplier': 2.0},
                'description': '筛选成交量放大2倍以上的股票'
            },
            '5': {
                'name': '成交量放大1.5倍',
                'class': VolumeIndicator,
                'params': {'multiplier': 1.5},
                'description': '筛选成交量放大1.5倍以上的股票'
            }
        }
    
    def show_welcome(self):
        """显示欢迎信息"""
        print("\n" + "="*60)
        print("🚀 多指标股票筛选工作流系统 - 快速入门")
        print("="*60)
        print("\n欢迎使用工作流系统！")
        print("这个系统可以帮助您：")
        print("✅ 组合多个技术指标进行股票筛选")
        print("✅ 灵活配置筛选逻辑和权重")
        print("✅ 保存和重用筛选策略")
        print("✅ 导出结果为多种格式")
        
        if not INDICATORS_AVAILABLE:
            print("\n⚠️  注意：当前使用模拟指标进行演示")
    
    def select_indicators(self) -> List[IndicatorConfig]:
        """选择指标"""
        print("\n📊 第一步：选择筛选指标")
        print("-" * 40)
        
        # 显示可用指标
        print("可用指标：")
        for key, indicator in self.available_indicators.items():
            print(f"  {key}. {indicator['name']} - {indicator['description']}")
        
        selected_configs = []
        
        while True:
            print(f"\n已选择 {len(selected_configs)} 个指标")
            choice = input("请选择指标编号 (1-5)，或输入 'done' 完成选择: ").strip()
            
            if choice.lower() == 'done':
                if len(selected_configs) == 0:
                    print("❌ 至少需要选择一个指标")
                    continue
                break
            
            if choice not in self.available_indicators:
                print("❌ 无效选择，请重新输入")
                continue
            
            # 检查是否已选择
            indicator_info = self.available_indicators[choice]
            if any(config.indicator.name == indicator_info['name'] for config in selected_configs):
                print(f"⚠️  指标 '{indicator_info['name']}' 已经选择过了")
                continue
            
            # 选择权重
            print(f"\n为指标 '{indicator_info['name']}' 选择权重：")
            print("  1. 高权重 (0.9)")
            print("  2. 中等权重 (0.6)")
            print("  3. 低权重 (0.3)")
            
            weight_choice = input("请选择权重 (1-3): ").strip()
            weight_map = {
                '1': IndicatorWeight.HIGH,
                '2': IndicatorWeight.MEDIUM,
                '3': IndicatorWeight.LOW
            }
            
            if weight_choice not in weight_map:
                print("❌ 无效权重选择，使用默认中等权重")
                weight = IndicatorWeight.MEDIUM
            else:
                weight = weight_map[weight_choice]
            
            # 是否必需
            required_choice = input("这个指标是否必需？(y/n): ").strip().lower()
            required = required_choice == 'y'
            
            # 创建指标实例
            indicator_class = indicator_info['class']
            indicator_params = indicator_info['params']
            indicator = indicator_class(**indicator_params)
            
            # 创建配置
            config = IndicatorConfig(
                indicator=indicator,
                weight=weight,
                required=required
            )
            
            selected_configs.append(config)
            print(f"✅ 已添加指标: {indicator_info['name']}")
        
        return selected_configs
    
    def configure_workflow(self, indicator_configs: List[IndicatorConfig]) -> WorkflowParameters:
        """配置工作流参数"""
        print("\n⚙️  第二步：配置工作流参数")
        print("-" * 40)
        
        # 选择扫描范围
        print("选择扫描范围：")
        print("  1. 全部股票 (all)")
        print("  2. 自选股 (watchlist)")
        print("  3. A股市场 (market)")
        
        scope_choice = input("请选择扫描范围 (1-3): ").strip()
        scope_map = {
            '1': 'all',
            '2': 'watchlist', 
            '3': 'market'
        }
        
        scan_scope = scope_map.get(scope_choice, 'all')
        market = 'A股' if scan_scope == 'market' else None
        
        # 选择筛选逻辑
        print("\n选择筛选逻辑：")
        print("  1. AND逻辑 - 所有必需指标都要通过")
        print("  2. OR逻辑 - 任一指标通过即可")
        print("  3. 加权逻辑 - 基于权重的综合评分")
        
        logic_choice = input("请选择筛选逻辑 (1-3): ").strip()
        logic_map = {
            '1': FilterLogic.AND,
            '2': FilterLogic.OR,
            '3': FilterLogic.WEIGHTED
        }
        
        filter_logic = logic_map.get(logic_choice, FilterLogic.AND)
        
        # 设置评分阈值
        print("\n设置最小评分阈值 (0.0-1.0):")
        try:
            threshold_input = input("请输入阈值 (默认0.6): ").strip()
            min_score_threshold = float(threshold_input) if threshold_input else 0.6
            min_score_threshold = max(0.0, min(1.0, min_score_threshold))
        except ValueError:
            print("❌ 无效输入，使用默认阈值 0.6")
            min_score_threshold = 0.6
        
        # 是否刷新数据
        refresh_choice = input("\n是否刷新数据？(y/n，默认y): ").strip().lower()
        refresh_data = refresh_choice != 'n'
        
        # 创建参数
        parameters = WorkflowParameters(
            indicator_configs=indicator_configs,
            scan_scope=scan_scope,
            market=market,
            filter_logic=filter_logic,
            min_score_threshold=min_score_threshold,
            refresh_data=refresh_data,
            custom_params={'max_results': 50}  # 限制结果数量
        )
        
        return parameters
    
    def execute_workflow(self, parameters: WorkflowParameters):
        """执行工作流"""
        print("\n🚀 第三步：执行工作流")
        print("-" * 40)
        
        # 创建工作流
        workflow_name = input("请输入工作流名称 (默认'快速入门工作流'): ").strip()
        if not workflow_name:
            workflow_name = "快速入门工作流"
        
        workflow = create_multi_indicator_workflow(workflow_name)
        
        print(f"\n正在执行工作流 '{workflow_name}'...")
        print("参数摘要：")
        print(f"  - 指标数量: {len(parameters.indicator_configs)}")
        print(f"  - 扫描范围: {parameters.scan_scope}")
        print(f"  - 筛选逻辑: {parameters.filter_logic.value}")
        print(f"  - 评分阈值: {parameters.min_score_threshold}")
        
        try:
            # 执行工作流
            result = self.engine.execute_workflow(
                workflow=workflow,
                parameters=parameters,
                show_progress=True,
                save_result=True
            )
            
            # 显示结果
            print("\n" + "="*50)
            print("📊 执行结果")
            print("="*50)
            
            self.engine.formatter.print_console_summary(result, show_details=True)
            
            # 询问是否保存配置
            save_config = input("\n是否保存此配置以便后续使用？(y/n): ").strip().lower()
            if save_config == 'y':
                config_name = input("请输入配置名称: ").strip()
                if config_name:
                    try:
                        config_path = self.config_manager.save_config(
                            config_name=config_name,
                            parameters=parameters,
                            format_type='json'
                        )
                        print(f"✅ 配置已保存: {config_path}")
                    except Exception as e:
                        print(f"❌ 保存配置失败: {str(e)}")
            
            # 询问是否导出结果
            export_result = input("\n是否导出结果？(y/n): ").strip().lower()
            if export_result == 'y':
                print("选择导出格式：")
                print("  1. JSON格式")
                print("  2. CSV格式")
                print("  3. 摘要报告")
                
                format_choice = input("请选择格式 (1-3): ").strip()
                
                try:
                    if format_choice == '1':
                        path = self.engine.formatter.save_json(result)
                        print(f"✅ JSON文件已保存: {path}")
                    elif format_choice == '2':
                        path = self.engine.formatter.save_csv(result)
                        print(f"✅ CSV文件已保存: {path}")
                    elif format_choice == '3':
                        path = self.engine.formatter.generate_summary_report(result)
                        print(f"✅ 摘要报告已保存: {path}")
                    else:
                        print("❌ 无效选择")
                except Exception as e:
                    print(f"❌ 导出失败: {str(e)}")
            
            return result
            
        except Exception as e:
            print(f"❌ 工作流执行失败: {str(e)}")
            return None
    
    def show_next_steps(self):
        """显示后续步骤建议"""
        print("\n" + "="*50)
        print("🎯 后续步骤建议")
        print("="*50)
        
        print("\n恭喜！您已经成功完成了第一个工作流。接下来您可以：")
        print("\n📚 学习更多功能：")
        print("  - 查看 README.md 了解详细使用指南")
        print("  - 运行 examples/example_workflows.py 查看更多示例")
        print("  - 尝试智能工作流的自适应功能")
        
        print("\n🔧 自定义开发：")
        print("  - 创建自定义指标类")
        print("  - 开发专属的工作流逻辑")
        print("  - 集成到您的交易系统中")
        
        print("\n⚡ 性能优化：")
        print("  - 启用数据缓存机制")
        print("  - 使用并行处理加速")
        print("  - 配置合适的批处理大小")
        
        print("\n📊 策略优化：")
        print("  - 对筛选结果进行回测验证")
        print("  - 分析指标的相关性和有效性")
        print("  - 根据市场变化调整参数")
    
    def run(self):
        """运行快速入门流程"""
        try:
            # 显示欢迎信息
            self.show_welcome()
            
            # 等待用户确认
            input("\n按回车键开始... ")
            
            # 选择指标
            indicator_configs = self.select_indicators()
            
            # 配置工作流
            parameters = self.configure_workflow(indicator_configs)
            
            # 执行工作流
            result = self.execute_workflow(parameters)
            
            if result:
                # 显示后续步骤
                self.show_next_steps()
            
            print("\n🎉 快速入门完成！感谢使用工作流系统！")
            
        except KeyboardInterrupt:
            print("\n\n👋 用户取消操作，再见！")
        except Exception as e:
            print(f"\n❌ 发生错误: {str(e)}")
            print("请检查系统配置或联系技术支持")


def main():
    """主函数"""
    guide = QuickStartGuide()
    guide.run()


if __name__ == '__main__':
    main()
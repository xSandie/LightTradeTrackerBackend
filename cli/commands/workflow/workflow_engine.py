#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工作流执行引擎

负责协调和执行多指标股票筛选工作流，提供统一的执行接口和结果处理。
"""

import time
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional, Type
from concurrent.futures import ThreadPoolExecutor, as_completed

from .base_workflow import (
    BaseWorkflow, WorkflowParameters, WorkflowResult, 
    StockFilterResult, IndicatorConfig, FilterLogic
)
from .workflow_result_formatter import WorkflowResultFormatter, WorkflowResultAnalyzer
from ..scan.base_scan_command import BaseScanCommand
from ....indicators.base_indicator import BaseIndicator
from ....core.models import Stock


class WorkflowEngine:
    """工作流执行引擎"""
    
    def __init__(self, 
                 max_workers: int = 4,
                 enable_parallel: bool = True,
                 logger: Optional[logging.Logger] = None):
        """
        初始化工作流引擎
        
        Args:
            max_workers: 最大并行工作线程数
            enable_parallel: 是否启用并行处理
            logger: 日志记录器
        """
        self.max_workers = max_workers
        self.enable_parallel = enable_parallel
        self.logger = logger or logging.getLogger(__name__)
        self.formatter = WorkflowResultFormatter()
        self.analyzer = WorkflowResultAnalyzer()
        
        # 注册的工作流类型
        self._registered_workflows: Dict[str, Type[BaseWorkflow]] = {}
        
        # 执行统计
        self.execution_stats = {
            'total_executions': 0,
            'successful_executions': 0,
            'failed_executions': 0,
            'total_execution_time': 0.0
        }
    
    def register_workflow(self, name: str, workflow_class: Type[BaseWorkflow]) -> None:
        """注册工作流类型
        
        Args:
            name: 工作流名称
            workflow_class: 工作流类
        """
        if not issubclass(workflow_class, BaseWorkflow):
            raise ValueError(f"工作流类 {workflow_class.__name__} 必须继承自 BaseWorkflow")
        
        self._registered_workflows[name] = workflow_class
        self.logger.info(f"已注册工作流: {name} -> {workflow_class.__name__}")
    
    def get_registered_workflows(self) -> Dict[str, Type[BaseWorkflow]]:
        """获取已注册的工作流
        
        Returns:
            Dict[str, Type[BaseWorkflow]]: 已注册的工作流字典
        """
        return self._registered_workflows.copy()
    
    def create_workflow(self, workflow_name: str, **kwargs) -> BaseWorkflow:
        """创建工作流实例
        
        Args:
            workflow_name: 工作流名称
            **kwargs: 工作流构造参数
            
        Returns:
            BaseWorkflow: 工作流实例
            
        Raises:
            ValueError: 工作流未注册
        """
        if workflow_name not in self._registered_workflows:
            available = ', '.join(self._registered_workflows.keys())
            raise ValueError(f"未注册的工作流: {workflow_name}。可用工作流: {available}")
        
        workflow_class = self._registered_workflows[workflow_name]
        return workflow_class(**kwargs)
    
    def execute_workflow(self, 
                        workflow: BaseWorkflow,
                        parameters: WorkflowParameters,
                        show_progress: bool = True,
                        save_result: bool = False,
                        output_dir: str = '.') -> WorkflowResult:
        """执行工作流
        
        Args:
            workflow: 工作流实例
            parameters: 工作流参数
            show_progress: 是否显示进度
            save_result: 是否保存结果
            output_dir: 输出目录
            
        Returns:
            WorkflowResult: 执行结果
        """
        start_time = time.time()
        self.execution_stats['total_executions'] += 1
        
        try:
            self.logger.info(f"开始执行工作流: {workflow.__class__.__name__}")
            
            if show_progress:
                print(f"\n🚀 开始执行工作流: {workflow.__class__.__name__}")
                print(f"📋 使用指标: {len(parameters.indicator_configs)}个")
                print(f"⚙️ 筛选逻辑: {parameters.filter_logic.value.upper()}")
                print(f"🎯 扫描范围: {parameters.scan_scope}")
            
            # 执行工作流
            if self.enable_parallel and len(parameters.indicator_configs) > 1:
                result = self._execute_parallel(workflow, parameters, show_progress)
            else:
                result = self._execute_sequential(workflow, parameters, show_progress)
            
            # 记录执行时间
            execution_time = time.time() - start_time
            result.execution_stats['execution_time_seconds'] = execution_time
            self.execution_stats['total_execution_time'] += execution_time
            self.execution_stats['successful_executions'] += 1
            
            self.logger.info(f"工作流执行完成，耗时: {execution_time:.2f}秒，"
                           f"符合条件股票: {result.total_qualified}只")
            
            # 保存结果
            if save_result:
                self._save_workflow_result(result, output_dir)
            
            return result
            
        except Exception as e:
            self.execution_stats['failed_executions'] += 1
            self.logger.error(f"工作流执行失败: {str(e)}", exc_info=True)
            raise
    
    def _execute_sequential(self, 
                          workflow: BaseWorkflow,
                          parameters: WorkflowParameters,
                          show_progress: bool) -> WorkflowResult:
        """顺序执行工作流
        
        Args:
            workflow: 工作流实例
            parameters: 工作流参数
            show_progress: 是否显示进度
            
        Returns:
            WorkflowResult: 执行结果
        """
        if show_progress:
            print("🔄 使用顺序执行模式...")
        
        return workflow.execute(parameters)
    
    def _execute_parallel(self, 
                         workflow: BaseWorkflow,
                         parameters: WorkflowParameters,
                         show_progress: bool) -> WorkflowResult:
        """并行执行工作流（指标级别并行）
        
        Args:
            workflow: 工作流实例
            parameters: 工作流参数
            show_progress: 是否显示进度
            
        Returns:
            WorkflowResult: 执行结果
        """
        if show_progress:
            print(f"⚡ 使用并行执行模式 (最大{self.max_workers}个线程)...")
        
        # 获取股票列表
        stocks = workflow._get_stock_list(parameters)
        if not stocks:
            return WorkflowResult(
                workflow_name=workflow.__class__.__name__,
                workflow_parameters=parameters,
                indicator_configs=parameters.indicator_configs,
                qualified_stocks=[],
                total_scanned=0,
                scan_time=datetime.now(),
                execution_stats={}
            )
        
        # 刷新数据
        workflow._refresh_data(parameters, stocks)
        
        # 并行执行指标筛选
        stock_results = self._parallel_filter_stocks(workflow, parameters, stocks, show_progress)
        
        # 后处理结果
        final_results = workflow._post_process_results(stock_results, parameters)
        
        return WorkflowResult(
            workflow_name=workflow.__class__.__name__,
            workflow_parameters=parameters,
            indicator_configs=parameters.indicator_configs,
            qualified_stocks=final_results,
            total_scanned=len(stocks),
            scan_time=datetime.now(),
            execution_stats={}
        )
    
    def _parallel_filter_stocks(self, 
                               workflow: BaseWorkflow,
                               parameters: WorkflowParameters,
                               stocks: List[Stock],
                               show_progress: bool) -> List[StockFilterResult]:
        """并行筛选股票
        
        Args:
            workflow: 工作流实例
            parameters: 工作流参数
            stocks: 股票列表
            show_progress: 是否显示进度
            
        Returns:
            List[StockFilterResult]: 筛选结果列表
        """
        stock_results = []
        completed_count = 0
        total_count = len(stocks)
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # 提交任务
            future_to_stock = {
                executor.submit(workflow._filter_single_stock, stock, parameters): stock
                for stock in stocks
            }
            
            # 收集结果
            for future in as_completed(future_to_stock):
                stock = future_to_stock[future]
                completed_count += 1
                
                try:
                    result = future.result()
                    if result:
                        stock_results.append(result)
                    
                    if show_progress and completed_count % max(1, total_count // 20) == 0:
                        progress = (completed_count / total_count) * 100
                        print(f"\r📊 筛选进度: {progress:.1f}% ({completed_count}/{total_count})", end='', flush=True)
                        
                except Exception as e:
                    self.logger.warning(f"筛选股票 {stock.symbol} 时出错: {str(e)}")
        
        if show_progress:
            print(f"\r✅ 筛选完成: 100.0% ({total_count}/{total_count})")
        
        return stock_results
    
    def _save_workflow_result(self, result: WorkflowResult, output_dir: str) -> None:
        """保存工作流结果
        
        Args:
            result: 工作流结果
            output_dir: 输出目录
        """
        try:
            # 生成文件名
            json_file = self.formatter.generate_auto_filename(result, 'json', output_dir)
            csv_file = self.formatter.generate_auto_filename(result, 'csv', output_dir)
            report_file = self.formatter.generate_auto_filename(result, 'txt', output_dir)
            
            # 保存多种格式
            self.formatter.save_to_json(result, json_file)
            self.formatter.save_to_csv(result, csv_file)
            self.formatter.export_summary_report(result, report_file)
            
            self.logger.info(f"工作流结果已保存到: {output_dir}")
            
        except Exception as e:
            self.logger.error(f"保存工作流结果失败: {str(e)}")
    
    def batch_execute(self, 
                     workflow_configs: List[Dict[str, Any]],
                     show_progress: bool = True,
                     save_results: bool = True,
                     output_dir: str = '.') -> List[WorkflowResult]:
        """批量执行工作流
        
        Args:
            workflow_configs: 工作流配置列表
            show_progress: 是否显示进度
            save_results: 是否保存结果
            output_dir: 输出目录
            
        Returns:
            List[WorkflowResult]: 执行结果列表
        """
        results = []
        
        for i, config in enumerate(workflow_configs, 1):
            try:
                if show_progress:
                    print(f"\n{'='*60}")
                    print(f"执行批量任务 {i}/{len(workflow_configs)}: {config.get('name', 'Unknown')}")
                    print(f"{'='*60}")
                
                # 创建工作流
                workflow = self.create_workflow(
                    config['workflow_type'],
                    **config.get('workflow_args', {})
                )
                
                # 创建参数
                parameters = WorkflowParameters(**config['parameters'])
                
                # 执行工作流
                result = self.execute_workflow(
                    workflow=workflow,
                    parameters=parameters,
                    show_progress=show_progress,
                    save_result=save_results,
                    output_dir=output_dir
                )
                
                results.append(result)
                
            except Exception as e:
                self.logger.error(f"批量执行第{i}个工作流失败: {str(e)}")
                if show_progress:
                    print(f"❌ 执行失败: {str(e)}")
        
        if show_progress:
            print(f"\n🎉 批量执行完成，成功: {len(results)}/{len(workflow_configs)}")
        
        return results
    
    def get_execution_stats(self) -> Dict[str, Any]:
        """获取执行统计信息
        
        Returns:
            Dict[str, Any]: 统计信息
        """
        stats = self.execution_stats.copy()
        
        if stats['total_executions'] > 0:
            stats['success_rate'] = (stats['successful_executions'] / stats['total_executions']) * 100
            stats['avg_execution_time'] = stats['total_execution_time'] / stats['total_executions']
        else:
            stats['success_rate'] = 0.0
            stats['avg_execution_time'] = 0.0
        
        return stats
    
    def reset_stats(self) -> None:
        """重置执行统计"""
        self.execution_stats = {
            'total_executions': 0,
            'successful_executions': 0,
            'failed_executions': 0,
            'total_execution_time': 0.0
        }
        self.logger.info("执行统计已重置")
    
    def print_stats(self) -> None:
        """打印执行统计信息"""
        stats = self.get_execution_stats()
        
        print(f"\n📊 工作流引擎执行统计:")
        print(f"{'='*40}")
        print(f"总执行次数: {stats['total_executions']}")
        print(f"成功执行: {stats['successful_executions']}")
        print(f"失败执行: {stats['failed_executions']}")
        print(f"成功率: {stats['success_rate']:.1f}%")
        print(f"总执行时间: {stats['total_execution_time']:.2f}秒")
        print(f"平均执行时间: {stats['avg_execution_time']:.2f}秒")
        print(f"已注册工作流: {len(self._registered_workflows)}个")
        print(f"{'='*40}")


class WorkflowBuilder:
    """工作流构建器"""
    
    def __init__(self):
        self.workflow_name: Optional[str] = None
        self.indicator_configs: List[IndicatorConfig] = []
        self.scan_scope: str = 'all'
        self.source: Optional[str] = None
        self.market: Optional[str] = None
        self.filter_logic: FilterLogic = FilterLogic.AND
        self.min_score_threshold: Optional[float] = None
        self.refresh_data: bool = True
        self.custom_params: Dict[str, Any] = {}
    
    def set_name(self, name: str) -> 'WorkflowBuilder':
        """设置工作流名称"""
        self.workflow_name = name
        return self
    
    def add_indicator(self, 
                     indicator: BaseIndicator,
                     weight: str = 'medium',
                     required: bool = False) -> 'WorkflowBuilder':
        """添加指标"""
        from .base_workflow import IndicatorWeight
        
        weight_enum = IndicatorWeight.from_string(weight)
        config = IndicatorConfig(
            indicator=indicator,
            weight=weight_enum,
            required=required
        )
        self.indicator_configs.append(config)
        return self
    
    def set_scan_scope(self, scope: str) -> 'WorkflowBuilder':
        """设置扫描范围"""
        self.scan_scope = scope
        return self
    
    def set_source(self, source: str) -> 'WorkflowBuilder':
        """设置数据源"""
        self.source = source
        return self
    
    def set_market(self, market: str) -> 'WorkflowBuilder':
        """设置市场"""
        self.market = market
        return self
    
    def set_filter_logic(self, logic: str) -> 'WorkflowBuilder':
        """设置筛选逻辑"""
        self.filter_logic = FilterLogic(logic.lower())
        return self
    
    def set_min_score_threshold(self, threshold: float) -> 'WorkflowBuilder':
        """设置最小评分阈值"""
        self.min_score_threshold = threshold
        return self
    
    def set_refresh_data(self, refresh: bool) -> 'WorkflowBuilder':
        """设置是否刷新数据"""
        self.refresh_data = refresh
        return self
    
    def add_custom_param(self, key: str, value: Any) -> 'WorkflowBuilder':
        """添加自定义参数"""
        self.custom_params[key] = value
        return self
    
    def build_parameters(self) -> WorkflowParameters:
        """构建工作流参数"""
        if not self.indicator_configs:
            raise ValueError("至少需要添加一个指标")
        
        return WorkflowParameters(
            indicator_configs=self.indicator_configs,
            scan_scope=self.scan_scope,
            source=self.source,
            market=self.market,
            filter_logic=self.filter_logic,
            min_score_threshold=self.min_score_threshold,
            refresh_data=self.refresh_data,
            custom_params=self.custom_params
        )
    
    def build_config(self) -> Dict[str, Any]:
        """构建工作流配置字典"""
        return {
            'name': self.workflow_name or 'Custom Workflow',
            'workflow_type': 'multi_indicator',  # 默认类型
            'workflow_args': {},
            'parameters': {
                'indicator_configs': self.indicator_configs,
                'scan_scope': self.scan_scope,
                'source': self.source,
                'market': self.market,
                'filter_logic': self.filter_logic,
                'min_score_threshold': self.min_score_threshold,
                'refresh_data': self.refresh_data,
                'custom_params': self.custom_params
            }
        }
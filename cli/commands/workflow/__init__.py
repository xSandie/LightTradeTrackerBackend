#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工作流模块

提供多指标股票筛选工作流的完整解决方案，包括：
- 基础工作流抽象类
- 具体的多指标工作流实现
- 工作流执行引擎
- 结果格式化和分析工具
- 配置管理功能
"""

# 导入核心类
from .base_workflow import (
    BaseWorkflow,
    WorkflowParameters,
    WorkflowResult,
    StockFilterResult,
    IndicatorConfig,
    IndicatorWeight,
    FilterLogic
)

from .multi_indicator_workflow import (
    MultiIndicatorWorkflow,
    SmartMultiIndicatorWorkflow
)

from .workflow_engine import (
    WorkflowEngine,
    WorkflowBuilder
)

from .workflow_result_formatter import (
    WorkflowResultFormatter,
    WorkflowResultAnalyzer
)

from .workflow_config import (
    WorkflowConfigManager,
    WorkflowConfigData,
    WorkflowConfigMetadata,
    WorkflowConfigValidator
)

# 版本信息
__version__ = "1.0.0"
__author__ = "Investment Analysis System"

# 导出的公共接口
__all__ = [
    # 基础类
    'BaseWorkflow',
    'WorkflowParameters',
    'WorkflowResult',
    'StockFilterResult',
    'IndicatorConfig',
    'IndicatorWeight',
    'FilterLogic',
    
    # 工作流实现
    'MultiIndicatorWorkflow',
    'SmartMultiIndicatorWorkflow',
    
    # 执行引擎
    'WorkflowEngine',
    'WorkflowBuilder',
    
    # 结果处理
    'WorkflowResultFormatter',
    'WorkflowResultAnalyzer',
    
    # 配置管理
    'WorkflowConfigManager',
    'WorkflowConfigData',
    'WorkflowConfigMetadata',
    'WorkflowConfigValidator',
    
    # 便捷函数
    'create_workflow_engine',
    'create_workflow_builder',
    'create_multi_indicator_workflow'
]


# 便捷函数
def create_workflow_engine(max_workers: int = 4, 
                          enable_parallel: bool = True) -> WorkflowEngine:
    """创建工作流执行引擎
    
    Args:
        max_workers: 最大并行工作线程数
        enable_parallel: 是否启用并行处理
        
    Returns:
        WorkflowEngine: 工作流引擎实例
    """
    engine = WorkflowEngine(max_workers=max_workers, enable_parallel=enable_parallel)
    
    # 注册默认工作流类型
    engine.register_workflow('multi_indicator', MultiIndicatorWorkflow)
    engine.register_workflow('smart_multi_indicator', SmartMultiIndicatorWorkflow)
    
    return engine


def create_workflow_builder() -> WorkflowBuilder:
    """创建工作流构建器
    
    Returns:
        WorkflowBuilder: 工作流构建器实例
    """
    return WorkflowBuilder()


def create_multi_indicator_workflow(name: str = "多指标筛选工作流") -> MultiIndicatorWorkflow:
    """创建多指标工作流
    
    Args:
        name: 工作流名称
        
    Returns:
        MultiIndicatorWorkflow: 多指标工作流实例
    """
    return MultiIndicatorWorkflow(name=name)


# 模块级别的配置
DEFAULT_CONFIG_DIR = "./workflow_configs"
DEFAULT_OUTPUT_DIR = "./workflow_results"

# 支持的文件格式
SUPPORTED_CONFIG_FORMATS = ['.json', '.yaml', '.yml']
SUPPORTED_OUTPUT_FORMATS = ['json', 'csv', 'txt']

# 默认参数
DEFAULT_WORKFLOW_PARAMS = {
    'scan_scope': 'all',
    'filter_logic': 'and',
    'refresh_data': True,
    'min_score_threshold': None
}

# 日志配置
import logging

# 创建模块级别的日志记录器
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# 如果没有处理器，添加一个控制台处理器
if not logger.handlers:
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)


def get_module_info() -> dict:
    """获取模块信息
    
    Returns:
        dict: 模块信息字典
    """
    return {
        'name': 'workflow',
        'version': __version__,
        'author': __author__,
        'description': '多指标股票筛选工作流系统',
        'supported_config_formats': SUPPORTED_CONFIG_FORMATS,
        'supported_output_formats': SUPPORTED_OUTPUT_FORMATS,
        'default_config_dir': DEFAULT_CONFIG_DIR,
        'default_output_dir': DEFAULT_OUTPUT_DIR
    }


def print_module_info():
    """打印模块信息"""
    info = get_module_info()
    print(f"\n{'='*50}")
    print(f"工作流模块信息")
    print(f"{'='*50}")
    print(f"模块名称: {info['name']}")
    print(f"版本: {info['version']}")
    print(f"作者: {info['author']}")
    print(f"描述: {info['description']}")
    print(f"支持的配置格式: {', '.join(info['supported_config_formats'])}")
    print(f"支持的输出格式: {', '.join(info['supported_output_formats'])}")
    print(f"默认配置目录: {info['default_config_dir']}")
    print(f"默认输出目录: {info['default_output_dir']}")
    print(f"{'='*50}")
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工作流配置管理

提供工作流配置文件的加载、保存、验证和管理功能。
"""

import json
import yaml

import logging
from pathlib import Path
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass, asdict
from datetime import datetime

from .base_workflow import (
    WorkflowParameters, IndicatorConfig, FilterLogic, IndicatorWeight
)
from ....indicators.base_indicator import BaseIndicator


@dataclass
class WorkflowConfigMetadata:
    """工作流配置元数据"""
    name: str
    description: str
    version: str
    author: str
    created_at: datetime
    updated_at: datetime
    tags: List[str]


@dataclass
class WorkflowConfigData:
    """工作流配置数据"""
    metadata: WorkflowConfigMetadata
    parameters: Dict[str, Any]
    indicators: List[Dict[str, Any]]
    custom_settings: Dict[str, Any]


class WorkflowConfigManager:
    """工作流配置管理器"""
    
    def __init__(self, 
                 config_dir: str = "./workflow_configs",
                 logger: Optional[logging.Logger] = None):
        """
        初始化配置管理器
        
        Args:
            config_dir: 配置文件目录
            logger: 日志记录器
        """
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.logger = logger or logging.getLogger(__name__)
        
        # 支持的配置文件格式
        self.supported_formats = ['.json', '.yaml', '.yml']
        
        # 配置缓存
        self._config_cache: Dict[str, WorkflowConfigData] = {}
    
    def save_config(self, 
                   config_name: str,
                   parameters: WorkflowParameters,
                   metadata: Optional[WorkflowConfigMetadata] = None,
                   format_type: str = 'json') -> str:
        """保存工作流配置
        
        Args:
            config_name: 配置名称
            parameters: 工作流参数
            metadata: 配置元数据
            format_type: 文件格式 ('json' 或 'yaml')
            
        Returns:
            str: 保存的配置文件路径
        """
        if format_type not in ['json', 'yaml', 'yml']:
            raise ValueError(f"不支持的格式: {format_type}")
        
        # 创建默认元数据
        if metadata is None:
            metadata = WorkflowConfigMetadata(
                name=config_name,
                description=f"工作流配置: {config_name}",
                version="1.0.0",
                author="System",
                created_at=datetime.now(),
                updated_at=datetime.now(),
                tags=[]
            )
        
        # 序列化指标配置
        indicators_data = []
        for config in parameters.indicator_configs:
            indicator_data = {
                'class_name': config.indicator.__class__.__name__,
                'module_path': config.indicator.__class__.__module__,
                'name': config.indicator.name,
                'params': getattr(config.indicator, 'params', {}),
                'weight': config.weight.name,
                'required': config.required
            }
            indicators_data.append(indicator_data)
        
        # 创建配置数据
        config_data = WorkflowConfigData(
            metadata=metadata,
            parameters={
                'scan_scope': parameters.scan_scope,
                'source': parameters.source,
                'market': parameters.market,
                'filter_logic': parameters.filter_logic.value,
                'min_score_threshold': parameters.min_score_threshold,
                'refresh_data': parameters.refresh_data,
                'custom_params': parameters.custom_params
            },
            indicators=indicators_data,
            custom_settings={}
        )
        
        # 保存文件
        file_path = self.config_dir / f"{config_name}.{format_type}"
        
        if format_type == 'json':
            self._save_json_config(file_path, config_data)
        else:
            self._save_yaml_config(file_path, config_data)
        
        # 更新缓存
        self._config_cache[config_name] = config_data
        
        self.logger.info(f"配置已保存: {file_path}")
        return str(file_path)
    
    def load_config(self, config_name: str) -> WorkflowConfigData:
        """加载工作流配置
        
        Args:
            config_name: 配置名称
            
        Returns:
            WorkflowConfigData: 配置数据
            
        Raises:
            FileNotFoundError: 配置文件不存在
            ValueError: 配置格式错误
        """
        # 检查缓存
        if config_name in self._config_cache:
            return self._config_cache[config_name]
        
        # 查找配置文件
        config_file = self._find_config_file(config_name)
        if not config_file:
            raise FileNotFoundError(f"未找到配置文件: {config_name}")
        
        # 加载配置
        if config_file.suffix == '.json':
            config_data = self._load_json_config(config_file)
        else:
            config_data = self._load_yaml_config(config_file)
        
        # 验证配置
        self._validate_config(config_data)
        
        # 更新缓存
        self._config_cache[config_name] = config_data
        
        self.logger.info(f"配置已加载: {config_file}")
        return config_data
    
    def _find_config_file(self, config_name: str) -> Optional[Path]:
        """查找配置文件
        
        Args:
            config_name: 配置名称
            
        Returns:
            Optional[Path]: 配置文件路径
        """
        for ext in self.supported_formats:
            file_path = self.config_dir / f"{config_name}{ext}"
            if file_path.exists():
                return file_path
        return None
    
    def _save_json_config(self, file_path: Path, config_data: WorkflowConfigData) -> None:
        """保存JSON格式配置
        
        Args:
            file_path: 文件路径
            config_data: 配置数据
        """
        data = asdict(config_data)
        
        # 处理datetime序列化
        data['metadata']['created_at'] = data['metadata']['created_at'].isoformat()
        data['metadata']['updated_at'] = data['metadata']['updated_at'].isoformat()
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def _save_yaml_config(self, file_path: Path, config_data: WorkflowConfigData) -> None:
        """保存YAML格式配置
        
        Args:
            file_path: 文件路径
            config_data: 配置数据
        """
        data = asdict(config_data)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            yaml.dump(data, f, default_flow_style=False, allow_unicode=True)
    
    def _load_json_config(self, file_path: Path) -> WorkflowConfigData:
        """加载JSON格式配置
        
        Args:
            file_path: 文件路径
            
        Returns:
            WorkflowConfigData: 配置数据
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        return self._parse_config_data(data)
    
    def _load_yaml_config(self, file_path: Path) -> WorkflowConfigData:
        """加载YAML格式配置
        
        Args:
            file_path: 文件路径
            
        Returns:
            WorkflowConfigData: 配置数据
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        
        return self._parse_config_data(data)
    
    def _parse_config_data(self, data: Dict[str, Any]) -> WorkflowConfigData:
        """解析配置数据
        
        Args:
            data: 原始数据字典
            
        Returns:
            WorkflowConfigData: 配置数据对象
        """
        # 解析元数据
        metadata_dict = data['metadata']
        metadata = WorkflowConfigMetadata(
            name=metadata_dict['name'],
            description=metadata_dict['description'],
            version=metadata_dict['version'],
            author=metadata_dict['author'],
            created_at=self._parse_datetime(metadata_dict['created_at']),
            updated_at=self._parse_datetime(metadata_dict['updated_at']),
            tags=metadata_dict.get('tags', [])
        )
        
        return WorkflowConfigData(
            metadata=metadata,
            parameters=data['parameters'],
            indicators=data['indicators'],
            custom_settings=data.get('custom_settings', {})
        )
    
    def _parse_datetime(self, dt_str: Union[str, datetime]) -> datetime:
        """解析日期时间
        
        Args:
            dt_str: 日期时间字符串或对象
            
        Returns:
            datetime: 日期时间对象
        """
        if isinstance(dt_str, datetime):
            return dt_str
        
        try:
            return datetime.fromisoformat(dt_str)
        except ValueError:
            return datetime.now()
    
    def _validate_config(self, config_data: WorkflowConfigData) -> None:
        """验证配置数据
        
        Args:
            config_data: 配置数据
            
        Raises:
            ValueError: 配置验证失败
        """
        # 验证必需字段
        required_fields = ['scan_scope', 'filter_logic']
        for field in required_fields:
            if field not in config_data.parameters:
                raise ValueError(f"缺少必需参数: {field}")
        
        # 验证筛选逻辑
        filter_logic = config_data.parameters['filter_logic']
        if filter_logic not in ['and', 'or']:
            raise ValueError(f"无效的筛选逻辑: {filter_logic}")
        
        # 验证指标配置
        if not config_data.indicators:
            raise ValueError("至少需要配置一个指标")
        
        for indicator in config_data.indicators:
            required_indicator_fields = ['class_name', 'name', 'weight']
            for field in required_indicator_fields:
                if field not in indicator:
                    raise ValueError(f"指标配置缺少必需字段: {field}")
    
    def config_to_parameters(self, config_data: WorkflowConfigData) -> WorkflowParameters:
        """将配置数据转换为工作流参数
        
        Args:
            config_data: 配置数据
            
        Returns:
            WorkflowParameters: 工作流参数
        """
        # 重建指标配置
        indicator_configs = []
        for indicator_data in config_data.indicators:
            # 动态导入指标类
            indicator = self._create_indicator_from_config(indicator_data)
            
            # 创建指标配置
            weight = IndicatorWeight.from_string(indicator_data['weight'])
            config = IndicatorConfig(
                indicator=indicator,
                weight=weight,
                required=indicator_data.get('required', False)
            )
            indicator_configs.append(config)
        
        # 创建工作流参数
        params = config_data.parameters
        return WorkflowParameters(
            indicator_configs=indicator_configs,
            scan_scope=params['scan_scope'],
            source=params.get('source'),
            market=params.get('market'),
            filter_logic=FilterLogic(params['filter_logic']),
            min_score_threshold=params.get('min_score_threshold'),
            refresh_data=params.get('refresh_data', True),
            custom_params=params.get('custom_params', {})
        )
    
    def _create_indicator_from_config(self, indicator_data: Dict[str, Any]) -> BaseIndicator:
        """从配置创建指标实例
        
        Args:
            indicator_data: 指标配置数据
            
        Returns:
            BaseIndicator: 指标实例
        """
        try:
            # 动态导入模块
            module_path = indicator_data.get('module_path')
            class_name = indicator_data['class_name']
            
            if module_path:
                import importlib
                module = importlib.import_module(module_path)
                indicator_class = getattr(module, class_name)
            else:
                # 尝试从常见位置导入
                try:
                    import importlib
                    # 尝试从indicators包导入
                    indicators_module = importlib.import_module('....indicators', __name__)
                    indicator_class = getattr(indicators_module, class_name, None)
                    
                    if not indicator_class:
                        # 尝试从具体的指标模块导入
                        submodules = ['ma', 'breakout', 'volume', 'technical']
                        for submodule in submodules:
                            try:
                                sub_module = importlib.import_module(f'....indicators.{submodule}', __name__)
                                indicator_class = getattr(sub_module, class_name, None)
                                if indicator_class:
                                    break
                            except ImportError:
                                continue
                    
                    if not indicator_class:
                        raise ImportError(f"无法找到指标类: {class_name}")
                        
                except ImportError as e:
                    raise ImportError(f"无法导入指标类 {class_name}: {str(e)}")
            
            # 创建实例
            params = indicator_data.get('params', {})
            return indicator_class(**params)
            
        except Exception as e:
            self.logger.error(f"创建指标实例失败: {str(e)}")
            raise ValueError(f"无法创建指标 {indicator_data['name']}: {str(e)}")
    
    def list_configs(self) -> List[Dict[str, Any]]:
        """列出所有配置
        
        Returns:
            List[Dict[str, Any]]: 配置列表
        """
        configs = []
        
        for file_path in self.config_dir.glob('*'):
            if file_path.suffix in self.supported_formats:
                try:
                    config_name = file_path.stem
                    config_data = self.load_config(config_name)
                    
                    configs.append({
                        'name': config_name,
                        'file_path': str(file_path),
                        'metadata': asdict(config_data.metadata),
                        'indicator_count': len(config_data.indicators)
                    })
                except Exception as e:
                    self.logger.warning(f"加载配置 {file_path} 失败: {str(e)}")
        
        return sorted(configs, key=lambda x: x['metadata']['updated_at'], reverse=True)
    
    def delete_config(self, config_name: str) -> bool:
        """删除配置
        
        Args:
            config_name: 配置名称
            
        Returns:
            bool: 是否删除成功
        """
        config_file = self._find_config_file(config_name)
        if not config_file:
            return False
        
        try:
            config_file.unlink()
            
            # 清除缓存
            if config_name in self._config_cache:
                del self._config_cache[config_name]
            
            self.logger.info(f"配置已删除: {config_file}")
            return True
            
        except Exception as e:
            self.logger.error(f"删除配置失败: {str(e)}")
            return False
    
    def copy_config(self, source_name: str, target_name: str) -> str:
        """复制配置
        
        Args:
            source_name: 源配置名称
            target_name: 目标配置名称
            
        Returns:
            str: 新配置文件路径
        """
        source_config = self.load_config(source_name)
        
        # 更新元数据
        source_config.metadata.name = target_name
        source_config.metadata.created_at = datetime.now()
        source_config.metadata.updated_at = datetime.now()
        
        # 保存新配置
        return self.save_config(
            target_name,
            self.config_to_parameters(source_config),
            source_config.metadata
        )
    
    def export_config(self, config_name: str, export_path: str) -> None:
        """导出配置到指定路径
        
        Args:
            config_name: 配置名称
            export_path: 导出路径
        """
        config_data = self.load_config(config_name)
        export_file = Path(export_path)
        
        if export_file.suffix == '.json':
            self._save_json_config(export_file, config_data)
        else:
            self._save_yaml_config(export_file, config_data)
        
        self.logger.info(f"配置已导出到: {export_path}")
    
    def import_config(self, import_path: str, config_name: Optional[str] = None) -> str:
        """从指定路径导入配置
        
        Args:
            import_path: 导入路径
            config_name: 配置名称（可选）
            
        Returns:
            str: 导入的配置名称
        """
        import_file = Path(import_path)
        if not import_file.exists():
            raise FileNotFoundError(f"导入文件不存在: {import_path}")
        
        # 加载配置
        if import_file.suffix == '.json':
            config_data = self._load_json_config(import_file)
        else:
            config_data = self._load_yaml_config(import_file)
        
        # 使用指定名称或原名称
        final_name = config_name or config_data.metadata.name
        
        # 保存到配置目录
        parameters = self.config_to_parameters(config_data)
        self.save_config(final_name, parameters, config_data.metadata)
        
        self.logger.info(f"配置已导入: {final_name}")
        return final_name
    
    def clear_cache(self) -> None:
        """清空配置缓存"""
        self._config_cache.clear()
        self.logger.info("配置缓存已清空")


class WorkflowConfigValidator:
    """工作流配置验证器"""
    
    @staticmethod
    def validate_parameters(parameters: Dict[str, Any]) -> List[str]:
        """验证工作流参数
        
        Args:
            parameters: 参数字典
            
        Returns:
            List[str]: 验证错误列表
        """
        errors = []
        
        # 检查必需参数
        required_params = ['scan_scope', 'filter_logic']
        for param in required_params:
            if param not in parameters:
                errors.append(f"缺少必需参数: {param}")
        
        # 验证扫描范围
        if 'scan_scope' in parameters:
            valid_scopes = ['all', 'watchlist', 'market']
            if parameters['scan_scope'] not in valid_scopes:
                errors.append(f"无效的扫描范围: {parameters['scan_scope']}，有效值: {valid_scopes}")
        
        # 验证筛选逻辑
        if 'filter_logic' in parameters:
            valid_logics = ['and', 'or']
            if parameters['filter_logic'] not in valid_logics:
                errors.append(f"无效的筛选逻辑: {parameters['filter_logic']}，有效值: {valid_logics}")
        
        # 验证评分阈值
        if 'min_score_threshold' in parameters:
            threshold = parameters['min_score_threshold']
            if threshold is not None and (not isinstance(threshold, (int, float)) or threshold < 0):
                errors.append("最小评分阈值必须是非负数")
        
        return errors
    
    @staticmethod
    def validate_indicators(indicators: List[Dict[str, Any]]) -> List[str]:
        """验证指标配置
        
        Args:
            indicators: 指标配置列表
            
        Returns:
            List[str]: 验证错误列表
        """
        errors = []
        
        if not indicators:
            errors.append("至少需要配置一个指标")
            return errors
        
        valid_weights = ['low', 'medium', 'high']
        
        for i, indicator in enumerate(indicators):
            prefix = f"指标 {i+1}"
            
            # 检查必需字段
            required_fields = ['class_name', 'name', 'weight']
            for field in required_fields:
                if field not in indicator:
                    errors.append(f"{prefix} 缺少必需字段: {field}")
            
            # 验证权重
            if 'weight' in indicator and indicator['weight'] not in valid_weights:
                errors.append(f"{prefix} 无效的权重: {indicator['weight']}，有效值: {valid_weights}")
            
            # 验证必需标志
            if 'required' in indicator and not isinstance(indicator['required'], bool):
                errors.append(f"{prefix} required字段必须是布尔值")
        
        return errors
    
    @staticmethod
    def validate_config(config_data: WorkflowConfigData) -> List[str]:
        """验证完整配置
        
        Args:
            config_data: 配置数据
            
        Returns:
            List[str]: 验证错误列表
        """
        errors = []
        
        # 验证参数
        param_errors = WorkflowConfigValidator.validate_parameters(config_data.parameters)
        errors.extend(param_errors)
        
        # 验证指标
        indicator_errors = WorkflowConfigValidator.validate_indicators(config_data.indicators)
        errors.extend(indicator_errors)
        
        return errors
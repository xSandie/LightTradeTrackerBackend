#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工作流基础抽象类

提供多指标股票筛选的通用框架，支持动态添加和组合多个筛选指标。
所有具体的工作流实现都应继承此基类。
"""

import os
import sys
import logging
from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Dict, Any, Optional, Union, Tuple
from dataclasses import dataclass, asdict
from enum import Enum

# 添加项目根目录到路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
sys.path.insert(0, project_root)

try:
    from config.database import DatabaseManager
    from repositories.tag_repository import TagRepository
    from repositories.a_stock_market_repository import AStockMarketRepository
    from repositories.stock_repository import DailyStockRepository
    from services.stock_refresh_service import StockRefreshService
    from indicators.base_indicator import BaseIndicator
    from core.exceptions import StockAnalysisException
except ImportError as e:
    print(f"导入错误: {e}")
    print("请确保项目依赖已正确安装")
    raise


class FilterLogic(Enum):
    """筛选逻辑类型"""
    AND = "and"  # 所有条件都必须满足
    OR = "or"    # 任一条件满足即可


class IndicatorWeight(Enum):
    """指标权重"""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 5


@dataclass
class IndicatorConfig:
    """指标配置"""
    indicator: BaseIndicator
    params: Dict[str, Any]
    weight: IndicatorWeight = IndicatorWeight.MEDIUM
    required: bool = True  # 是否为必需指标
    description: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'indicator_name': self.indicator.name,
            'params': self.params,
            'weight': self.weight.value,
            'required': self.required,
            'description': self.description or self.indicator.description
        }


@dataclass
class WorkflowParameters:
    """工作流参数"""
    scan_scope: str = 'watchlist'  # 'watchlist' or 'all'
    source: Optional[str] = None
    market: Optional[str] = None
    refresh_data: bool = True
    force_refresh_days: Optional[int] = None
    filter_logic: FilterLogic = FilterLogic.AND
    min_score_threshold: Optional[float] = None  # 最小评分阈值
    max_results: Optional[int] = None  # 最大结果数量
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return asdict(self)


@dataclass
class StockFilterResult:
    """单只股票的筛选结果"""
    symbol: str
    market: str
    name: str
    display_name: str
    passed_indicators: List[str]  # 通过的指标名称列表
    failed_indicators: List[str]  # 未通过的指标名称列表
    indicator_results: Dict[str, Dict[str, Any]]  # 各指标的详细结果
    total_score: float  # 总评分
    weighted_score: float  # 加权评分
    pass_rate: float  # 通过率（通过的指标数/总指标数）
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return asdict(self)


@dataclass
class WorkflowResult:
    """工作流执行结果"""
    qualified_stocks: List[StockFilterResult]
    total_scanned: int
    total_qualified: int
    scan_time: datetime
    workflow_name: str
    workflow_parameters: WorkflowParameters
    indicator_configs: List[IndicatorConfig]
    execution_stats: Dict[str, Any]  # 执行统计信息
    
    @property
    def qualification_rate(self) -> float:
        """合格率"""
        if self.total_scanned == 0:
            return 0.0
        return self.total_qualified / self.total_scanned * 100
    
    def get_top_stocks(self, n: int = 10, sort_by: str = 'weighted_score') -> List[StockFilterResult]:
        """获取评分最高的前N只股票"""
        if sort_by not in ['total_score', 'weighted_score', 'pass_rate']:
            sort_by = 'weighted_score'
        
        sorted_stocks = sorted(
            self.qualified_stocks, 
            key=lambda x: getattr(x, sort_by), 
            reverse=True
        )
        return sorted_stocks[:n]
    
    def get_stocks_by_indicators(self, indicator_names: List[str]) -> List[StockFilterResult]:
        """获取通过指定指标的股票"""
        result = []
        for stock in self.qualified_stocks:
            if all(name in stock.passed_indicators for name in indicator_names):
                result.append(stock)
        return result
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'qualified_stocks': [stock.to_dict() for stock in self.qualified_stocks],
            'total_scanned': self.total_scanned,
            'total_qualified': self.total_qualified,
            'qualification_rate': self.qualification_rate,
            'scan_time': self.scan_time.isoformat(),
            'workflow_name': self.workflow_name,
            'workflow_parameters': self.workflow_parameters.to_dict(),
            'indicator_configs': [config.to_dict() for config in self.indicator_configs],
            'execution_stats': self.execution_stats
        }


class BaseWorkflow(ABC):
    """工作流基础抽象类
    
    定义了多指标股票筛选工作流的通用接口和执行流程。
    具体的工作流需要继承此类并实现抽象方法。
    """
    
    def __init__(self, name: str, description: str = ""):
        """初始化工作流
        
        Args:
            name: 工作流名称
            description: 工作流描述
        """
        self.name = name
        self.description = description
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        
        # 初始化数据库和仓库
        self.db_manager = DatabaseManager()
        self.tag_repo = TagRepository(self.db_manager)
        self.a_stock_repo = AStockMarketRepository(self.db_manager)
        self.stock_repo = DailyStockRepository(self.db_manager)
        self.refresh_service = StockRefreshService(self.db_manager)
        
        # 指标配置列表
        self.indicator_configs: List[IndicatorConfig] = []
        
        # 设置指标
        self._setup_indicators()
    
    @abstractmethod
    def _setup_indicators(self) -> None:
        """设置工作流使用的指标
        
        子类需要在此方法中添加所需的指标配置。
        例如：self.add_indicator(indicator, params, weight, required)
        """
        pass
    
    def add_indicator(self, 
                     indicator: BaseIndicator, 
                     params: Dict[str, Any], 
                     weight: IndicatorWeight = IndicatorWeight.MEDIUM,
                     required: bool = True,
                     description: Optional[str] = None) -> None:
        """添加指标到工作流
        
        Args:
            indicator: 指标实例
            params: 指标参数
            weight: 指标权重
            required: 是否为必需指标
            description: 指标描述
        """
        config = IndicatorConfig(
            indicator=indicator,
            params=params,
            weight=weight,
            required=required,
            description=description
        )
        self.indicator_configs.append(config)
        self.logger.info(f"添加指标: {indicator.name} (权重: {weight.name}, 必需: {required})")
    
    def remove_indicator(self, indicator_name: str) -> bool:
        """移除指标
        
        Args:
            indicator_name: 指标名称
            
        Returns:
            bool: 是否成功移除
        """
        for i, config in enumerate(self.indicator_configs):
            if config.indicator.name == indicator_name:
                self.indicator_configs.pop(i)
                self.logger.info(f"移除指标: {indicator_name}")
                return True
        return False
    
    def get_indicator_config(self, indicator_name: str) -> Optional[IndicatorConfig]:
        """获取指标配置
        
        Args:
            indicator_name: 指标名称
            
        Returns:
            Optional[IndicatorConfig]: 指标配置或None
        """
        for config in self.indicator_configs:
            if config.indicator.name == indicator_name:
                return config
        return None
    
    def execute(self, **kwargs) -> WorkflowResult:
        """执行工作流
        
        Args:
            **kwargs: 工作流参数
            
        Returns:
            WorkflowResult: 工作流执行结果
        """
        start_time = datetime.now()
        
        # 1. 解析参数
        params = self._parse_parameters(**kwargs)
        
        # 2. 获取股票列表
        stocks = self._get_stock_list(params)
        if not stocks:
            return self._create_empty_result(params, start_time)
        
        # 3. 刷新数据
        if params.refresh_data:
            self._refresh_stock_data(stocks, params.force_refresh_days)
        
        # 4. 执行筛选
        qualified_stocks = self._filter_stocks(stocks, params)
        
        # 5. 应用后处理
        qualified_stocks = self._post_process_results(qualified_stocks, params)
        
        # 6. 创建结果
        end_time = datetime.now()
        execution_stats = {
            'execution_time_seconds': (end_time - start_time).total_seconds(),
            'indicators_count': len(self.indicator_configs),
            'required_indicators_count': sum(1 for c in self.indicator_configs if c.required),
            'optional_indicators_count': sum(1 for c in self.indicator_configs if not c.required)
        }
        
        result = WorkflowResult(
            qualified_stocks=qualified_stocks,
            total_scanned=len(stocks),
            total_qualified=len(qualified_stocks),
            scan_time=start_time,
            workflow_name=self.name,
            workflow_parameters=params,
            indicator_configs=self.indicator_configs.copy(),
            execution_stats=execution_stats
        )
        
        return result
    
    def _parse_parameters(self, **kwargs) -> WorkflowParameters:
        """解析工作流参数
        
        Args:
            **kwargs: 参数字典
            
        Returns:
            WorkflowParameters: 解析后的参数对象
        """
        return WorkflowParameters(
            scan_scope=kwargs.get('scan_scope', 'watchlist'),
            source=kwargs.get('source'),
            market=kwargs.get('market'),
            refresh_data=kwargs.get('refresh_data', True),
            force_refresh_days=kwargs.get('force_refresh_days'),
            filter_logic=FilterLogic(kwargs.get('filter_logic', 'and')),
            min_score_threshold=kwargs.get('min_score_threshold'),
            max_results=kwargs.get('max_results')
        )
    
    def _get_stock_list(self, params: WorkflowParameters) -> List[Dict[str, Any]]:
        """获取股票列表
        
        Args:
            params: 工作流参数
            
        Returns:
            List[Dict[str, Any]]: 股票列表
        """
        if params.scan_scope == 'all':
            return self._get_all_stocks(params.market)
        else:
            return self._get_watchlist(params.source, params.market)
    
    def _get_watchlist(self, source: Optional[str] = None, 
                      market: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取自选股票列表 (通过 'Watchlist' 标签)"""
        try:
            # 使用 'Watchlist' 标签获取股票
            stocks = self.tag_repo.get_stocks_by_tag('Watchlist')
            
            # 过滤市场
            if market:
                stocks = [s for s in stocks if s['market'].lower() == market.lower()]
                
            # 转换格式
            result = []
            for item in stocks:
                result.append({
                    'symbol': item['symbol'],
                    'market': item['market'],
                    'name': '', # 暂无名称
                    'source': 'tag:Watchlist'
                })
            return result
        except Exception as e:
            self.logger.error(f"获取自选股票列表失败: {str(e)}")
            return []
    
    def _get_all_stocks(self, market: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取全市场股票列表"""
        try:
            a_stocks = self.a_stock_repo.get_all_stocks(is_active=True)
            stocks = []
            for stock in a_stocks:
                if market and market != 'cn':
                    continue
                stocks.append({
                    'symbol': stock.symbol,
                    'market': 'cn',
                    'name': stock.name or '',
                    'source': 'a_stock_market'
                })
            return stocks
        except Exception as e:
            self.logger.error(f"获取全市场股票列表失败: {str(e)}")
            return []
    
    def _refresh_stock_data(self, stocks: List[Dict[str, Any]], 
                           force_refresh_days: Optional[int] = None) -> None:
        """刷新股票数据"""
        print(f"\n刷新 {len(stocks)} 只股票的数据...")
        
        stock_tuples = [(stock['symbol'], stock['market']) for stock in stocks]
        try:
            if force_refresh_days is not None:
                if force_refresh_days == 0:
                    print("执行强制全量刷新")
                    self.refresh_service.batch_refresh_stocks(stock_tuples, mode='full')
                else:
                    from datetime import timedelta
                    end_date = datetime.now().strftime('%Y-%m-%d')
                    start_date = (datetime.now() - timedelta(days=force_refresh_days)).strftime('%Y-%m-%d')
                    print(f"强制刷新最近 {force_refresh_days} 天的数据 ({start_date} ~ {end_date})")
                    self.refresh_service.batch_refresh_stocks(
                        stock_tuples, mode='range', start_date=start_date, end_date=end_date
                    )
            else:
                self.refresh_service.batch_refresh_stocks(stock_tuples, mode='incremental')
            
            print("数据刷新完成")
        except Exception as e:
            self.logger.error(f"批量刷新失败: {str(e)}")
    
    @abstractmethod
    def _filter_stocks(self, stocks: List[Dict[str, Any]], 
                      params: WorkflowParameters) -> List[StockFilterResult]:
        """执行股票筛选
        
        Args:
            stocks: 股票列表
            params: 工作流参数
            
        Returns:
            List[StockFilterResult]: 筛选结果列表
        """
        pass
    
    def _post_process_results(self, results: List[StockFilterResult], 
                             params: WorkflowParameters) -> List[StockFilterResult]:
        """后处理结果
        
        Args:
            results: 原始筛选结果
            params: 工作流参数
            
        Returns:
            List[StockFilterResult]: 处理后的结果
        """
        # 应用评分阈值过滤
        if params.min_score_threshold is not None:
            results = [r for r in results if r.weighted_score >= params.min_score_threshold]
        
        # 按加权评分排序
        results.sort(key=lambda x: x.weighted_score, reverse=True)
        
        # 限制结果数量
        if params.max_results is not None:
            results = results[:params.max_results]
        
        return results
    
    def _create_empty_result(self, params: WorkflowParameters, 
                           scan_time: datetime) -> WorkflowResult:
        """创建空结果"""
        return WorkflowResult(
            qualified_stocks=[],
            total_scanned=0,
            total_qualified=0,
            scan_time=scan_time,
            workflow_name=self.name,
            workflow_parameters=params,
            indicator_configs=self.indicator_configs.copy(),
            execution_stats={'execution_time_seconds': 0.0}
        )
    
    def print_summary(self) -> None:
        """打印工作流摘要信息"""
        print(f"\n=== 工作流摘要: {self.name} ===")
        print(f"描述: {self.description}")
        print(f"指标数量: {len(self.indicator_configs)}")
        print("\n指标列表:")
        for i, config in enumerate(self.indicator_configs, 1):
            required_str = "必需" if config.required else "可选"
            print(f"  {i}. {config.indicator.name} (权重: {config.weight.name}, {required_str})")
            if config.description:
                print(f"     描述: {config.description}")
    
    def __str__(self) -> str:
        return f"{self.name}: {self.description}"
    
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}(name='{self.name}', indicators={len(self.indicator_configs)})>"
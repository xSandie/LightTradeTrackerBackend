#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多指标股票筛选工作流

实现支持动态添加和组合多个筛选指标的具体工作流类。
"""

import logging
from datetime import datetime
from typing import List, Dict, Any, Optional, Set
from collections import defaultdict

from config.database import DatabaseManager

from .base_workflow import (
    BaseWorkflow, WorkflowParameters, WorkflowResult, 
    StockFilterResult, IndicatorConfig, FilterLogic, IndicatorWeight
)
from ..scan.base_scan_command import BaseScanCommand
from ....indicators.base_indicator import BaseIndicator
from ....core.models import Stock
from ....models.scan_interface import ScanInterface


class MultiIndicatorWorkflow(BaseWorkflow):
    """多指标股票筛选工作流
    
    支持同时应用多个筛选指标，并根据配置的逻辑（AND/OR）
    和权重系统来筛选和评分股票。
    """
    
    def __init__(self, 
                 name: str = "多指标筛选工作流",
                 scan_interface: Optional[ScanInterface] = None,
                 logger: Optional[logging.Logger] = None):
        """
        初始化多指标工作流
        
        Args:
            name: 工作流名称
            scan_interface: 扫描接口实例
            logger: 日志记录器
        """
        super().__init__()
        self.name = name
        self.scan_interface = scan_interface
        self.logger = logger or logging.getLogger(__name__)
        
        # 缓存已计算的指标结果，避免重复计算
        self._indicator_cache: Dict[str, Dict[str, Any]] = {}
        
        # 统计信息
        self.stats = {
            'total_indicators_executed': 0,
            'cache_hits': 0,
            'cache_misses': 0
        }
    
    def _get_stock_list(self, parameters: WorkflowParameters) -> List[Stock]:
        """获取股票列表
        
        Args:
            parameters: 工作流参数
            
        Returns:
            List[Stock]: 股票列表
        """
        try:
            if self.scan_interface:
                # 使用扫描接口获取股票列表
                if parameters.scan_scope == 'watchlist':
                    stocks = self.scan_interface.get_watchlist_stocks()
                elif parameters.scan_scope == 'market':
                    stocks = self.scan_interface.get_market_stocks(
                        market=parameters.market or 'A股'
                    )
                else:
                    # 默认获取全部A股
                    stocks = self.scan_interface.get_all_stocks()
            else:
                # 使用默认方式获取股票列表
                from repositories.stock_repository import DailyStockRepository
                
                db_manager = DatabaseManager()
                stock_repo = DailyStockRepository(db_manager)
                
                if parameters.scan_scope == 'watchlist':
                    source = getattr(parameters, 'watchlist_source', 'default')
                    stock_tuples = stock_repo.get_watchlist_stocks(source)
                elif parameters.market:
                    stock_tuples = stock_repo.get_stocks_by_market(parameters.market)
                else:
                    stock_tuples = stock_repo.get_all_stocks()
                
                # 将元组列表转换为 Stock 对象列表
                stocks = [Stock(symbol=symbol, market=market) for symbol, market in stock_tuples]
            
            self.logger.info(f"获取到 {len(stocks)} 只股票用于筛选")
            return stocks
            
        except Exception as e:
            self.logger.error(f"获取股票列表失败: {str(e)}")
            return []
    
    def _refresh_data(self, parameters: WorkflowParameters, stocks: List[Stock]) -> None:
        """刷新股票数据
        
        Args:
            parameters: 工作流参数
            stocks: 股票列表
        """
        if not parameters.refresh_data:
            self.logger.info("跳过数据刷新")
            return
        
        try:
            self.logger.info(f"开始刷新 {len(stocks)} 只股票的数据...")
            
            # 批量刷新数据
            if self.scan_interface and hasattr(self.scan_interface, 'refresh_batch_data'):
                self.scan_interface.refresh_batch_data([stock.symbol for stock in stocks])
            else:
                # 使用默认数据刷新方式
                from ....core.data_manager import DataManager
                data_manager = DataManager()
                
                symbols = [stock.symbol for stock in stocks]
                data_manager.refresh_batch_data(symbols, source=parameters.source)
            
            self.logger.info("数据刷新完成")
            
        except Exception as e:
            self.logger.warning(f"数据刷新失败: {str(e)}，继续使用现有数据")
    
    def _filter_single_stock(self, 
                            stock: Stock, 
                            parameters: WorkflowParameters) -> Optional[StockFilterResult]:
        """筛选单只股票
        
        Args:
            stock: 股票对象
            parameters: 工作流参数
            
        Returns:
            Optional[StockFilterResult]: 筛选结果，如果不符合条件返回None
        """
        try:
            indicator_results = {}
            passed_indicators = []
            failed_indicators = []
            total_score = 0.0
            weighted_score = 0.0
            total_weight = 0.0
            
            # 执行每个指标
            for config in parameters.indicator_configs:
                indicator = config.indicator
                cache_key = f"{stock.symbol}_{indicator.__class__.__name__}_{hash(str(indicator.params))}"
                
                # 检查缓存
                if cache_key in self._indicator_cache:
                    result = self._indicator_cache[cache_key]
                    self.stats['cache_hits'] += 1
                else:
                    # 执行指标计算
                    result = indicator.calculate(stock)
                    self._indicator_cache[cache_key] = result
                    self.stats['cache_misses'] += 1
                    self.stats['total_indicators_executed'] += 1
                
                indicator_results[indicator.name] = result
                
                # 判断是否通过指标
                if result.get('passed', False):
                    passed_indicators.append(indicator.name)
                    # 计算得分
                    indicator_score = result.get('score', 1.0)
                    total_score += indicator_score
                    weighted_score += indicator_score * config.weight.value
                else:
                    failed_indicators.append(indicator.name)
                    # 必需指标未通过，直接返回None
                    if config.required and parameters.filter_logic == FilterLogic.AND:
                        return None
                
                total_weight += config.weight.value
            
            # 根据筛选逻辑判断是否符合条件
            if parameters.filter_logic == FilterLogic.AND:
                # AND逻辑：所有指标都必须通过
                if failed_indicators:
                    return None
            elif parameters.filter_logic == FilterLogic.OR:
                # OR逻辑：至少一个指标通过
                if not passed_indicators:
                    return None
            
            # 计算最终评分
            if total_weight > 0:
                weighted_score = weighted_score / total_weight
            
            pass_rate = (len(passed_indicators) / len(parameters.indicator_configs)) * 100
            
            # 检查最小评分阈值
            if parameters.min_score_threshold and weighted_score < parameters.min_score_threshold:
                return None
            
            return StockFilterResult(
                symbol=stock.symbol,
                name=stock.name,
                market=getattr(stock, 'market', 'Unknown'),
                display_name=f"{stock.name}({stock.symbol})",
                passed_indicators=passed_indicators,
                failed_indicators=failed_indicators,
                indicator_results=indicator_results,
                total_score=total_score,
                weighted_score=weighted_score,
                pass_rate=pass_rate
            )
            
        except Exception as e:
            self.logger.warning(f"筛选股票 {stock.symbol} 时出错: {str(e)}")
            return None
    
    def _post_process_results(self, 
                             results: List[StockFilterResult],
                             parameters: WorkflowParameters) -> List[StockFilterResult]:
        """后处理筛选结果
        
        Args:
            results: 原始筛选结果
            parameters: 工作流参数
            
        Returns:
            List[StockFilterResult]: 处理后的结果
        """
        if not results:
            return results
        
        # 按加权评分排序
        sorted_results = sorted(results, key=lambda x: x.weighted_score, reverse=True)
        
        # 应用自定义后处理逻辑
        if 'max_results' in parameters.custom_params:
            max_results = parameters.custom_params['max_results']
            sorted_results = sorted_results[:max_results]
        
        # 添加排名信息
        for i, result in enumerate(sorted_results, 1):
            result.indicator_results['rank'] = i
        
        self.logger.info(f"后处理完成，最终结果: {len(sorted_results)} 只股票")
        
        return sorted_results
    
    def add_indicator(self, 
                     indicator: BaseIndicator,
                     weight: IndicatorWeight = IndicatorWeight.MEDIUM,
                     required: bool = False) -> 'MultiIndicatorWorkflow':
        """动态添加指标
        
        Args:
            indicator: 指标实例
            weight: 指标权重
            required: 是否为必需指标
            
        Returns:
            MultiIndicatorWorkflow: 返回自身以支持链式调用
        """
        # 注意：这个方法用于动态构建工作流，实际执行时使用parameters中的配置
        self.logger.info(f"添加指标: {indicator.name} (权重: {weight.name}, 必需: {required})")
        return self
    
    def get_indicator_statistics(self) -> Dict[str, Any]:
        """获取指标执行统计信息
        
        Returns:
            Dict[str, Any]: 统计信息
        """
        return {
            'total_indicators_executed': self.stats['total_indicators_executed'],
            'cache_hits': self.stats['cache_hits'],
            'cache_misses': self.stats['cache_misses'],
            'cache_hit_rate': (self.stats['cache_hits'] / 
                              (self.stats['cache_hits'] + self.stats['cache_misses']) * 100
                              if (self.stats['cache_hits'] + self.stats['cache_misses']) > 0 else 0),
            'cached_results_count': len(self._indicator_cache)
        }
    
    def clear_cache(self) -> None:
        """清空指标缓存"""
        self._indicator_cache.clear()
        self.logger.info("指标缓存已清空")
    
    def analyze_indicator_performance(self, result: WorkflowResult) -> Dict[str, Any]:
        """分析指标性能
        
        Args:
            result: 工作流执行结果
            
        Returns:
            Dict[str, Any]: 指标性能分析
        """
        if not result.qualified_stocks:
            return {'error': '没有符合条件的股票，无法分析指标性能'}
        
        indicator_performance = {}
        
        for config in result.indicator_configs:
            indicator_name = config.indicator.name
            
            # 统计通过该指标的股票
            passed_stocks = [stock for stock in result.qualified_stocks 
                           if indicator_name in stock.passed_indicators]
            
            # 计算该指标的平均得分
            scores = []
            for stock in result.qualified_stocks:
                if indicator_name in stock.indicator_results:
                    score = stock.indicator_results[indicator_name].get('score', 0)
                    scores.append(score)
            
            avg_score = sum(scores) / len(scores) if scores else 0
            
            indicator_performance[indicator_name] = {
                'passed_count': len(passed_stocks),
                'total_count': len(result.qualified_stocks),
                'pass_rate': len(passed_stocks) / len(result.qualified_stocks) * 100,
                'average_score': avg_score,
                'weight': config.weight.name,
                'required': config.required
            }
        
        return indicator_performance
    
    def suggest_optimization(self, result: WorkflowResult) -> List[str]:
        """建议工作流优化
        
        Args:
            result: 工作流执行结果
            
        Returns:
            List[str]: 优化建议列表
        """
        suggestions = []
        
        if result.total_qualified == 0:
            suggestions.append("❌ 没有股票符合条件，建议放宽筛选条件或检查指标参数")
            return suggestions
        
        # 分析指标性能
        performance = self.analyze_indicator_performance(result)
        
        # 检查通过率过低的指标
        low_pass_indicators = [name for name, perf in performance.items() 
                              if perf['pass_rate'] < 10]
        if low_pass_indicators:
            suggestions.append(f"⚠️ 以下指标通过率过低(<10%)，建议调整参数: {', '.join(low_pass_indicators)}")
        
        # 检查通过率过高的指标
        high_pass_indicators = [name for name, perf in performance.items() 
                               if perf['pass_rate'] > 90]
        if high_pass_indicators:
            suggestions.append(f"💡 以下指标通过率过高(>90%)，可能筛选效果有限: {', '.join(high_pass_indicators)}")
        
        # 检查缓存效率
        cache_stats = self.get_indicator_statistics()
        if cache_stats['cache_hit_rate'] < 50:
            suggestions.append("🔄 指标缓存命中率较低，建议检查指标参数是否频繁变化")
        
        # 检查执行时间
        exec_time = result.execution_stats.get('execution_time_seconds', 0)
        if exec_time > 60:  # 超过1分钟
            suggestions.append("⏱️ 执行时间较长，建议启用并行处理或优化指标计算逻辑")
        
        # 检查结果数量
        if result.total_qualified > 100:
            suggestions.append("📊 符合条件的股票较多，建议提高评分阈值或增加筛选条件")
        elif result.total_qualified < 5:
            suggestions.append("🎯 符合条件的股票较少，可能筛选过于严格")
        
        return suggestions


class SmartMultiIndicatorWorkflow(MultiIndicatorWorkflow):
    """智能多指标工作流
    
    在基础多指标工作流基础上，增加了自适应权重调整、
    动态阈值优化等智能功能。
    """
    
    def __init__(self, 
                 name: str = "智能多指标筛选工作流",
                 scan_interface: Optional[ScanInterface] = None,
                 logger: Optional[logging.Logger] = None,
                 enable_adaptive_weights: bool = True,
                 enable_dynamic_thresholds: bool = True):
        """
        初始化智能多指标工作流
        
        Args:
            name: 工作流名称
            scan_interface: 扫描接口实例
            logger: 日志记录器
            enable_adaptive_weights: 是否启用自适应权重
            enable_dynamic_thresholds: 是否启用动态阈值
        """
        super().__init__(name, scan_interface, logger)
        self.enable_adaptive_weights = enable_adaptive_weights
        self.enable_dynamic_thresholds = enable_dynamic_thresholds
        
        # 历史执行结果，用于学习和优化
        self.execution_history: List[WorkflowResult] = []
    
    def _post_process_results(self, 
                             results: List[StockFilterResult],
                             parameters: WorkflowParameters) -> List[StockFilterResult]:
        """智能后处理筛选结果
        
        Args:
            results: 原始筛选结果
            parameters: 工作流参数
            
        Returns:
            List[StockFilterResult]: 处理后的结果
        """
        # 先执行基础后处理
        processed_results = super()._post_process_results(results, parameters)
        
        if not processed_results:
            return processed_results
        
        # 应用智能优化
        if self.enable_adaptive_weights:
            processed_results = self._apply_adaptive_weights(processed_results, parameters)
        
        if self.enable_dynamic_thresholds:
            processed_results = self._apply_dynamic_thresholds(processed_results, parameters)
        
        return processed_results
    
    def _apply_adaptive_weights(self, 
                               results: List[StockFilterResult],
                               parameters: WorkflowParameters) -> List[StockFilterResult]:
        """应用自适应权重调整
        
        Args:
            results: 筛选结果
            parameters: 工作流参数
            
        Returns:
            List[StockFilterResult]: 调整后的结果
        """
        if len(self.execution_history) < 2:
            return results  # 历史数据不足，不进行调整
        
        # 基于历史表现调整权重
        # 这里可以实现更复杂的机器学习算法
        self.logger.info("应用自适应权重调整")
        
        # 简单示例：根据历史通过率调整权重
        for result in results:
            adjusted_score = result.weighted_score
            # 实际实现中可以根据历史数据进行更智能的调整
            result.weighted_score = adjusted_score
        
        return results
    
    def _apply_dynamic_thresholds(self, 
                                 results: List[StockFilterResult],
                                 parameters: WorkflowParameters) -> List[StockFilterResult]:
        """应用动态阈值优化
        
        Args:
            results: 筛选结果
            parameters: 工作流参数
            
        Returns:
            List[StockFilterResult]: 优化后的结果
        """
        if not results:
            return results
        
        self.logger.info("应用动态阈值优化")
        
        # 根据结果分布动态调整阈值
        scores = [r.weighted_score for r in results]
        if scores:
            # 使用统计方法确定合适的阈值
            import statistics
            median_score = statistics.median(scores)
            std_score = statistics.stdev(scores) if len(scores) > 1 else 0
            
            # 动态阈值：中位数 + 0.5 * 标准差
            dynamic_threshold = median_score + 0.5 * std_score
            
            # 过滤低于动态阈值的结果
            filtered_results = [r for r in results if r.weighted_score >= dynamic_threshold]
            
            self.logger.info(f"动态阈值: {dynamic_threshold:.2f}, "
                           f"过滤前: {len(results)}, 过滤后: {len(filtered_results)}")
            
            return filtered_results
        
        return results
    
    def learn_from_execution(self, result: WorkflowResult) -> None:
        """从执行结果中学习
        
        Args:
            result: 工作流执行结果
        """
        self.execution_history.append(result)
        
        # 保持历史记录在合理范围内
        if len(self.execution_history) > 50:
            self.execution_history = self.execution_history[-50:]
        
        self.logger.info(f"学习完成，历史记录数量: {len(self.execution_history)}")
    
    def get_learning_insights(self) -> Dict[str, Any]:
        """获取学习洞察
        
        Returns:
            Dict[str, Any]: 学习洞察信息
        """
        if not self.execution_history:
            return {'message': '暂无历史执行数据'}
        
        insights = {
            'total_executions': len(self.execution_history),
            'avg_qualified_stocks': sum(r.total_qualified for r in self.execution_history) / len(self.execution_history),
            'avg_qualification_rate': sum(r.qualification_rate for r in self.execution_history) / len(self.execution_history),
            'most_effective_indicators': self._get_most_effective_indicators(),
            'optimization_suggestions': self._generate_optimization_suggestions()
        }
        
        return insights
    
    def _get_most_effective_indicators(self) -> List[Dict[str, Any]]:
        """获取最有效的指标
        
        Returns:
            List[Dict[str, Any]]: 指标效果排名
        """
        indicator_stats = defaultdict(list)
        
        for result in self.execution_history:
            for config in result.indicator_configs:
                indicator_name = config.indicator.name
                
                # 计算该指标在此次执行中的效果
                passed_count = sum(1 for stock in result.qualified_stocks 
                                 if indicator_name in stock.passed_indicators)
                
                if result.qualified_stocks:
                    effectiveness = passed_count / len(result.qualified_stocks)
                    indicator_stats[indicator_name].append(effectiveness)
        
        # 计算平均效果并排序
        avg_effectiveness = []
        for indicator_name, effectiveness_list in indicator_stats.items():
            if effectiveness_list:
                avg_eff = sum(effectiveness_list) / len(effectiveness_list)
                avg_effectiveness.append({
                    'indicator': indicator_name,
                    'avg_effectiveness': avg_eff,
                    'execution_count': len(effectiveness_list)
                })
        
        return sorted(avg_effectiveness, key=lambda x: x['avg_effectiveness'], reverse=True)
    
    def _generate_optimization_suggestions(self) -> List[str]:
        """生成优化建议
        
        Returns:
            List[str]: 优化建议列表
        """
        suggestions = []
        
        if len(self.execution_history) >= 5:
            recent_results = self.execution_history[-5:]
            
            # 检查最近的合格率趋势
            qualification_rates = [r.qualification_rate for r in recent_results]
            if all(rate < 5 for rate in qualification_rates):  # 连续5次合格率都很低
                suggestions.append("📉 最近执行的合格率持续偏低，建议调整筛选条件")
            
            # 检查执行时间趋势
            exec_times = [r.execution_stats.get('execution_time_seconds', 0) for r in recent_results]
            if all(time > 30 for time in exec_times):  # 连续执行时间都很长
                suggestions.append("⏱️ 执行时间持续较长，建议优化指标或启用缓存")
        
        return suggestions
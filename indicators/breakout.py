#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
突破指标

识别在指定时间段内横盘后出现突破的股票。
突破条件：
1. 过去N个交易日内价格振幅低于指定百分比（横盘整理）
2. 最近M天内收盘价突破过去N个交易日的最高点
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import logging

from .base_indicator import BaseIndicator
from core.exceptions import StockAnalysisException


class BreakoutIndicator(BaseIndicator):
    """突破指标
    
    检测股票在横盘整理后的突破信号
    """
    
    def __init__(self):
        super().__init__(
            name="突破指标", 
            description="识别在指定时间段内横盘后出现突破的股票"
        )
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    def calculate(self, data: pd.DataFrame, 
                 consolidation_days: int = 20,
                 max_range_pct: float = 10.0,
                 breakout_days: int = 5,
                 min_volume_ratio: float = 1.2,
                 **kwargs) -> Dict[str, Any]:
        """
        计算突破指标
        
        Args:
            data: 股票数据DataFrame，包含date, open, high, low, close, volume列
            consolidation_days: 横盘整理检测天数（默认20天）
            max_range_pct: 横盘期间最大振幅百分比（默认10%）
            breakout_days: 突破检测天数（默认5天）
            min_volume_ratio: 突破时最小成交量倍数（默认1.2倍）
            **kwargs: 其他参数
            
        Returns:
            Dict[str, Any]: 计算结果
        """
        try:
            if not self.validate_data(data):
                return self._create_empty_result("数据验证失败")
            
            # 确保有足够的数据
            required_days = consolidation_days + breakout_days
            if len(data) < required_days:
                return self._create_empty_result(
                    f"数据不足，需要至少{required_days}个交易日，实际{len(data)}个"
                )
            
            # 按日期排序
            data = data.sort_index()
            
            # 获取最新日期作为分析基准
            latest_date = data.index[-1]
            
            # 检测横盘整理
            consolidation_result = self._detect_consolidation(
                data, consolidation_days, max_range_pct
            )
            
            # 检测突破（传入横盘期分析结果）
            breakout_result = self._detect_breakout(
                data, consolidation_result, breakout_days, min_volume_ratio
            )
            
            # 综合分析结果
            is_breakout = (
                consolidation_result['is_consolidating'] and 
                breakout_result['is_breakout']
            )
            
            # 计算信号强度
            signal_strength = self._calculate_signal_strength(
                consolidation_result, breakout_result
            )
            
            return {
                'is_breakout': bool(is_breakout),
                'signal_strength': float(signal_strength),
                'analysis_date': latest_date.strftime('%Y-%m-%d'),
                'consolidation': consolidation_result,
                'breakout': breakout_result,
                'parameters': {
                    'consolidation_days': int(consolidation_days),
                    'max_range_pct': float(max_range_pct),
                    'breakout_days': int(breakout_days),
                    'min_volume_ratio': float(min_volume_ratio)
                },
                'recommendation': self._get_recommendation(is_breakout, signal_strength)
            }
            
        except Exception as e:
            self.logger.error(f"计算突破指标失败: {str(e)}")
            raise StockAnalysisException(f"计算突破指标失败: {str(e)}")
    
    def _detect_consolidation(self, data: pd.DataFrame, 
                            consolidation_days: int, 
                            max_range_pct: float) -> Dict[str, Any]:
        """
        检测横盘整理
        
        Args:
            data: 股票数据
            consolidation_days: 横盘检测天数
            max_range_pct: 最大振幅百分比
            
        Returns:
            Dict: 横盘检测结果，包含横盘期数据和统计信息
        """
        # 获取横盘期间的数据（不包括最近的突破检测天数）
        end_idx = len(data) - 5  # todo 可优化 排除最近5天用于突破检测
        start_idx = max(0, end_idx - consolidation_days)
        consolidation_data = data.iloc[start_idx:end_idx]
        
        if len(consolidation_data) < consolidation_days * 0.8:  # 至少80%的数据
            return {
                'is_consolidating': False,
                'range_pct': 0,
                'reason': '横盘期数据不足',
                'consolidation_high': 0,
                'avg_volume': 0,
                '_consolidation_start_idx': -1,
                '_consolidation_end_idx': -1
            }
        
        # 计算横盘期间的价格范围
        high_price = consolidation_data['high'].max()
        low_price = consolidation_data['low'].min()
        avg_price = (high_price + low_price) / 2
        
        # 计算平均成交量（如果有成交量数据）
        avg_volume = consolidation_data['volume'].mean() if 'volume' in consolidation_data.columns else 0
        
        # todo 优化计算振幅百分比
        range_pct = ((high_price - low_price) / avg_price) * 100
        
        is_consolidating = range_pct <= max_range_pct
        
        return {
            'is_consolidating': bool(is_consolidating),
            'range_pct': float(round(range_pct, 2)),
            'high_price': float(round(high_price, 2)),
            'low_price': float(round(low_price, 2)),
            'avg_price': float(round(avg_price, 2)),
            'consolidation_period': f"{consolidation_data.index[0].strftime('%Y-%m-%d')} ~ {consolidation_data.index[-1].strftime('%Y-%m-%d')}",
            'trading_days': int(len(consolidation_data)),
            # 新增：为突破检测提供的关键信息（不包含DataFrame）
            'consolidation_high': float(round(high_price, 2)),
            'avg_volume': float(round(avg_volume, 2)) if avg_volume > 0 else 0.0,
            # 内部使用：横盘期数据范围信息
            '_consolidation_start_idx': int(start_idx),
            '_consolidation_end_idx': int(end_idx)
        }
    
    def _detect_breakout(self, data: pd.DataFrame, 
                        consolidation_result: Dict[str, Any],
                        breakout_days: int, 
                        min_volume_ratio: float) -> Dict[str, Any]:
        """
        检测突破信号
        
        Args:
            data: 股票数据
            consolidation_result: 横盘期分析结果
            breakout_days: 突破检测天数
            min_volume_ratio: 最小成交量倍数
            
        Returns:
            Dict: 突破检测结果
        """
        # 检查横盘期是否有效
        if not consolidation_result['is_consolidating']:
            return {
                'is_breakout': False,
                'reason': f"横盘期无效: {consolidation_result.get('reason', '未知原因')}"
            }
        
        # 从横盘期分析结果中获取关键信息
        consolidation_high = consolidation_result['consolidation_high']
        avg_volume = consolidation_result['avg_volume']
        
        # 根据索引范围重新获取横盘期数据（用于成交量计算验证）
        start_idx = consolidation_result['_consolidation_start_idx']
        end_idx = consolidation_result['_consolidation_end_idx']
        if start_idx >= 0 and end_idx >= 0:
            consolidation_data = data.iloc[start_idx:end_idx]
        else:
            consolidation_data = None
        
        # 获取横盘期结束后的数据（用于突破检测）
        # 从横盘期结束的下一天开始，检测突破信号
        breakout_start_idx = end_idx  # 横盘期结束后的第一天
        recent_data = data.iloc[breakout_start_idx:breakout_start_idx + breakout_days]
        
        # 检查是否有收盘价突破横盘期最高价
        breakout_closes = recent_data[recent_data['close'] > consolidation_high]
        has_price_breakout = len(breakout_closes) > 0
        
        # 检查成交量是否放大
        if has_price_breakout and 'volume' in data.columns and avg_volume > 0:
            # 检查突破日的成交量
            breakout_volumes = breakout_closes['volume']
            max_breakout_volume = breakout_volumes.max() if len(breakout_volumes) > 0 else 0
            
            volume_ratio = max_breakout_volume / avg_volume if avg_volume > 0 else 0
            has_volume_breakout = volume_ratio >= min_volume_ratio
        else:
            volume_ratio = 0
            has_volume_breakout = True  # 如果没有成交量数据，不作为限制条件
        
        is_breakout = has_price_breakout and has_volume_breakout
        
        # 获取突破详情
        breakout_details = []
        if has_price_breakout:
            # 按日期排序，确保获取最早的突破日期
            breakout_closes_sorted = breakout_closes.sort_index()
            for date, row in breakout_closes_sorted.iterrows():
                breakout_details.append({
                    'date': date.strftime('%Y-%m-%d'),
                    'close_price': float(round(row['close'], 2)),
                    'breakout_amount': float(round(row['close'] - consolidation_high, 2)),
                    'breakout_pct': float(round(((row['close'] - consolidation_high) / consolidation_high) * 100, 2)),
                    'volume': int(row['volume']) if 'volume' in row and pd.notna(row['volume']) else None
                })
        
        result = {
            'is_breakout': bool(is_breakout),
            'has_price_breakout': bool(has_price_breakout),
            'has_volume_breakout': bool(has_volume_breakout),
            'consolidation_high': float(round(consolidation_high, 2)),
            'volume_ratio': float(round(volume_ratio, 2)),
            'breakout_days_count': int(len(breakout_closes)),
            'breakout_details': breakout_details,
            'recent_period': f"{recent_data.index[0].strftime('%Y-%m-%d')} ~ {recent_data.index[-1].strftime('%Y-%m-%d')}" if len(recent_data) > 0 else ""
        }
        
        # 添加失败原因
        if not is_breakout:
            reasons = []
            if not has_price_breakout:
                reasons.append(f"收盘价未突破横盘高点{consolidation_high:.2f}")
            if not has_volume_breakout:
                reasons.append(f"成交量未达到{min_volume_ratio}倍要求")
            result['reason'] = '; '.join(reasons) if reasons else '未知原因'
        
        return result
    
    def _calculate_signal_strength(self, consolidation_result: Dict, 
                                 breakout_result: Dict) -> float:
        """
        计算信号强度
        
        Args:
            consolidation_result: 横盘检测结果
            breakout_result: 突破检测结果
            
        Returns:
            float: 信号强度 (0-1)
        """
        if not consolidation_result['is_consolidating'] or not breakout_result['is_breakout']:
            return 0.0
        
        strength = 0.0
        
        # 横盘质量评分 (0-0.4)
        range_pct = consolidation_result['range_pct']
        if range_pct <= 5:
            strength += 0.4
        elif range_pct <= 8:
            strength += 0.3
        elif range_pct <= 10:
            strength += 0.2
        else:
            strength += 0.1
        
        # 突破强度评分 (0-0.4)
        if breakout_result['breakout_details']:
            max_breakout_pct = max([detail['breakout_pct'] for detail in breakout_result['breakout_details']])
            if max_breakout_pct >= 5:
                strength += 0.4
            elif max_breakout_pct >= 3:
                strength += 0.3
            elif max_breakout_pct >= 1:
                strength += 0.2
            else:
                strength += 0.1
        
        # 成交量放大评分 (0-0.2)
        volume_ratio = breakout_result.get('volume_ratio', 0)
        if volume_ratio >= 2.0:
            strength += 0.2
        elif volume_ratio >= 1.5:
            strength += 0.15
        elif volume_ratio >= 1.2:
            strength += 0.1
        else:
            strength += 0.05
        
        return min(1.0, strength)
    
    def _get_recommendation(self, is_breakout: bool, signal_strength: float) -> str:
        """
        获取投资建议
        
        Args:
            is_breakout: 是否突破
            signal_strength: 信号强度
            
        Returns:
            str: 投资建议
        """
        if not is_breakout:
            return "无突破信号"
        
        if signal_strength >= 0.8:
            return "强烈买入信号"
        elif signal_strength >= 0.6:
            return "买入信号"
        elif signal_strength >= 0.4:
            return "谨慎买入"
        else:
            return "弱突破信号"
    
    def validate_data(self, data: pd.DataFrame) -> bool:
        """
        验证输入数据格式
        
        Args:
            data: 股票数据DataFrame
            
        Returns:
            bool: 数据是否有效
        """
        required_columns = ['open', 'high', 'low', 'close']
        
        if data is None or data.empty:
            self.logger.warning("数据为空")
            return False
        
        missing_columns = [col for col in required_columns if col not in data.columns]
        if missing_columns:
            self.logger.warning(f"缺少必要列: {missing_columns}")
            return False
        
        # 检查数据类型
        for col in required_columns:
            if not pd.api.types.is_numeric_dtype(data[col]):
                self.logger.warning(f"列 {col} 不是数值类型")
                return False
        
        # 检查是否有足够的数据
        if len(data) < 10:
            self.logger.warning(f"数据量不足，至少需要10个交易日，实际{len(data)}个")
            return False
        
        return True
    
    def _create_empty_result(self, reason: str) -> Dict[str, Any]:
        """
        创建空结果
        
        Args:
            reason: 原因
            
        Returns:
            Dict: 空结果
        """
        return {
            'is_breakout': False,
            'signal_strength': 0.0,
            'analysis_date': datetime.now().strftime('%Y-%m-%d'),
            'consolidation': {'is_consolidating': False, 'reason': reason},
            'breakout': {'is_breakout': False, 'reason': reason},
            'parameters': {},
            'recommendation': '数据不足，无法分析'
        }
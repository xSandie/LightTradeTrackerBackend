#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
两日涨幅检测指标

检测传入的2日价格数据中，识别后一日几乎涨停但前一日未涨停的股票。
该指标用于识别短期内有显著涨幅突破的股票。
"""

import pandas as pd
from datetime import datetime
from typing import Dict, Any, Optional
import logging

from .base_indicator import BaseIndicator


class TwoDayGainIndicator(BaseIndicator):
    """两日涨幅检测指标"""
    
    def __init__(self):
        super().__init__(
            name="两日涨停突破检测指标", 
            description="检测后一日几乎涨停但前一日未涨停的股票，用于识别涨停突破信号"
        )
    
    def calculate(self, data: pd.DataFrame, 
                 curr_day_limit_threshold: float = 9.5,
                 prev_day_limit_threshold: float = 9.5,
                 **kwargs) -> Dict[str, Any]:
        """
        计算两日涨幅检测指标
        
        Args:
            data: 股票数据DataFrame，包含close列
            curr_day_limit_threshold: 后一日涨停阈值，默认9.5%（A股涨停板）
            prev_day_limit_threshold: 前一日涨停阈值，默认9.5%（A股涨停板）
            **kwargs: 其他参数
            
        Returns:
            Dict: 计算结果
        """
        try:
            # 验证数据
            if not self.validate_data(data):
                return self._create_error_result("数据验证失败")
            
            # 检查是否有足够的数据（至少3天）
            if len(data) < 3:
                return self._create_error_result("数据不足，需要至少3天的价格数据")
            
            # 获取最后三天的收盘价（需要计算前一日的涨幅）
            close_prices = data['close'].astype(float)
            
            # 获取前两日、前一日和当前日的收盘价
            if len(close_prices) >= 3:
                # 取最后三个交易日
                prev_prev_close = float(close_prices.iloc[-3])  # 前两日收盘价
                prev_close = float(close_prices.iloc[-2])       # 前一日收盘价
                curr_close = float(close_prices.iloc[-1])       # 当前日收盘价
                
                # 获取对应的日期
                prev_prev_date = data.index[-3].strftime('%Y-%m-%d') if hasattr(data.index[-3], 'strftime') else str(data.index[-3])
                prev_date = data.index[-2].strftime('%Y-%m-%d') if hasattr(data.index[-2], 'strftime') else str(data.index[-2])
                curr_date = data.index[-1].strftime('%Y-%m-%d') if hasattr(data.index[-1], 'strftime') else str(data.index[-1])
            else:
                return self._create_error_result("数据不足，需要至少3天的价格数据来计算两日涨幅")
            
            # 计算前一日和当前日的涨幅百分比
            if prev_prev_close <= 0 or prev_close <= 0:
                return self._create_error_result("收盘价数据异常")
            
            prev_day_gain_pct = ((prev_close - prev_prev_close) / prev_prev_close) * 100
            curr_day_gain_pct = ((curr_close - prev_close) / prev_close) * 100
            
            # 判断是否满足条件：后一日几乎涨停但前一日未涨停
            prev_day_not_limit = prev_day_gain_pct < prev_day_limit_threshold
            curr_day_near_limit = curr_day_gain_pct >= curr_day_limit_threshold
            meets_target = prev_day_not_limit and curr_day_near_limit
            
            # 计算涨幅金额
            prev_day_gain_amount = prev_close - prev_prev_close
            curr_day_gain_amount = curr_close - prev_close
            
            # 构建结果
            result = {
                'signal': meets_target,
                'meets_target_condition': meets_target,
                'prev_day_not_limit': prev_day_not_limit,
                'curr_day_near_limit': curr_day_near_limit,
                'prev_day_limit_threshold': float(prev_day_limit_threshold),
                'curr_day_limit_threshold': float(curr_day_limit_threshold),
                'prev_day_gain_pct': float(prev_day_gain_pct),
                'curr_day_gain_pct': float(curr_day_gain_pct),
                'prev_day_gain_amount': float(prev_day_gain_amount),
                'curr_day_gain_amount': float(curr_day_gain_amount),
                'prev_prev_date': prev_prev_date,
                'prev_date': prev_date,
                'curr_date': curr_date,
                'prev_prev_close': float(prev_prev_close),
                'prev_close': float(prev_close),
                'curr_close': float(curr_close),
                'data_sufficient': True,
                'trading_days_analyzed': 3,
                'calculation_time': datetime.now().isoformat()
            }
            
            # 添加信号强度评估
            result['signal_strength'] = self._calculate_signal_strength(curr_day_gain_pct, curr_day_limit_threshold)
            
            # 添加建议
            result['recommendation'] = self._get_recommendation(result)
            
            return result
            
        except Exception as e:
            self.logger.error(f"计算两日涨幅指标时发生错误: {str(e)}")
            return self._create_error_result(f"计算错误: {str(e)}")
    
    def validate_data(self, data: pd.DataFrame) -> bool:
        """
        验证输入数据格式
        
        Args:
            data: 股票数据DataFrame
            
        Returns:
            bool: 数据是否有效
        """
        try:
            # 检查必要的列
            required_columns = ['close']
            for col in required_columns:
                if col not in data.columns:
                    self.logger.error(f"缺少必要的列: {col}")
                    return False
            
            # 检查数据是否为空
            if data.empty:
                self.logger.error("数据为空")
                return False
            
            # 检查收盘价数据
            if data['close'].isna().all():
                self.logger.error("收盘价数据全部为空")
                return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"数据验证时发生错误: {str(e)}")
            return False
    
    def _calculate_signal_strength(self, actual_gain_pct: float, target_gain_pct: float) -> float:
        """
        计算信号强度
        
        Args:
            actual_gain_pct: 实际涨幅百分比
            target_gain_pct: 目标涨幅百分比
            
        Returns:
            float: 信号强度 (0.0-1.0)
        """
        if actual_gain_pct < 0:
            return 0.0  # 下跌没有信号强度
        
        if actual_gain_pct >= target_gain_pct:
            # 超过目标涨幅，根据超出程度计算强度
            excess_ratio = actual_gain_pct / target_gain_pct
            if excess_ratio >= 2.0:
                return 1.0  # 涨幅超过目标2倍，最强信号
            else:
                return 0.7 + (excess_ratio - 1.0) * 0.3  # 0.7-1.0之间
        else:
            # 未达到目标涨幅，根据接近程度计算强度
            if target_gain_pct > 0:
                ratio = actual_gain_pct / target_gain_pct
                return ratio * 0.6  # 0.0-0.6之间
            else:
                return 0.0
    
    def _get_recommendation(self, result: Dict[str, Any]) -> str:
        """
        获取投资建议
        
        Args:
            result: 分析结果
            
        Returns:
            str: 投资建议
        """
        if not result.get('meets_target_condition', False):
            return "观望"
        
        curr_day_gain = result.get('curr_day_gain_pct', 0)
        curr_day_threshold = result.get('curr_day_limit_threshold', 9.5)
        prev_day_gain = result.get('prev_day_gain_pct', 0)
        
        # 根据当前日涨幅和前一日涨幅的差异给出建议
        gain_breakthrough = curr_day_gain - prev_day_gain
        
        if curr_day_gain >= curr_day_threshold * 1.05:  # 超过涨停阈值5%
            return "强烈关注"
        elif gain_breakthrough >= 8:  # 涨幅突破超过8个百分点
            return "重点关注"
        elif gain_breakthrough >= 5:  # 涨幅突破超过5个百分点
            return "关注"
        else:
            return "轻度关注"
    
    def _create_error_result(self, reason: str) -> Dict[str, Any]:
        """
        创建错误结果
        
        Args:
            reason: 错误原因
            
        Returns:
            Dict: 错误结果
        """
        return {
            'signal': False,
            'meets_target_condition': False,
            'data_sufficient': False,
            'error': True,
            'reason': reason,
            'calculation_time': datetime.now().isoformat()
        }
    
    def analyze_three_days(self, prev_prev_close: float, prev_close: float, curr_close: float,
                          curr_day_limit_threshold: float = 9.5,
                          prev_day_limit_threshold: float = 9.5) -> Dict[str, Any]:
        """
        直接分析三个收盘价的涨幅突破
        
        Args:
            prev_prev_close: 前两日收盘价
            prev_close: 前一日收盘价
            curr_close: 当前日收盘价
            curr_day_limit_threshold: 后一日涨停阈值
            prev_day_limit_threshold: 前一日涨停阈值
            
        Returns:
            Dict: 分析结果
        """
        try:
            if prev_prev_close <= 0 or prev_close <= 0:
                return self._create_error_result("收盘价数据异常")
            
            # 计算前一日和当前日的涨幅百分比
            prev_day_gain_pct = ((prev_close - prev_prev_close) / prev_prev_close) * 100
            curr_day_gain_pct = ((curr_close - prev_close) / prev_close) * 100
            
            # 判断是否满足条件：后一日几乎涨停但前一日未涨停
            prev_day_not_limit = prev_day_gain_pct < prev_day_limit_threshold
            curr_day_near_limit = curr_day_gain_pct >= curr_day_limit_threshold
            meets_target = prev_day_not_limit and curr_day_near_limit
            
            # 计算涨幅金额
            prev_day_gain_amount = prev_close - prev_prev_close
            curr_day_gain_amount = curr_close - prev_close
            
            result = {
                'signal': meets_target,
                'meets_target_condition': meets_target,
                'prev_day_not_limit': prev_day_not_limit,
                'curr_day_near_limit': curr_day_near_limit,
                'prev_day_limit_threshold': float(prev_day_limit_threshold),
                'curr_day_limit_threshold': float(curr_day_limit_threshold),
                'prev_day_gain_pct': float(prev_day_gain_pct),
                'curr_day_gain_pct': float(curr_day_gain_pct),
                'prev_day_gain_amount': float(prev_day_gain_amount),
                'curr_day_gain_amount': float(curr_day_gain_amount),
                'prev_prev_close': float(prev_prev_close),
                'prev_close': float(prev_close),
                'curr_close': float(curr_close),
                'data_sufficient': True,
                'calculation_time': datetime.now().isoformat()
            }
            
            # 添加信号强度评估
            result['signal_strength'] = self._calculate_signal_strength(curr_day_gain_pct, curr_day_limit_threshold)
            
            # 添加建议
            result['recommendation'] = self._get_recommendation(result)
            
            return result
            
        except Exception as e:
            self.logger.error(f"分析三日涨幅时发生错误: {str(e)}")
            return self._create_error_result(f"计算错误: {str(e)}")
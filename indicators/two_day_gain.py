#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
两日涨幅检测指标

检测传入的2日价格数据中，后一日的收盘价是否达到前一日的指定涨幅百分比。
该指标用于识别短期内有显著涨幅的股票。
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
            name="涨停板检测指标", 
            description="检测股票是否接近或达到涨停板（默认10%涨幅），用于筛选强势股票"
        )
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    def calculate(self, data: pd.DataFrame, target_gain_pct: float = 9.5) -> Dict[str, Any]:
        """
        计算两日涨幅检测指标
        
        Args:
            data: 股票数据DataFrame，包含close列
            target_gain_pct: 目标涨幅百分比，默认9.5%（A股涨停板）
            
        Returns:
            Dict: 计算结果
        """
        try:
            # 验证数据
            if not self.validate_data(data):
                return self._create_error_result("数据验证失败")
            
            # 检查是否有足够的数据（至少2天）
            if len(data) < 2:
                return self._create_error_result("数据不足，需要至少2天的价格数据")
            
            # 获取最后两天的收盘价
            close_prices = data['close'].astype(float)
            
            # 获取前一日和后一日的收盘价
            if len(close_prices) >= 2:
                # 取最后两个交易日
                prev_close = float(close_prices.iloc[-2])  # 前一日收盘价
                curr_close = float(close_prices.iloc[-1])  # 后一日收盘价
                
                # 获取对应的日期
                prev_date = data.index[-2].strftime('%Y-%m-%d') if hasattr(data.index[-2], 'strftime') else str(data.index[-2])
                curr_date = data.index[-1].strftime('%Y-%m-%d') if hasattr(data.index[-1], 'strftime') else str(data.index[-1])
            else:
                return self._create_error_result("无法获取足够的价格数据")
            
            # 计算实际涨幅百分比
            if prev_close <= 0:
                return self._create_error_result("前一日收盘价数据异常")
            
            actual_gain_pct = ((curr_close - prev_close) / prev_close) * 100
            
            # 判断是否达到目标涨幅
            meets_target = actual_gain_pct >= target_gain_pct
            
            # 计算涨幅金额
            gain_amount = curr_close - prev_close
            
            # 构建结果
            result = {
                'signal': meets_target,
                'meets_target_gain': meets_target,
                'target_gain_pct': float(target_gain_pct),
                'actual_gain_pct': float(actual_gain_pct),
                'gain_amount': float(gain_amount),
                'prev_date': prev_date,
                'curr_date': curr_date,
                'prev_close': float(prev_close),
                'curr_close': float(curr_close),
                'data_sufficient': True,
                'trading_days_analyzed': 2,
                'calculation_time': datetime.now().isoformat()
            }
            
            # 添加信号强度评估
            result['signal_strength'] = self._calculate_signal_strength(actual_gain_pct, target_gain_pct)
            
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
        if not result.get('meets_target_gain', False):
            return "观望"
        
        actual_gain = result.get('actual_gain_pct', 0)
        target_gain = result.get('target_gain_pct', 9.5)
        
        if actual_gain >= target_gain * 2:
            return "强烈关注"
        elif actual_gain >= target_gain * 1.5:
            return "重点关注"
        else:
            return "关注"
    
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
            'meets_target_gain': False,
            'data_sufficient': False,
            'error': True,
            'reason': reason,
            'calculation_time': datetime.now().isoformat()
        }
    
    def analyze_two_days(self, prev_close: float, curr_close: float, 
                        target_gain_pct: float = 10.0) -> Dict[str, Any]:
        """
        直接分析两个收盘价的涨幅
        
        Args:
            prev_close: 前一日收盘价
            curr_close: 当前日收盘价
            target_gain_pct: 目标涨幅百分比
            
        Returns:
            Dict: 分析结果
        """
        try:
            if prev_close <= 0:
                return self._create_error_result("前一日收盘价数据异常")
            
            # 计算实际涨幅百分比
            actual_gain_pct = ((curr_close - prev_close) / prev_close) * 100
            
            # 判断是否达到目标涨幅
            meets_target = actual_gain_pct >= target_gain_pct
            
            # 计算涨幅金额
            gain_amount = curr_close - prev_close
            
            result = {
                'signal': meets_target,
                'meets_target_gain': meets_target,
                'target_gain_pct': float(target_gain_pct),
                'actual_gain_pct': float(actual_gain_pct),
                'gain_amount': float(gain_amount),
                'prev_close': float(prev_close),
                'curr_close': float(curr_close),
                'data_sufficient': True,
                'calculation_time': datetime.now().isoformat()
            }
            
            # 添加信号强度评估
            result['signal_strength'] = self._calculate_signal_strength(actual_gain_pct, target_gain_pct)
            
            # 添加建议
            result['recommendation'] = self._get_recommendation(result)
            
            return result
            
        except Exception as e:
            self.logger.error(f"分析两日涨幅时发生错误: {str(e)}")
            return self._create_error_result(f"计算错误: {str(e)}")
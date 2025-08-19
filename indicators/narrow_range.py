#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
窄幅整理指标

识别在指定时间周期内价格振幅较小的股票，这类股票通常处于整理阶段，
可能蕴含着突破机会。
"""

import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import logging

from .base_indicator import BaseIndicator
from repositories.stock_repository import DailyStockRepository
from config.database import DatabaseManager


class NarrowRangeIndicator(BaseIndicator):
    """窄幅整理指标"""
    
    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        super().__init__(name="窄幅整理指标", description="识别在指定时间周期内价格振幅较小的股票")
        self.db_manager = db_manager or DatabaseManager()
        self.stock_repo = DailyStockRepository(self.db_manager)
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    def calculate(self, data: pd.DataFrame, 
                 lookback_days: int = 90,
                 max_range_pct: float = 10.0,
                 min_trading_days: int = 60,
                 price_type: str = 'close') -> Dict[str, Any]:
        """
        计算窄幅整理指标
        
        Args:
            data: 股票数据DataFrame
            lookback_days: 回看天数
            max_range_pct: 最大振幅百分比
            min_trading_days: 最少交易天数要求
            price_type: 价格类型
            
        Returns:
            Dict: 计算结果
        """
        try:
            # 只取最近的lookback_days个交易日
            if len(data) > lookback_days:
                data = data.tail(lookback_days)
            
            # 检查数据充足性
            if len(data) < min_trading_days:
                return {
                    'signal': False,
                    'data_sufficient': False,
                    'reason': f"交易日数据不足，需要至少{min_trading_days}天，实际{len(data)}天"
                }
            
            # 获取价格数据
            if price_type not in data.columns:
                return {
                    'signal': False,
                    'data_sufficient': False,
                    'reason': f"缺少{price_type}价格数据"
                }
            
            prices = data[price_type].astype(float)
            
            # 计算最高价和最低价
            highest_price = prices.max()
            lowest_price = prices.min()
            current_price = prices.iloc[-1]
            
            # 计算振幅百分比
            if lowest_price <= 0:
                return {
                    'signal': False,
                    'data_sufficient': False,
                    'reason': "价格数据异常"
                }
            
            range_pct = ((highest_price - lowest_price) / lowest_price) * 100
            
            # 判断是否符合窄幅整理条件
            is_narrow_range = range_pct <= max_range_pct
            
            # 计算额外统计信息
            avg_price = prices.mean()
            price_std = prices.std()
            volatility = (price_std / avg_price) * 100 if avg_price > 0 else 0
            
            # 计算当前价格相对位置（0-100，0表示最低点，100表示最高点）
            if highest_price > lowest_price:
                price_position = ((current_price - lowest_price) / (highest_price - lowest_price)) * 100
            else:
                price_position = 50.0  # 如果最高最低相等，设为中位
            
            # 获取最高价和最低价的日期
            highest_date = data.index[data[price_type] == highest_price][0]
            lowest_date = data.index[data[price_type] == lowest_price][0]
            
            result = {
                'signal': is_narrow_range,
                'data_sufficient': True,
                'analysis_period': f"{lookback_days}天",
                'trading_days_count': len(data),
                'current_price': float(current_price),
                'highest_price': float(highest_price),
                'lowest_price': float(lowest_price),
                'range_pct': float(range_pct),
                'max_range_threshold': max_range_pct,
                'avg_price': float(avg_price),
                'volatility': float(volatility),
                'price_position': float(price_position),
                'highest_date': highest_date.strftime('%Y-%m-%d'),
                'lowest_date': lowest_date.strftime('%Y-%m-%d'),
                'latest_date': data.index[-1].strftime('%Y-%m-%d'),
                'analysis_time': datetime.now().isoformat()
            }
            
            return result
            
        except Exception as e:
            self.logger.error(f"计算窄幅整理指标失败: {str(e)}")
            return {
                'signal': False,
                'data_sufficient': False,
                'reason': f"计算失败: {str(e)}"
            }
    
    def validate_data(self, data: pd.DataFrame) -> bool:
        """
        验证输入数据格式
        
        Args:
            data: 股票数据DataFrame
            
        Returns:
            bool: 数据是否有效
        """
        required_columns = ['open', 'high', 'low', 'close', 'volume']
        return all(col in data.columns for col in required_columns) and len(data) > 0
    
    def analyze_stock(self, 
                     symbol: str, 
                     market: str = 'cn',
                     lookback_days: int = 90,
                     max_range_pct: float = 10.0,
                     min_trading_days: int = 60,
                     price_type: str = 'close') -> Dict[str, Any]:
        """
        分析股票的窄幅整理情况
        
        Args:
            symbol: 股票代码
            market: 市场代码
            lookback_days: 回看天数，默认90天（约3个月）
            max_range_pct: 最大振幅百分比，默认10%
            min_trading_days: 最少交易天数要求
            price_type: 价格类型，默认收盘价
            
        Returns:
            Dict: 分析结果
        """
        try:
            # 获取历史数据
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=lookback_days + 30)  # 多取一些数据以确保有足够的交易日
            
            # 使用get_ohlcv_dataframe方法直接获取DataFrame
            df = self.stock_repo.get_ohlcv_dataframe(
                symbol=symbol,
                market=market,
                start_date=start_date.strftime('%Y-%m-%d'),
                end_date=end_date.strftime('%Y-%m-%d')
            )
            
            if df is None or len(df) == 0:
                return self._create_empty_result("无数据")
            
            # 使用calculate方法进行计算
            result = self.calculate(
                data=df,
                lookback_days=lookback_days,
                max_range_pct=max_range_pct,
                min_trading_days=min_trading_days,
                price_type=price_type
            )
            
            # 添加股票信息
            result['symbol'] = symbol
            result['market'] = market
            
            return result
            
        except Exception as e:
            self.logger.error(f"分析股票 {symbol} 窄幅整理失败: {str(e)}")
            return self._create_empty_result(f"分析失败: {str(e)}")
    
    def get_recommendation(self, analysis_result: Dict[str, Any]) -> str:
        """
        根据分析结果给出投资建议
        
        Args:
            analysis_result: 分析结果
            
        Returns:
            str: 投资建议
        """
        if not analysis_result.get('data_sufficient', False):
            return "数据不足，无法给出建议"
        
        if not analysis_result.get('signal', False):
            range_pct = analysis_result.get('range_pct', 0)
            threshold = analysis_result.get('max_range_threshold', 10)
            return f"振幅过大({range_pct:.2f}% > {threshold}%)，不符合窄幅整理条件"
        
        # 根据价格位置给出建议
        price_position = analysis_result.get('price_position', 50)
        range_pct = analysis_result.get('range_pct', 0)
        volatility = analysis_result.get('volatility', 0)
        
        if price_position <= 30:
            position_desc = "接近区间底部"
            suggestion = "可考虑逢低布局"
        elif price_position >= 70:
            position_desc = "接近区间顶部"
            suggestion = "建议等待回调"
        else:
            position_desc = "处于区间中部"
            suggestion = "可等待明确突破信号"
        
        return f"窄幅整理({range_pct:.2f}%)，{position_desc}，{suggestion}"
    
    def _create_empty_result(self, reason: str) -> Dict[str, Any]:
        """创建空结果"""
        return {
            'signal': False,
            'data_sufficient': False,
            'reason': reason,
            'analysis_time': datetime.now().isoformat()
        }
    
    def get_signal_strength(self, analysis_result: Dict[str, Any]) -> float:
        """
        获取信号强度 (0-1)
        
        Args:
            analysis_result: 分析结果
            
        Returns:
            float: 信号强度
        """
        if not analysis_result.get('signal', False):
            return 0.0
        
        range_pct = analysis_result.get('range_pct', 0)
        max_threshold = analysis_result.get('max_range_threshold', 10)
        
        # 振幅越小，信号强度越高
        if max_threshold > 0:
            strength = 1.0 - (range_pct / max_threshold)
            return max(0.0, min(1.0, strength))
        
        return 0.5
# 现价低于均价指标
from typing import Dict, Any, Optional
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from indicators.base_indicator import BaseIndicator
from core.exceptions import StockAnalysisException


class PriceBelowMAIndicator(BaseIndicator):
    """现价低于均价指标
    
    用于筛选现价低于指定时间框架均价的股票，支持日、周、月均线。
    例如：现价低于150日收盘价均价、现价低于20周均价、现价低于12月均价。
    """
    
    def __init__(self):
        super().__init__(
            name="现价低于均价",
            description="筛选现价低于指定日期均价的股票"
        )
    
    def validate_data(self, data: pd.DataFrame) -> bool:
        """验证输入数据格式
        
        Args:
            data: 股票数据DataFrame
            
        Returns:
            bool: 数据是否有效
        """
        if data.empty:
            self.logger.warning("数据为空")
            return False
        
        # 检查必需的列
        if 'close' not in data.columns:
            self.logger.warning("缺少必需的列: close")
            return False
        
        # 检查索引是否为日期类型（BaseIndicator已确保索引是DatetimeIndex）
        if not isinstance(data.index, pd.DatetimeIndex):
            self.logger.warning("索引不是日期类型")
            return False
        
        # 检查数据类型
        if not pd.api.types.is_numeric_dtype(data['close']):
            self.logger.warning("收盘价列不是数值类型")
            return False
        
        return True
    
    def _resample_data(self, data: pd.DataFrame, timeframe: str) -> pd.DataFrame:
        """根据时间框架重采样数据
        
        Args:
            data: 原始日线数据
            timeframe: 时间框架 ('D'=日, 'W'=周, 'M'=月)
            
        Returns:
            pd.DataFrame: 重采样后的数据
        """
        if timeframe == 'D':
            return data  # 日线数据不需要重采样
        
        # 处理月线的新格式要求
        resample_rule = timeframe
        if timeframe.upper() == 'M':
            resample_rule = 'ME'  # 使用月末频率避免FutureWarning
        
        # 对于周线和月线，需要重采样
        resampled = data.resample(resample_rule).agg({
            'open': 'first',
            'high': 'max',
            'low': 'min',
            'close': 'last',
            'volume': 'sum' if 'volume' in data.columns else 'last'
        }).dropna()
        
        return resampled
    
    def calculate(self, data: pd.DataFrame, **kwargs) -> Dict[str, Any]:
        """计算现价是否低于指定时间框架均价
        
        Args:
            data: 股票数据DataFrame，包含date, close列
            **kwargs: 指标参数
                - ma_period: 均价计算周期，默认150
                - timeframe: 时间框架，'D'(日)/'W'(周)/'M'(月)，默认'D'
                - price_type: 价格类型，默认'close'（收盘价）
                
        Returns:
            Dict[str, Any]: 计算结果
        """
        if not self.validate_data(data):
            raise StockAnalysisException("数据验证失败")
        
        # 获取参数
        ma_period = kwargs.get('ma_period', 150)
        timeframe = kwargs.get('timeframe', 'D').upper()
        price_type = kwargs.get('price_type', 'close')
        
        # 验证参数
        if ma_period <= 0:
            raise StockAnalysisException("均价周期必须大于0")
        
        if timeframe not in ['D', 'W', 'M']:
            raise StockAnalysisException("时间框架必须是 'D'(日)、'W'(周) 或 'M'(月)")
        
        if price_type not in data.columns:
            raise StockAnalysisException(f"价格类型 '{price_type}' 不存在于数据中")
        
        # 确保数据按日期排序（date是索引）
        data_sorted = data.sort_index().copy()
        
        # 根据时间框架重采样数据
        resampled_data = self._resample_data(data_sorted, timeframe)
        
        # 获取时间框架的中文名称
        timeframe_names = {'D': '日', 'W': '周', 'M': '月'}
        timeframe_name = timeframe_names[timeframe]
        
        # 检查数据量是否足够
        if len(resampled_data) < ma_period:
            return {
                'signal': False,
                'reason': f'数据不足，需要至少{ma_period}{timeframe_name}数据，实际只有{len(resampled_data)}{timeframe_name}',
                'current_price': None,
                'ma_value': None,
                'ma_period': ma_period,
                'timeframe': timeframe,
                'timeframe_name': timeframe_name,
                'price_type': price_type,
                'data_sufficient': False
            }
        
        # 计算移动平均线
        resampled_data[f'ma_{ma_period}'] = resampled_data[price_type].rolling(window=ma_period).mean()
        
        # 获取最新数据（使用原始日线数据的最新价格）
        current_price = data_sorted[price_type].iloc[-1]
        ma_value = resampled_data[f'ma_{ma_period}'].iloc[-1]
        
        # 判断是否满足条件
        signal = current_price < ma_value if not pd.isna(ma_value) else False
        
        # 计算偏离程度
        deviation_pct = ((current_price - ma_value) / ma_value * 100) if not pd.isna(ma_value) else None
        
        # 计算历史统计信息（基于重采样后的数据）
        valid_ma_data = resampled_data[f'ma_{ma_period}'].dropna()
        price_below_ma_count = len(resampled_data[resampled_data[price_type] < resampled_data[f'ma_{ma_period}']].dropna())
        total_valid_count = len(valid_ma_data)
        below_ma_ratio = (price_below_ma_count / total_valid_count * 100) if total_valid_count > 0 else 0
        
        return {
            'signal': signal,
            'reason': f'现价{"低于" if signal else "高于或等于"}{ma_period}{timeframe_name}{price_type}均价',
            'current_price': float(current_price),
            'ma_value': float(ma_value) if not pd.isna(ma_value) else None,
            'deviation_pct': float(deviation_pct) if deviation_pct is not None else None,
            'ma_period': ma_period,
            'timeframe': timeframe,
            'timeframe_name': timeframe_name,
            'price_type': price_type,
            'data_sufficient': True,
            'latest_date': data_sorted.index[-1].strftime('%Y-%m-%d') if hasattr(data_sorted.index[-1], 'strftime') else str(data_sorted.index[-1]),
            'statistics': {
                'below_ma_count': price_below_ma_count,
                'total_valid_count': total_valid_count,
                'below_ma_ratio_pct': round(below_ma_ratio, 2)
            }
        }
    
    def analyze_multiple_periods(self, symbol: str, market: str = 'cn', 
                               periods: Optional[list] = None, 
                               timeframe: str = 'D',
                               price_type: str = 'close',
                               **kwargs) -> Dict[str, Any]:
        """分析多个均价周期
        
        Args:
            symbol: 股票代码
            market: 市场类型
            periods: 均价周期列表，默认根据时间框架自动选择
            timeframe: 时间框架，'D'(日)/'W'(周)/'M'(月)，默认'D'
            price_type: 价格类型
            **kwargs: 其他参数
            
        Returns:
            Dict[str, Any]: 多周期分析结果
        """
        # 根据时间框架设置默认周期
        if periods is None:
            if timeframe.upper() == 'D':
                periods = [20, 50, 150, 250]  # 日线：20日、50日、150日、250日
            elif timeframe.upper() == 'W':
                periods = [4, 13, 26, 52]     # 周线：4周、13周、26周、52周
            else:  # 'M'
                periods = [3, 6, 12, 24]      # 月线：3月、6月、12月、24月
        
        timeframe_names = {'D': '日', 'W': '周', 'M': '月'}
        timeframe_name = timeframe_names.get(timeframe.upper(), '日')
        
        results = {
            'symbol': symbol,
            'market': market,
            'timeframe': timeframe.upper(),
            'timeframe_name': timeframe_name,
            'price_type': price_type,
            'analysis_time': datetime.now().isoformat(),
            'periods': {}
        }
        
        # 获取股票数据（只获取一次，所有周期共用）
        from utils.data_fetcher import get_stock_data_smart
        try:
            data = get_stock_data_smart(symbol, market, force_update=False)
            if data.empty:
                raise StockAnalysisException("股票数据为空")
        except Exception as e:
            self.logger.error(f"获取股票数据失败: {str(e)}")
            # 所有周期都标记为失败
            for period in periods:
                results['periods'][f'{period}{timeframe_name}'] = {
                    'signal': False,
                    'reason': f'数据获取失败: {str(e)}',
                    'error': True
                }
            return results
        
        for period in periods:
            try:
                result = self.analyze_stock(symbol, market, data, ma_period=period, timeframe=timeframe, price_type=price_type, **kwargs)
                results['periods'][f'{period}{timeframe_name}'] = result
            except Exception as e:
                self.logger.error(f"分析{period}{timeframe_name}均价失败: {str(e)}")
                results['periods'][f'{period}{timeframe_name}'] = {
                    'signal': False,
                    'reason': f'分析失败: {str(e)}',
                    'error': True
                }
        
        # 统计满足条件的周期数
        signal_count = sum(1 for result in results['periods'].values() 
                          if isinstance(result, dict) and result.get('signal', False))
        results['summary'] = {
            'total_periods': len(periods),
            'signal_periods': signal_count,
            'signal_ratio_pct': round(signal_count / len(periods) * 100, 2)
        }
        
        return results
    
    def get_recommendation(self, analysis_result: Dict[str, Any]) -> str:
        """根据分析结果给出建议
        
        Args:
            analysis_result: 分析结果
            
        Returns:
            str: 投资建议
        """
        if not analysis_result.get('signal', False):
            return "现价高于均价，不符合筛选条件"
        
        deviation_pct = analysis_result.get('deviation_pct', 0)
        ma_period = analysis_result.get('ma_period', 0)
        timeframe_name = analysis_result.get('timeframe_name', '日')
        
        if deviation_pct is None:
            return "数据不足，无法给出建议"
        
        if deviation_pct <= -10:
            return f"现价大幅低于{ma_period}{timeframe_name}均价({deviation_pct:.2f}%)，可能存在超跌机会"
        elif deviation_pct <= -5:
            return f"现价明显低于{ma_period}{timeframe_name}均价({deviation_pct:.2f}%)，值得关注"
        else:
            return f"现价略低于{ma_period}{timeframe_name}均价({deviation_pct:.2f}%)，符合筛选条件"
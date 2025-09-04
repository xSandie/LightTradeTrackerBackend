# Vegas通道指标
from typing import Dict, Any, List, Optional, Tuple
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from indicators.base_indicator import BaseIndicator
from core.exceptions import StockAnalysisException
from utils.stock_info import get_stock_name


class VegasChannelIndicator(BaseIndicator):
    """Vegas通道指标
    
    Vegas通道是一种技术分析工具，使用多条移动平均线构成通道。
    当股价踩入通道时，可能是一个买入信号。
    
    默认参数：
    - 快速通道：144日和169日移动平均线
    - 慢速通道：576日和676日移动平均线
    """
    
    def __init__(self):
        super().__init__(
            name="Vegas通道",
            description="筛选踩入Vegas通道的股票"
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
        required_columns = ['open', 'high', 'low', 'close']
        for col in required_columns:
            if col not in data.columns:
                self.logger.warning(f"缺少必需的列: {col}")
                return False
        
        # 检查索引是否为日期类型（BaseIndicator已确保索引是DatetimeIndex）
        if not isinstance(data.index, pd.DatetimeIndex):
            self.logger.warning("索引不是日期类型")
            return False
        
        # 检查数据类型
        for col in required_columns:
            if not pd.api.types.is_numeric_dtype(data[col]):
                self.logger.warning(f"{col}列不是数值类型")
                return False
        
        return True
    
    def calculate(self, data: pd.DataFrame, **kwargs) -> Dict[str, Any]:
        """计算Vegas通道指标
        
        Args:
            data: 股票数据DataFrame，包含open, high, low, close列
            **kwargs: 指标参数
                - fast_ma1: 快速通道第一条均线周期，默认144
                - fast_ma2: 快速通道第二条均线周期，默认169
                - slow_ma1: 慢速通道第一条均线周期，默认576
                - slow_ma2: 慢速通道第二条均线周期，默认676
                - price_type: 价格类型，默认'close'（收盘价）
                - channel_type: 通道类型，'fast'(快速)、'slow'(慢速)或'both'(双通道)，默认'both'
                
        Returns:
            Dict[str, Any]: 计算结果
        """
        if not self.validate_data(data):
            raise StockAnalysisException("数据验证失败")
        
        # 获取参数
        fast_ma1 = kwargs.get('fast_ma1', 144)
        fast_ma2 = kwargs.get('fast_ma2', 169)
        slow_ma1 = kwargs.get('slow_ma1', 576)
        slow_ma2 = kwargs.get('slow_ma2', 676)
        price_type = kwargs.get('price_type', 'close')
        channel_type = kwargs.get('channel_type', 'both')
        
        # 验证参数
        if price_type not in data.columns:
            raise StockAnalysisException(f"价格类型 '{price_type}' 不存在于数据中")
        
        if channel_type not in ['fast', 'slow', 'both']:
            raise StockAnalysisException("通道类型必须是 'fast'、'slow' 或 'both'")
        
        # 确保数据按日期排序
        data_sorted = data.sort_index().copy()
        
        # 计算移动平均线
        fast_ma1_values = data_sorted[price_type].rolling(window=fast_ma1, min_periods=1).mean()
        fast_ma2_values = data_sorted[price_type].rolling(window=fast_ma2, min_periods=1).mean()
        slow_ma1_values = data_sorted[price_type].rolling(window=slow_ma1, min_periods=1).mean()
        slow_ma2_values = data_sorted[price_type].rolling(window=slow_ma2, min_periods=1).mean()
        
        # 获取最新数据
        if len(data_sorted) == 0:
            raise StockAnalysisException("没有足够的数据进行计算")
        
        latest_data = data_sorted.iloc[-1]
        latest_price = latest_data[price_type]
        latest_date = latest_data.name
        
        # 获取最新的移动平均线值
        latest_fast_ma1 = fast_ma1_values.iloc[-1]
        latest_fast_ma2 = fast_ma2_values.iloc[-1]
        latest_slow_ma1 = slow_ma1_values.iloc[-1]
        latest_slow_ma2 = slow_ma2_values.iloc[-1]
        
        # 计算通道边界
        fast_channel_upper = max(latest_fast_ma1, latest_fast_ma2)
        fast_channel_lower = min(latest_fast_ma1, latest_fast_ma2)
        slow_channel_upper = max(latest_slow_ma1, latest_slow_ma2)
        slow_channel_lower = min(latest_slow_ma1, latest_slow_ma2)
        
        # 判断是否踩入通道
        in_fast_channel = fast_channel_lower <= latest_price <= fast_channel_upper
        in_slow_channel = slow_channel_lower <= latest_price <= slow_channel_upper
        
        # 根据通道类型判断信号
        signal = False
        signal_description = ""
        
        if channel_type == 'fast':
            signal = in_fast_channel
            signal_description = "踩入快速通道" if signal else "未踩入快速通道"
        elif channel_type == 'slow':
            signal = in_slow_channel
            signal_description = "踩入慢速通道" if signal else "未踩入慢速通道"
        else:  # both
            signal = in_fast_channel or in_slow_channel
            if in_fast_channel and in_slow_channel:
                signal_description = "同时踩入快慢通道"
            elif in_fast_channel:
                signal_description = "踩入快速通道"
            elif in_slow_channel:
                signal_description = "踩入慢速通道"
            else:
                signal_description = "未踩入任何通道"
        
        # 计算价格相对于通道的位置百分比
        fast_channel_width = fast_channel_upper - fast_channel_lower
        slow_channel_width = slow_channel_upper - slow_channel_lower
        
        fast_position_pct = 0
        slow_position_pct = 0
        
        if fast_channel_width > 0:
            fast_position_pct = ((latest_price - fast_channel_lower) / fast_channel_width) * 100
        
        if slow_channel_width > 0:
            slow_position_pct = ((latest_price - slow_channel_lower) / slow_channel_width) * 100
        
        return {
            'signal': signal,
            'signal_description': signal_description,
            'current_price': latest_price,
            'latest_date': latest_date,
            'fast_channel': {
                'ma1': latest_fast_ma1,
                'ma2': latest_fast_ma2,
                'upper': fast_channel_upper,
                'lower': fast_channel_lower,
                'width': fast_channel_width,
                'in_channel': in_fast_channel,
                'position_pct': fast_position_pct
            },
            'slow_channel': {
                'ma1': latest_slow_ma1,
                'ma2': latest_slow_ma2,
                'upper': slow_channel_upper,
                'lower': slow_channel_lower,
                'width': slow_channel_width,
                'in_channel': in_slow_channel,
                'position_pct': slow_position_pct
            },
            'parameters': {
                'fast_ma1': fast_ma1,
                'fast_ma2': fast_ma2,
                'slow_ma1': slow_ma1,
                'slow_ma2': slow_ma2,
                'price_type': price_type,
                'channel_type': channel_type
            }
        }
    
    def analyze_stock(self, symbol: str, market: str, data: pd.DataFrame, **kwargs) -> Dict[str, Any]:
        """分析单只股票的Vegas通道状态
        
        Args:
            symbol: 股票代码
            market: 市场类型
            data: 股票数据DataFrame
            **kwargs: 指标参数
            
        Returns:
            Dict[str, Any]: 分析结果
        """
        try:
            # 处理数据格式
            processed_data = self.process_data(data)
            
            # 计算指标
            result = self.calculate(processed_data, **kwargs)
            
            # 添加基础信息
            result.update({
                'symbol': symbol,
                'market': market,
                'stock_name': get_stock_name(symbol, market),
                'indicator_name': self.name,
                'analysis_time': datetime.now().isoformat(),
                'data_range': {
                    'start_date': self._get_date_range(processed_data, 'min') if not processed_data.empty else None,
                    'end_date': self._get_date_range(processed_data, 'max') if not processed_data.empty else None,
                    'total_records': len(processed_data)
                }
            })
            
            self._data = processed_data
            self._results = result
            
            return result
            
        except Exception as e:
            self.logger.error(f"分析股票 {symbol} 时出错: {str(e)}")
            raise StockAnalysisException(f"分析股票 {symbol} 失败: {str(e)}")
    
    def analyze_multiple_periods(self, symbol: str, 
                               fast_periods: List[Tuple[int, int]] = None,
                               slow_periods: List[Tuple[int, int]] = None,
                               **kwargs) -> List[Dict[str, Any]]:
        """分析多个Vegas通道参数组合
        
        Args:
            symbol: 股票代码
            fast_periods: 快速通道参数列表，每个元素为(ma1, ma2)元组
            slow_periods: 慢速通道参数列表，每个元素为(ma1, ma2)元组
            **kwargs: 其他指标参数
            
        Returns:
            List[Dict[str, Any]]: 多个参数组合的分析结果
        """
        if fast_periods is None:
            fast_periods = [(144, 169), (89, 144), (55, 89)]
        
        if slow_periods is None:
            slow_periods = [(576, 676), (377, 576), (233, 377)]
        
        results = []
        
        # 分析快速通道
        for fast_ma1, fast_ma2 in fast_periods:
            params = kwargs.copy()
            params.update({
                'fast_ma1': fast_ma1,
                'fast_ma2': fast_ma2,
                'channel_type': 'fast'
            })
            
            try:
                result = self.analyze_stock(symbol, **params)
                result['analysis_type'] = f'快速通道({fast_ma1},{fast_ma2})'
                results.append(result)
            except Exception as e:
                self.logger.warning(f"分析快速通道({fast_ma1},{fast_ma2})失败: {str(e)}")
        
        # 分析慢速通道
        for slow_ma1, slow_ma2 in slow_periods:
            params = kwargs.copy()
            params.update({
                'slow_ma1': slow_ma1,
                'slow_ma2': slow_ma2,
                'channel_type': 'slow'
            })
            
            try:
                result = self.analyze_stock(symbol, **params)
                result['analysis_type'] = f'慢速通道({slow_ma1},{slow_ma2})'
                results.append(result)
            except Exception as e:
                self.logger.warning(f"分析慢速通道({slow_ma1},{slow_ma2})失败: {str(e)}")
        
        return results
    
    def get_recommendation(self, result: Dict[str, Any]) -> str:
        """根据分析结果给出投资建议
        
        Args:
            result: 分析结果
            
        Returns:
            str: 投资建议
        """
        if not result.get('signal', False):
            return "不建议买入：股价未踩入Vegas通道"
        
        signal_desc = result.get('signal_description', '')
        fast_channel = result.get('fast_channel', {})
        slow_channel = result.get('slow_channel', {})
        
        recommendations = []
        
        if fast_channel.get('in_channel', False):
            fast_pos = fast_channel.get('position_pct', 0)
            if fast_pos < 30:
                recommendations.append("快速通道下沿附近，可考虑买入")
            elif fast_pos > 70:
                recommendations.append("快速通道上沿附近，谨慎买入")
            else:
                recommendations.append("快速通道中部，适中买入时机")
        
        if slow_channel.get('in_channel', False):
            slow_pos = slow_channel.get('position_pct', 0)
            if slow_pos < 30:
                recommendations.append("慢速通道下沿附近，较好买入时机")
            elif slow_pos > 70:
                recommendations.append("慢速通道上沿附近，观望为主")
            else:
                recommendations.append("慢速通道中部，可考虑买入")
        
        if not recommendations:
            return f"建议关注：{signal_desc}"
        
        return "；".join(recommendations)
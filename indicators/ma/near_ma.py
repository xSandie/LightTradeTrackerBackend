# 价格接近均线指标
from typing import Dict, Any, Optional
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from indicators.base_indicator import BaseIndicator
from core.exceptions import StockAnalysisException


class NearMAIndicator(BaseIndicator):
    """价格接近均线指标
    
    用于筛选现价（或指定日期）收盘价在某条MA或EMA均线上或下指定范围内的股票。
    支持日、周、月均线，支持MA和EMA两种均线类型。
    例如：现价在20日MA上下3%范围内、现价在50日EMA上下5%范围内。
    """
    
    def __init__(self):
        super().__init__(
            name="价格接近均线",
            description="筛选价格在指定均线上下指定范围内的股票"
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
        required_columns = ['close']
        for col in required_columns:
            if col not in data.columns:
                self.logger.warning(f"缺少必需的列: {col}")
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
    
    def _calculate_ma(self, data: pd.Series, period: int, ma_type: str = 'SMA') -> pd.Series:
        """计算移动平均线
        
        Args:
            data: 价格数据Series
            period: 均线周期
            ma_type: 均线类型，'SMA'(简单移动平均) 或 'EMA'(指数移动平均)
            
        Returns:
            pd.Series: 移动平均线数据
        """
        if ma_type.upper() == 'SMA':
            return data.rolling(window=period).mean()
        elif ma_type.upper() == 'EMA':
            return data.ewm(span=period, adjust=False).mean()
        else:
            raise StockAnalysisException(f"不支持的均线类型: {ma_type}，支持 'SMA' 或 'EMA'")
    
    def calculate(self, data: pd.DataFrame, **kwargs) -> Dict[str, Any]:
        """计算价格是否在指定均线附近
        
        Args:
            data: 股票数据DataFrame，包含date, close列
            **kwargs: 指标参数
                - ma_period: 均线计算周期，默认20
                - ma_type: 均线类型，'SMA'(简单移动平均) 或 'EMA'(指数移动平均)，默认'SMA'
                - timeframe: 时间框架，'D'(日)/'W'(周)/'M'(月)，默认'D'
                - price_type: 价格类型，默认'close'（收盘价）
                - tolerance_pct: 容忍范围百分比，默认3.0（表示3%）
                - target_date: 目标日期，默认None（使用最新日期）
                - direction: 方向，'both'(上下都可以)/'above'(仅上方)/'below'(仅下方)，默认'both'
                
        Returns:
            Dict[str, Any]: 计算结果
        """
        if not self.validate_data(data):
            raise StockAnalysisException("数据验证失败")
        
        # 获取参数
        ma_period = kwargs.get('ma_period', 20)
        ma_type = kwargs.get('ma_type', 'SMA').upper()
        timeframe = kwargs.get('timeframe', 'D').upper()
        price_type = kwargs.get('price_type', 'close')
        tolerance_pct = kwargs.get('tolerance_pct', 3.0)
        target_date = kwargs.get('target_date', None)
        direction = kwargs.get('direction', 'both').lower()
        
        # 验证参数
        if ma_period <= 0:
            raise StockAnalysisException("均线周期必须大于0")
        
        if ma_type not in ['SMA', 'EMA']:
            raise StockAnalysisException("均线类型必须是 'SMA' 或 'EMA'")
        
        if timeframe not in ['D', 'W', 'M']:
            raise StockAnalysisException("时间框架必须是 'D'(日)、'W'(周) 或 'M'(月)")
        
        if price_type not in data.columns:
            raise StockAnalysisException(f"价格类型 '{price_type}' 不存在于数据中")
        
        if tolerance_pct < 0:
            raise StockAnalysisException("容忍范围百分比必须大于等于0")
        
        if direction not in ['both', 'above', 'below']:
            raise StockAnalysisException("方向必须是 'both'、'above' 或 'below'")
        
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
                'ma_type': ma_type,
                'timeframe': timeframe,
                'timeframe_name': timeframe_name,
                'price_type': price_type,
                'tolerance_pct': tolerance_pct,
                'direction': direction,
                'data_sufficient': False
            }
        
        # 计算移动平均线
        ma_column = f'{ma_type.lower()}_{ma_period}'
        resampled_data[ma_column] = self._calculate_ma(resampled_data[price_type], ma_period, ma_type)
        
        # 确定目标日期的价格和均线值
        if target_date:
            try:
                target_date_parsed = pd.to_datetime(target_date)
                # 在重采样数据中找到最接近的日期
                closest_date_idx = resampled_data.index.get_indexer([target_date_parsed], method='nearest')[0]
                if closest_date_idx == -1:
                    raise StockAnalysisException(f"无法找到目标日期 {target_date} 附近的数据")
                
                target_price = resampled_data[price_type].iloc[closest_date_idx]
                target_ma_value = resampled_data[ma_column].iloc[closest_date_idx]
                actual_date = resampled_data.index[closest_date_idx]
            except Exception as e:
                raise StockAnalysisException(f"处理目标日期失败: {str(e)}")
        else:
            # 使用最新数据（使用原始日线数据的最新价格）
            target_price = data_sorted[price_type].iloc[-1]
            target_ma_value = resampled_data[ma_column].iloc[-1]
            actual_date = data_sorted.index[-1]
        
        # 计算偏离程度
        if pd.isna(target_ma_value):
            return {
                'signal': False,
                'reason': f'目标日期的{ma_type}{ma_period}{timeframe_name}均线值无效',
                'current_price': float(target_price),
                'ma_value': None,
                'deviation_pct': None,
                'ma_period': ma_period,
                'ma_type': ma_type,
                'timeframe': timeframe,
                'timeframe_name': timeframe_name,
                'price_type': price_type,
                'tolerance_pct': tolerance_pct,
                'direction': direction,
                'data_sufficient': True,
                'target_date': actual_date.strftime('%Y-%m-%d') if hasattr(actual_date, 'strftime') else str(actual_date)
            }
        
        deviation_pct = ((target_price - target_ma_value) / target_ma_value * 100)
        abs_deviation_pct = abs(deviation_pct)
        
        # 判断是否满足条件
        signal = False
        if direction == 'both':
            signal = abs_deviation_pct <= tolerance_pct
        elif direction == 'above':
            signal = 0 <= deviation_pct <= tolerance_pct
        elif direction == 'below':
            signal = -tolerance_pct <= deviation_pct <= 0
        
        # 生成描述信息
        direction_desc = {
            'both': '上下',
            'above': '上方',
            'below': '下方'
        }[direction]
        
        if signal:
            reason = f'价格在{ma_type}{ma_period}{timeframe_name}均线{direction_desc}{tolerance_pct}%范围内'
        else:
            reason = f'价格不在{ma_type}{ma_period}{timeframe_name}均线{direction_desc}{tolerance_pct}%范围内'
        
        # 计算历史统计信息（基于重采样后的数据）
        valid_ma_data = resampled_data[ma_column].dropna()
        valid_price_data = resampled_data[price_type][valid_ma_data.index]
        
        # 计算历史上在范围内的次数
        historical_deviations = ((valid_price_data - valid_ma_data) / valid_ma_data * 100)
        
        if direction == 'both':
            in_range_count = len(historical_deviations[abs(historical_deviations) <= tolerance_pct])
        elif direction == 'above':
            in_range_count = len(historical_deviations[(historical_deviations >= 0) & (historical_deviations <= tolerance_pct)])
        else:  # below
            in_range_count = len(historical_deviations[(historical_deviations <= 0) & (historical_deviations >= -tolerance_pct)])
        
        total_valid_count = len(valid_ma_data)
        in_range_ratio = (in_range_count / total_valid_count * 100) if total_valid_count > 0 else 0
        
        return {
            'signal': signal,
            'reason': reason,
            'current_price': float(target_price),
            'ma_value': float(target_ma_value),
            'deviation_pct': float(deviation_pct),
            'abs_deviation_pct': float(abs_deviation_pct),
            'ma_period': ma_period,
            'ma_type': ma_type,
            'timeframe': timeframe,
            'timeframe_name': timeframe_name,
            'price_type': price_type,
            'tolerance_pct': tolerance_pct,
            'direction': direction,
            'data_sufficient': True,
            'target_date': actual_date.strftime('%Y-%m-%d') if hasattr(actual_date, 'strftime') else str(actual_date),
            'statistics': {
                'in_range_count': in_range_count,
                'total_valid_count': total_valid_count,
                'in_range_ratio_pct': round(in_range_ratio, 2)
            }
        }
    
    def analyze_multiple_periods(self, symbol: str, market: str = 'cn', 
                               periods: Optional[list] = None, 
                               ma_type: str = 'SMA',
                               timeframe: str = 'D',
                               price_type: str = 'close',
                               tolerance_pct: float = 3.0,
                               direction: str = 'both',
                               **kwargs) -> Dict[str, Any]:
        """分析多个均线周期
        
        Args:
            symbol: 股票代码
            market: 市场类型
            periods: 均线周期列表，默认根据时间框架自动选择
            ma_type: 均线类型
            timeframe: 时间框架，'D'(日)/'W'(周)/'M'(月)，默认'D'
            price_type: 价格类型
            tolerance_pct: 容忍范围百分比
            direction: 方向
            **kwargs: 其他参数
            
        Returns:
            Dict[str, Any]: 多周期分析结果
        """
        # 根据时间框架设置默认周期
        if periods is None:
            if timeframe.upper() == 'D':
                periods = [5, 10, 20, 50, 150, 250]  # 日线：5日、10日、20日、50日、150日、250日
            elif timeframe.upper() == 'W':
                periods = [4, 13, 26, 52]     # 周线：4周、13周、26周、52周
            else:  # 'M'
                periods = [3, 6, 12, 24]      # 月线：3月、6月、12月、24月
        
        timeframe_names = {'D': '日', 'W': '周', 'M': '月'}
        timeframe_name = timeframe_names.get(timeframe.upper(), '日')
        
        results = {
            'symbol': symbol,
            'market': market,
            'ma_type': ma_type,
            'timeframe': timeframe.upper(),
            'timeframe_name': timeframe_name,
            'price_type': price_type,
            'tolerance_pct': tolerance_pct,
            'direction': direction,
            'analysis_time': datetime.now().isoformat(),
            'periods': {}
        }
        
        for period in periods:
            try:
                result = self.analyze_stock(
                    symbol, market, 
                    ma_period=period, 
                    ma_type=ma_type,
                    timeframe=timeframe, 
                    price_type=price_type,
                    tolerance_pct=tolerance_pct,
                    direction=direction,
                    **kwargs
                )
                results['periods'][f'{ma_type}{period}{timeframe_name}'] = result
            except Exception as e:
                self.logger.error(f"分析{ma_type}{period}{timeframe_name}均线失败: {str(e)}")
                results['periods'][f'{ma_type}{period}{timeframe_name}'] = {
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
            return "价格不在指定均线范围内，不符合筛选条件"
        
        deviation_pct = analysis_result.get('deviation_pct', 0)
        abs_deviation_pct = analysis_result.get('abs_deviation_pct', 0)
        ma_period = analysis_result.get('ma_period', 0)
        ma_type = analysis_result.get('ma_type', 'SMA')
        timeframe_name = analysis_result.get('timeframe_name', '日')
        tolerance_pct = analysis_result.get('tolerance_pct', 3.0)
        direction = analysis_result.get('direction', 'both')
        
        if deviation_pct is None:
            return "数据不足，无法给出建议"
        
        # 根据偏离程度给出建议
        if abs_deviation_pct <= tolerance_pct * 0.3:  # 偏离很小
            return f"价格非常接近{ma_type}{ma_period}{timeframe_name}均线({deviation_pct:.2f}%)，可能是关键支撑/阻力位"
        elif abs_deviation_pct <= tolerance_pct * 0.6:  # 偏离适中
            return f"价格接近{ma_type}{ma_period}{timeframe_name}均线({deviation_pct:.2f}%)，值得关注"
        else:  # 偏离较大但仍在范围内
            if direction == 'above' and deviation_pct > 0:
                return f"价格在{ma_type}{ma_period}{timeframe_name}均线上方({deviation_pct:.2f}%)，接近阻力位"
            elif direction == 'below' and deviation_pct < 0:
                return f"价格在{ma_type}{ma_period}{timeframe_name}均线下方({deviation_pct:.2f}%)，接近支撑位"
            else:
                return f"价格在{ma_type}{ma_period}{timeframe_name}均线附近({deviation_pct:.2f}%)，符合筛选条件"
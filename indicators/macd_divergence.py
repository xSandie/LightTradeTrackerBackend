# MACD快慢线顶底背离指标
from typing import Dict, Any, List, Optional, Tuple
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from indicators.base_indicator import BaseIndicator
from core.exceptions import StockAnalysisException


class MACDDivergenceIndicator(BaseIndicator):
    """MACD快慢线顶底背离指标
    
    检测MACD指标与价格之间的顶背离和底背离信号：
    - 顶背离：价格创新高，但MACD未创新高，预示可能下跌
    - 底背离：价格创新低，但MACD未创新低，预示可能上涨
    """
    
    def __init__(self):
        super().__init__(
            name="MACD顶底背离",
            description="检测MACD快慢线与价格的顶底背离信号"
        )
    
    def validate_data(self, data: pd.DataFrame) -> bool:
        """验证输入数据格式"""
        # 检查必需的列，date可能是索引也可能是列
        required_columns = ['close', 'high', 'low']
        if not all(col in data.columns for col in required_columns):
            return False
        
        # 检查是否有日期信息（作为索引或列）
        has_date = 'date' in data.columns or data.index.name == 'date' or pd.api.types.is_datetime64_any_dtype(data.index)
        if not has_date:
            return False
        
        if len(data) < 60:  # MACD需要足够的数据
            return False
            
        return True
    
    def calculate_macd(self, data: pd.DataFrame, fast_period: int = 12, 
                      slow_period: int = 26, signal_period: int = 9) -> pd.DataFrame:
        """计算MACD指标
        
        Args:
            data: 股票数据
            fast_period: 快线周期
            slow_period: 慢线周期
            signal_period: 信号线周期
            
        Returns:
            包含MACD数据的DataFrame
        """
        df = data.copy()
        
        # 计算EMA
        ema_fast = df['close'].ewm(span=fast_period).mean()
        ema_slow = df['close'].ewm(span=slow_period).mean()
        
        # 计算MACD线
        df['macd'] = ema_fast - ema_slow
        
        # 计算信号线
        df['signal'] = df['macd'].ewm(span=signal_period).mean()
        
        # 计算柱状图
        df['histogram'] = df['macd'] - df['signal']
        
        return df
    
    def find_peaks_and_troughs(self, data: pd.DataFrame, column: str, 
                              window: int = 5) -> Tuple[List[int], List[int]]:
        """寻找峰值和谷值
        
        Args:
            data: 数据
            column: 要分析的列名
            window: 窗口大小
            
        Returns:
            (peaks, troughs): 峰值和谷值的索引列表
        """
        values = data[column].values
        peaks = []
        troughs = []
        
        for i in range(window, len(values) - window):
            # 检查是否为峰值
            is_peak = True
            for j in range(i - window, i + window + 1):
                if j != i and values[j] >= values[i]:
                    is_peak = False
                    break
            if is_peak:
                peaks.append(i)
            
            # 检查是否为谷值
            is_trough = True
            for j in range(i - window, i + window + 1):
                if j != i and values[j] <= values[i]:
                    is_trough = False
                    break
            if is_trough:
                troughs.append(i)
        
        return peaks, troughs
    
    def detect_divergence(self, data: pd.DataFrame, price_peaks: List[int], 
                         price_troughs: List[int], macd_peaks: List[int], 
                         macd_troughs: List[int], lookback_days: int = 60) -> Dict[str, List[Dict]]:
        """检测背离信号
        
        Args:
            data: 包含价格和MACD数据的DataFrame
            price_peaks: 价格峰值索引
            price_troughs: 价格谷值索引
            macd_peaks: MACD峰值索引
            macd_troughs: MACD谷值索引
            lookback_days: 回看天数
            
        Returns:
            包含顶背离和底背离信号的字典
        """
        bearish_divergences = []  # 顶背离（看跌）
        bullish_divergences = []  # 底背离（看多）
        
        current_date = data.iloc[-1]['date']
        cutoff_date = current_date - timedelta(days=lookback_days)
        
        # 检测顶背离
        for i in range(len(price_peaks) - 1):
            for j in range(i + 1, len(price_peaks)):
                price_idx1, price_idx2 = price_peaks[i], price_peaks[j]
                
                # 检查日期范围
                if data.iloc[price_idx2]['date'] < cutoff_date:
                    continue
                
                price1 = data.iloc[price_idx1]['high']
                price2 = data.iloc[price_idx2]['high']
                
                # 价格创新高
                if price2 > price1:
                    # 寻找对应的MACD峰值
                    macd_peak1 = self._find_closest_peak(macd_peaks, price_idx1, data, 'macd')
                    macd_peak2 = self._find_closest_peak(macd_peaks, price_idx2, data, 'macd')
                    
                    if macd_peak1 is not None and macd_peak2 is not None:
                        macd1 = data.iloc[macd_peak1]['macd']
                        macd2 = data.iloc[macd_peak2]['macd']
                        
                        # MACD未创新高（顶背离）
                        if macd2 < macd1:
                            bearish_divergences.append({
                                'type': 'bearish',
                                'date': data.iloc[price_idx2]['date'],
                                'price_peak1': {'date': data.iloc[price_idx1]['date'], 'value': price1},
                                'price_peak2': {'date': data.iloc[price_idx2]['date'], 'value': price2},
                                'macd_peak1': {'date': data.iloc[macd_peak1]['date'], 'value': macd1},
                                'macd_peak2': {'date': data.iloc[macd_peak2]['date'], 'value': macd2},
                                'strength': abs(macd1 - macd2) / abs(macd1) if macd1 != 0 else 0
                            })
        
        # 检测底背离
        for i in range(len(price_troughs) - 1):
            for j in range(i + 1, len(price_troughs)):
                price_idx1, price_idx2 = price_troughs[i], price_troughs[j]
                
                # 检查日期范围
                if data.iloc[price_idx2]['date'] < cutoff_date:
                    continue
                
                price1 = data.iloc[price_idx1]['low']
                price2 = data.iloc[price_idx2]['low']
                
                # 价格创新低
                if price2 < price1:
                    # 寻找对应的MACD谷值
                    macd_trough1 = self._find_closest_peak(macd_troughs, price_idx1, data, 'macd')
                    macd_trough2 = self._find_closest_peak(macd_troughs, price_idx2, data, 'macd')
                    
                    if macd_trough1 is not None and macd_trough2 is not None:
                        macd1 = data.iloc[macd_trough1]['macd']
                        macd2 = data.iloc[macd_trough2]['macd']
                        
                        # MACD未创新低（底背离）
                        if macd2 > macd1:
                            bullish_divergences.append({
                                'type': 'bullish',
                                'date': data.iloc[price_idx2]['date'],
                                'price_trough1': {'date': data.iloc[price_idx1]['date'], 'value': price1},
                                'price_trough2': {'date': data.iloc[price_idx2]['date'], 'value': price2},
                                'macd_trough1': {'date': data.iloc[macd_trough1]['date'], 'value': macd1},
                                'macd_trough2': {'date': data.iloc[macd_trough2]['date'], 'value': macd2},
                                'strength': abs(macd2 - macd1) / abs(macd1) if macd1 != 0 else 0
                            })
        
        return {
            'bearish_divergences': bearish_divergences,
            'bullish_divergences': bullish_divergences
        }
    
    def _find_closest_peak(self, peaks: List[int], target_idx: int, 
                          data: pd.DataFrame, column: str, max_distance: int = 10) -> Optional[int]:
        """寻找最接近目标索引的峰值
        
        Args:
            peaks: 峰值索引列表
            target_idx: 目标索引
            data: 数据
            column: 列名
            max_distance: 最大距离
            
        Returns:
            最接近的峰值索引，如果没有找到则返回None
        """
        closest_peak = None
        min_distance = float('inf')
        
        for peak_idx in peaks:
            distance = abs(peak_idx - target_idx)
            if distance <= max_distance and distance < min_distance:
                min_distance = distance
                closest_peak = peak_idx
        
        return closest_peak
    
    def calculate(self, data: pd.DataFrame, fast_period: int = 12, 
                 slow_period: int = 26, signal_period: int = 9,
                 lookback_days: int = 60, peak_window: int = 5) -> Dict[str, Any]:
        """计算MACD背离指标
        
        Args:
            data: 股票数据DataFrame
            fast_period: MACD快线周期
            slow_period: MACD慢线周期
            signal_period: MACD信号线周期
            lookback_days: 背离检测回看天数
            peak_window: 峰谷检测窗口大小
            
        Returns:
            Dict[str, Any]: 计算结果
        """
        if not self.validate_data(data):
            raise StockAnalysisException("数据验证失败")
        
        # 处理日期索引或列
        df = data.copy()
        if 'date' not in df.columns:
            # 如果date是索引，将其转为列
            df = df.reset_index()
            if 'index' in df.columns and pd.api.types.is_datetime64_any_dtype(df['index']):
                df = df.rename(columns={'index': 'date'})
        
        # 确保数据按日期排序
        df = df.sort_values('date').reset_index(drop=True)
        
        # 转换日期格式
        if not pd.api.types.is_datetime64_any_dtype(df['date']):
            df['date'] = pd.to_datetime(df['date'])
        
        # 计算MACD
        df = self.calculate_macd(df, fast_period, slow_period, signal_period)
        
        # 寻找价格和MACD的峰谷
        price_peaks, price_troughs = self.find_peaks_and_troughs(df, 'high', peak_window)
        price_low_peaks, price_low_troughs = self.find_peaks_and_troughs(df, 'low', peak_window)
        macd_peaks, macd_troughs = self.find_peaks_and_troughs(df, 'macd', peak_window)
        
        # 合并价格峰谷（使用high的峰值和low的谷值）
        price_troughs = price_low_troughs
        
        # 检测背离
        divergences = self.detect_divergence(
            df, price_peaks, price_troughs, macd_peaks, macd_troughs, lookback_days
        )
        
        # 获取最新的MACD值
        latest_data = df.iloc[-1]
        
        # 统计结果
        total_divergences = len(divergences['bearish_divergences']) + len(divergences['bullish_divergences'])
        
        return {
            'has_divergence': total_divergences > 0,
            'total_divergences': total_divergences,
            'bearish_count': len(divergences['bearish_divergences']),
            'bullish_count': len(divergences['bullish_divergences']),
            'divergences': divergences,
            'latest_macd': {
                'date': latest_data['date'],
                'macd': latest_data['macd'],
                'signal': latest_data['signal'],
                'histogram': latest_data['histogram']
            },
            'parameters': {
                'fast_period': fast_period,
                'slow_period': slow_period,
                'signal_period': signal_period,
                'lookback_days': lookback_days,
                'peak_window': peak_window
            }
        }
    
    def get_recent_divergences(self, results: Dict[str, Any], days: int = 30) -> Dict[str, List[Dict]]:
        """获取最近的背离信号
        
        Args:
            results: calculate方法的返回结果
            days: 最近天数
            
        Returns:
            最近的背离信号
        """
        if 'divergences' not in results:
            return {'bearish_divergences': [], 'bullish_divergences': []}
        
        cutoff_date = datetime.now() - timedelta(days=days)
        
        recent_bearish = [
            div for div in results['divergences']['bearish_divergences']
            if pd.to_datetime(div['date']) >= cutoff_date
        ]
        
        recent_bullish = [
            div for div in results['divergences']['bullish_divergences']
            if pd.to_datetime(div['date']) >= cutoff_date
        ]
        
        return {
            'bearish_divergences': recent_bearish,
            'bullish_divergences': recent_bullish
        }
    
    def format_divergence_summary(self, results: Dict[str, Any]) -> str:
        """格式化背离摘要信息
        
        Args:
            results: calculate方法的返回结果
            
        Returns:
            格式化的摘要字符串
        """
        if not results['has_divergence']:
            return "未发现MACD背离信号"
        
        summary_parts = []
        
        if results['bearish_count'] > 0:
            summary_parts.append(f"顶背离: {results['bearish_count']}个")
        
        if results['bullish_count'] > 0:
            summary_parts.append(f"底背离: {results['bullish_count']}个")
        
        return f"发现MACD背离信号 - {', '.join(summary_parts)}"
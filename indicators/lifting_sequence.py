# 纯K线形态+区间整体上涨的底部抬升识别
import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional
from datetime import datetime

try:
    from .base_indicator import BaseIndicator
    from core.exceptions import StockAnalysisException
except ImportError:
    # 当直接运行此模块时使用绝对导入
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from indicators.base_indicator import BaseIndicator
    from core.exceptions import StockAnalysisException




class LiftingSequenceIndicator(BaseIndicator):
    """底部抬升序列指标
    
    算法逻辑：
        - 窗口大小为window根K线，分为4个子区间（每window/4根K线）
        - 子区间最低价递增（或允许1%回撤）
        - 整体上涨趋势：当前收盘价高于窗口起始收盘价，涨幅>0且≤10%
        - 窗口内价格波动比例(max - min) / min ≤ 10%
        - 窗口内所有收盘价不低于窗口起始收盘价
    """
    
    def __init__(self):
        super().__init__(
            name="底部抬升序列",
            description="识别股票价格中的底部抬升区域，用于发现潜在的上涨趋势"
        )
    
    def validate_data(self, data: pd.DataFrame) -> bool:
        """
        验证输入数据格式
        
        Args:
            data: 股票数据DataFrame
            
        Returns:
            bool: 数据是否有效
        """
        # 检查数据是否为空或数据点不足
        if data.empty or len(data) < 20:  # 至少需要20个数据点
            return False
        
        # 检查close列是否存在
        if 'close' not in data.columns:
            return False
        
        # 检查date：可能是列也可能是index
        has_date = ('date' in data.columns) or (data.index.name == 'date') or isinstance(data.index, pd.DatetimeIndex)
        if not has_date:
            return False
        
        return True
    
    def calculate(self, data: pd.DataFrame, 
                 min_points: int = 3, 
                 window: int = 20, 
                 min_gap: int = 2, 
                 max_range: float = 0.1, 
                 span: int = 2) -> Dict[str, Any]:
        """
        计算底部抬升区域
        
        算法逻辑：
        - 窗口大小为window根K线，分为4个子区间（每window/4根K线）
        - 子区间最低价递增（或允许1%回撤）
        - 整体上涨趋势：当前收盘价高于窗口起始收盘价，涨幅>0且≤10%
        - 窗口内价格波动比例(max - min) / min ≤ 10%
        - 窗口内所有收盘价不低于窗口起始收盘价
        
        Args:
            data: 股票数据DataFrame
            min_points: 最小抬升点数
            window: 滑动窗口大小
            min_gap: 最小间隔
            max_range: 最大波动范围
            span: 局部最小值检测跨度
            
        Returns:
            Dict[str, Any]: 计算结果
        """
        try:
            close = pd.Series(data['close']).reset_index(drop=True)
            high = pd.Series(data['high']).reset_index(drop=True)
            low = pd.Series(data['low']).reset_index(drop=True)
            
            # 获取日期数据：可能是列也可能是index
            if 'date' in data.columns:
                dates = pd.Series(data['date']).reset_index(drop=True)
            else:
                # date作为index的情况
                dates = pd.Series(data.index).reset_index(drop=True)
            
            # 查找底部抬升区域
            regions = self._find_lifting_zones(
                close, 
                high,
                low,
                dates, 
                window=window, 
                max_range=max_range
            )
            
            # 合并重叠区域
            merged_regions = self._merge_overlapping_regions(regions)
            
            # 计算统计信息
            stats = self._calculate_statistics(merged_regions, close, dates)
            
            return {
                'regions': merged_regions,
                'statistics': stats,
                'parameters': {
                    'min_points': min_points,
                    'window': window,
                    'min_gap': min_gap,
                    'max_range': max_range,
                    'span': span
                }
            }
            
        except Exception as e:
            self.logger.error(f"计算底部抬升区域失败: {str(e)}")
            raise StockAnalysisException(f"计算底部抬升区域失败: {str(e)}")
    
    def _find_lifting_zones(self, close: pd.Series, high: pd.Series, low: pd.Series, dates: pd.Series, 
                           window: int = 20,
                           max_range: float = 0.1) -> List[Dict[str, Any]]:
        """
        查找底部抬升区域
        
        简化算法逻辑：
        - 窗口大小为window根K线，分为4个子区间（每window/4根K线）
        - 找每个子区间的最小值，比较这些最小值是否递增
        - 整体上涨趋势：当前收盘价高于窗口起始收盘价，涨幅>0且≤10%
        - 窗口内价格波动比例使用最高价和最低价：(max_high - min_low) / min_low ≤ 10%
        
        Args:
            close: 收盘价序列
            high: 最高价序列
            low: 最低价序列
            dates: 日期序列
            window: 滑动窗口大小
            max_range: 最大波动范围
            
        Returns:
            List[Dict[str, Any]]: 抬升区域列表
        """
        regions = []
        n = len(close)
        
        if n < window:
            return regions
        
        # 滑动窗口检测
        for i in range(window - 1, n):
            window_start = i - window + 1
            window_end = i
            
            # 提取窗口数据
            window_close = close[window_start:window_end + 1]
            window_high = high[window_start:window_end + 1]
            window_low = low[window_start:window_end + 1]
            window_dates = dates[window_start:window_end + 1]
            
            # 检查是否符合底部抬升条件
            if self._is_simple_lifting_pattern(window_close, window_high, window_low, max_range):
                # 分为4个子区间，找每个子区间的最小值
                sub_window_size = window // 4
                sub_mins = []
                sub_min_indices = []
                
                for j in range(4):
                    sub_start = j * sub_window_size
                    sub_end = sub_start + sub_window_size if j < 3 else window  # 最后一个区间包含剩余的K线
                    sub_window = window_close.iloc[sub_start:sub_end]
                    
                    min_value = sub_window.min()
                    # 获取相对于子窗口的索引，然后转换为相对于整个窗口的索引
                    relative_min_idx = sub_window.idxmin() - sub_window.index[0]
                    absolute_min_idx = sub_start + relative_min_idx
                    
                    sub_mins.append(min_value)
                    sub_min_indices.append(absolute_min_idx)
                
                # 创建区域记录
                region = {
                    'window_start': window_start,
                    'window_end': window_end,
                    'start_date': self._format_date(window_dates.iloc[0]),
                    'end_date': self._format_date(window_dates.iloc[-1]),
                    'duration_days': window,
                    'indices': [window_start + idx for idx in sub_min_indices],
                    'minima_prices': sub_mins,
                    'minima_dates': [self._format_date(window_dates.iloc[idx]) for idx in sub_min_indices],
                    'minima_count': len(sub_mins),
                    'window_gain': ((window_close.iloc[-1] - window_close.iloc[0]) / window_close.iloc[0]) * 100
                }
                regions.append(region)
        
        return regions
    
    def _is_simple_lifting_pattern(self, window_close: pd.Series, window_high: pd.Series, window_low: pd.Series, max_range: float) -> bool:
        """
        检查窗口是否符合简化的底部抬升模式
        
        Args:
            window_close: 窗口内收盘价序列
            window_high: 窗口内最高价序列
            window_low: 窗口内最低价序列
            max_range: 最大波动范围
            
        Returns:
            bool: 是否符合抬升模式
        """
        window_size = len(window_close)
        if window_size < 4:
            return False
        
        start_price = window_close.iloc[0]
        end_price = window_close.iloc[-1]
        window_min_low = window_low.min()  # 窗口内最低的低价
        window_max_high = window_high.max()  # 窗口内最高的高价
        
        # 1. 整体上涨趋势：当前收盘价高于窗口起始收盘价，涨幅>0且≤10%
        trend_gain = (end_price - start_price) / start_price
        if not (0 < trend_gain <= 0.1):
            return False
        
        # 2. 窗口内价格波动比例使用最高价和最低价：(max_high - min_low) / min_low ≤ 10%
        range_pct = (window_max_high - window_min_low) / window_min_low
        if range_pct > max_range:
            return False
        
        # 3. 分为4个子区间，检查子区间最低价递增
        sub_window_size = window_size // 4
        sub_mins = []
        
        for j in range(4):
            sub_start = j * sub_window_size
            sub_end = sub_start + sub_window_size if j < 3 else window_size  # 最后一个区间包含剩余的K线
            sub_window = window_close.iloc[sub_start:sub_end]
            sub_mins.append(sub_window.min())
        
        # 检查子区间最低价递增
        for j in range(1, 4):
            if sub_mins[j] <= sub_mins[j - 1]:
                return False
        
        return True
    
    def _format_date(self, date_value) -> str:
        """
        格式化日期为字符串
        
        Args:
            date_value: 日期值（可能是字符串、datetime对象或其他格式）
            
        Returns:
            str: 格式化后的日期字符串 (YYYY-MM-DD)
        """
        try:
            if isinstance(date_value, str):
                # 如果已经是字符串，尝试解析后重新格式化
                if len(date_value) == 10 and date_value.count('-') == 2:
                    return date_value  # 已经是 YYYY-MM-DD 格式
                else:
                    # 尝试解析其他格式的字符串
                    parsed_date = pd.to_datetime(date_value)
                    return parsed_date.strftime('%Y-%m-%d')
            elif hasattr(date_value, 'strftime'):
                # datetime 对象
                return date_value.strftime('%Y-%m-%d')
            else:
                # 其他类型，尝试转换为 datetime
                parsed_date = pd.to_datetime(date_value)
                return parsed_date.strftime('%Y-%m-%d')
        except Exception as e:
            # 如果所有方法都失败，返回字符串表示
            return str(date_value)
    
    def _filter_minima_by_gap(self, minima_indices: List[int], min_gap: int) -> List[int]:
        """
        根据最小间隔过滤局部最小值
        
        Args:
            minima_indices: 局部最小值索引列表
            min_gap: 最小间隔
            
        Returns:
            List[int]: 过滤后的最小值索引列表
        """
        if not minima_indices:
            return []
        
        filtered = [minima_indices[0]]
        
        for idx in minima_indices[1:]:
            if idx - filtered[-1] >= min_gap:
                filtered.append(idx)
        
        return filtered
    
    def _merge_overlapping_regions(self, regions: List[Dict]) -> List[Dict]:
        """
        合并重叠的抬升区域
        
        Args:
            regions: 抬升区域列表
            
        Returns:
            List[Dict]: 合并后的区域列表
        """
        if not regions:
            return []
        
        regions = sorted(regions, key=lambda x: x['window_start'])
        merged = [regions[0]]
        
        for cur in regions[1:]:
            prev = merged[-1]
            if cur['window_start'] <= prev['window_end']:
                prev['window_end'] = max(prev['window_end'], cur['window_end'])
                prev['indices'] = sorted(set(prev['indices'] + cur['indices']))
                prev['minima_prices'] = [prev['minima_prices'][0]] + [prev['minima_prices'][-1]]
                prev['minima_dates'] = [prev['minima_dates'][0]] + [prev['minima_dates'][-1]]
                prev['start_date'] = min(prev['start_date'], cur['start_date'])
                prev['end_date'] = max(prev['end_date'], cur['end_date'])
            else:
                merged.append(cur)
        
        return merged
    
    def _calculate_statistics(self, regions: List[Dict], close: pd.Series, dates: pd.Series) -> Dict[str, Any]:
        """
        计算统计信息
        
        Args:
            regions: 抬升区域列表
            close: 收盘价序列
            dates: 日期序列
            
        Returns:
            Dict[str, Any]: 统计信息
        """
        if not regions:
            return {
                'total_regions': 0,
                'avg_duration': 0,
                'avg_gain': 0,
                'success_rate': 0
            }
        
        total_regions = len(regions)
        durations = []
        gains = []
        
        for region in regions:
            # 计算持续时间（天数）
            start_date = pd.to_datetime(region['start_date'])
            end_date = pd.to_datetime(region['end_date'])
            duration = (end_date - start_date).days
            durations.append(duration)
            
            # 计算涨幅
            gain = region.get('window_gain', 0)
            gains.append(gain)
        
        avg_duration = np.mean(durations) if durations else 0
        avg_gain = np.mean(gains) if gains else 0
        success_rate = len([g for g in gains if g > 0]) / len(gains) if gains else 0
        
        return {
            'total_regions': total_regions,
            'avg_duration': round(avg_duration, 2),
            'avg_gain': round(avg_gain, 2),
            'success_rate': round(success_rate * 100, 2),
            'max_gain': round(max(gains) if gains else 0, 2),
            'min_gain': round(min(gains) if gains else 0, 2)
        }


if __name__ == '__main__':
    # 示例：使用新的LiftingSequenceIndicator类
    symbol = '002230'
    market = 'cn'
    
    # 创建指标实例
    indicator = LiftingSequenceIndicator()
    
    try:
        # 分析股票
        result = indicator.analyze_stock(
            symbol=symbol,
            market=market,
            start_date='2024-01-01',
            end_date='2025-07-31',
            min_points=3,
            window=48,
            min_gap=2,
            max_range=0.1,
        )
        
        # 显示结果
        stock_display = indicator.get_stock_display_name(symbol, market)
        print(f"\n分析股票: {stock_display}")
        print(f"指标名称: {indicator.name}")
        print(f"分析时间: {result['analysis_time']}")
        print(f"数据范围: {result['data_range']['start_date']} 至 {result['data_range']['end_date']}")
        print(f"数据条数: {result['data_range']['total_records']}")
        
        regions = result['regions']
        statistics = result['statistics']
        
        print(f"\n找到 {len(regions)} 个抬升区域")
        print(f"统计信息:")
        print(f"  平均持续时间: {statistics['avg_duration']} 天")
        print(f"  平均涨幅: {statistics['avg_gain']}%")
        print(f"  成功率: {statistics['success_rate']}%")
        if len(regions) > 0:
            print(f"  最大涨幅: {statistics['max_gain']}%")
            print(f"  最小涨幅: {statistics['min_gain']}%")
        
        if regions:
            print(f"\n第一个区域详情:")
            first_region = regions[0]
            print(f"  时间范围: {first_region['start_date']} 至 {first_region['end_date']}")
            print(f"  窗口涨幅: {first_region['window_gain']:.2f}%")
            print(f"  抬升点数: {len(first_region['minima_prices'])}")
            
            if len(regions) > 1:
                print(f"\n最后一个区域详情:")
                last_region = regions[-1]
                print(f"  时间范围: {last_region['start_date']} 至 {last_region['end_date']}")
                print(f"  窗口涨幅: {last_region['window_gain']:.2f}%")
                print(f"  抬升点数: {len(last_region['minima_prices'])}")
        else:
            print("\n在指定时间范围内未找到符合条件的抬升区域")
            
    except Exception as e:
        print(f"\n分析失败: {str(e)}")

# 迪玛克序列TD9指标
import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional
from datetime import datetime
import sys
import os

# 处理相对导入和直接运行的兼容性
try:
    from .base_indicator import BaseIndicator
    from core.exceptions import StockAnalysisException
except ImportError:
    # 直接运行时使用绝对路径导入
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from indicators.base_indicator import BaseIndicator
    from core.exceptions import StockAnalysisException


class TD9Indicator(BaseIndicator):
    """迪玛克序列TD9指标（神奇九转）
    
    迪玛克序列是一种技术分析工具，用于识别潜在的价格转折点。
    TD9计数器寻找连续9个收盘价高于（或低于）4个周期前的收盘价的情况。
    """
    
    def __init__(self):
        super().__init__(
            name="迪玛克序列TD9",
            description="识别连续9个周期的价格趋势，用于发现潜在的转折点"
        )
    
    def validate_data(self, data: pd.DataFrame) -> bool:
        """
        验证输入数据格式
        
        Args:
            data: 股票数据DataFrame
            
        Returns:
            bool: 数据是否有效
        """
        required_columns = ['close']
        if not all(col in data.columns for col in required_columns):
            return False
        
        # 至少需要13个数据点（4个偏移 + 9个计数）
        if len(data) < 13:
            return False
            
        return True
    
    def calculate(self, data: pd.DataFrame, 
                 timeframes: List[str] = ['daily', 'weekly', 'monthly'],
                 offset: int = 4,
                 count_target: int = 9,
                 signal_types: List[str] = None,
                 days_back: int = None) -> Dict[str, Any]:
        """
        计算TD9序列信号
        
        Args:
            data: 股票数据DataFrame，包含date, close等列
            timeframes: 时间周期列表 ['daily', 'weekly', 'monthly']
            offset: 比较偏移量，默认4
            count_target: 目标计数，默认9
            signal_types: 信号类型列表，默认为['buy', 'sell']
            days_back: 只返回最近N天的信号，默认为None（返回所有信号）
            
        Returns:
            Dict[str, Any]: 计算结果
        """
        try:
            # 设置默认值
            if signal_types is None:
                signal_types = ['buy', 'sell']
                
            results = {}
            
            # 获取日期数据
            if 'date' in data.columns:
                dates = pd.Series(data['date']).reset_index(drop=True)
            else:
                dates = pd.Series(data.index).reset_index(drop=True)
            
            close = pd.Series(data['close']).reset_index(drop=True)
            
            # 为每个时间周期计算TD9
            for timeframe in timeframes:
                if timeframe == 'daily':
                    # 日线数据直接使用
                    tf_data = data.copy()
                    tf_close = close
                    tf_dates = dates
                elif timeframe == 'weekly':
                    # 转换为周线数据
                    tf_data, tf_close, tf_dates = self._convert_to_weekly(data, close, dates)
                elif timeframe == 'monthly':
                    # 转换为月线数据
                    tf_data, tf_close, tf_dates = self._convert_to_monthly(data, close, dates)
                else:
                    continue
                
                # 计算TD9信号
                td9_signals = self._calculate_td9_signals(
                    tf_close, tf_dates, offset, count_target
                )
                
                # 如果指定了days_back，过滤最近N天的信号
                if days_back is not None:
                    end_date = self._get_date_range(data, 'max')
                    if end_date:
                        end_date_dt = pd.to_datetime(end_date)
                        start_date_dt = end_date_dt - pd.Timedelta(days=days_back)
                        start_date = start_date_dt.strftime('%Y-%m-%d')
                        
                        # 过滤买入信号
                        if 'buy' in signal_types:
                            td9_signals['buy_signals'] = [
                                signal for signal in td9_signals['buy_signals']
                                if pd.to_datetime(signal['date']) >= start_date_dt
                            ]
                            td9_signals['total_buy_signals'] = len(td9_signals['buy_signals'])
                            td9_signals['buy_dates'] = [signal['date'] for signal in td9_signals['buy_signals']]
                        
                        # 过滤卖出信号
                        if 'sell' in signal_types:
                            td9_signals['sell_signals'] = [
                                signal for signal in td9_signals['sell_signals']
                                if pd.to_datetime(signal['date']) >= start_date_dt
                            ]
                            td9_signals['total_sell_signals'] = len(td9_signals['sell_signals'])
                            td9_signals['sell_dates'] = [signal['date'] for signal in td9_signals['sell_signals']]
                
                # 根据signal_types过滤信号类型
                if 'buy' not in signal_types:
                    td9_signals['buy_signals'] = []
                    td9_signals['total_buy_signals'] = 0
                    td9_signals['buy_dates'] = []
                
                if 'sell' not in signal_types:
                    td9_signals['sell_signals'] = []
                    td9_signals['total_sell_signals'] = 0
                    td9_signals['sell_dates'] = []
                
                results[timeframe] = td9_signals
            
            return {
                'signals': results,
                'parameters': {
                    'timeframes': timeframes,
                    'offset': offset,
                    'count_target': count_target,
                    'signal_types': signal_types,
                    'days_back': days_back
                }
            }
            
        except Exception as e:
            self.logger.error(f"计算TD9序列失败: {str(e)}")
            raise StockAnalysisException(f"计算TD9序列失败: {str(e)}")
    
    def analyze_stock(self, symbol: str, market: str = 'cn',
                       start_date: Optional[str] = None,
                       end_date: Optional[str] = None,
                       timeframes: List[str] = ['daily', 'weekly'],
                       offset: int = 4,
                       count_target: int = 9,
                       signal_types: List[str] = None,
                       days_back: int = None,
                       force_update: bool = False,
                       data: pd.DataFrame = None) -> Dict[str, Any]:
        """
        分析指定股票的TD9指标
        
        Args:
            symbol: 股票代码
            market: 市场类型，默认为'cn'
            start_date: 开始日期，默认为None
            end_date: 结束日期，默认为None
            timeframes: 时间周期列表，默认为['daily', 'weekly']
            offset: 比较偏移量，默认4
            count_target: 目标计数，默认9
            signal_types: 信号类型列表，默认为None
            days_back: 只返回最近N天的信号，默认为None
            force_update: 是否强制更新数据，默认为False
            data: 直接传入的股票数据，如果提供则不再获取数据
            
        Returns:
            Dict[str, Any]: 分析结果
        """
        # 获取股票数据
        if data is None:
            data = self.process_data(symbol, market, start_date, end_date, force_update)
        
        # 验证数据
        if not self.validate_data(data):
            raise StockAnalysisException(f"股票数据格式无效: {symbol}")
        
        # 计算指标
        result = self.calculate(
            data=data,
            timeframes=timeframes,
            offset=offset,
            count_target=count_target,
            signal_types=signal_types,
            days_back=days_back
        )
        
        # 添加分析元数据
        result['analysis_time'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # 获取数据范围
        start_date = self._get_date_range(data, 'min')
        end_date = self._get_date_range(data, 'max')
        result['data_range'] = {
            'start_date': start_date,
            'end_date': end_date,
            'total_records': len(data) if data is not None else 0
        }
        
        return result
        """
        计算TD9序列信号
        
        Args:
            data: 股票数据DataFrame，包含date, close等列
            timeframes: 时间周期列表 ['daily', 'weekly', 'monthly']
            offset: 比较偏移量，默认4
            count_target: 目标计数，默认9
            signal_types: 信号类型列表，默认为['buy', 'sell']
            days_back: 只返回最近N天的信号，默认为None（返回所有信号）
            
        Returns:
            Dict[str, Any]: 计算结果
        """
        try:
            # 设置默认值
            if signal_types is None:
                signal_types = ['buy', 'sell']
                
            results = {}
            
            # 获取日期数据
            if 'date' in data.columns:
                dates = pd.Series(data['date']).reset_index(drop=True)
            else:
                dates = pd.Series(data.index).reset_index(drop=True)
            
            close = pd.Series(data['close']).reset_index(drop=True)
            
            # 为每个时间周期计算TD9
            for timeframe in timeframes:
                if timeframe == 'daily':
                    # 日线数据直接使用
                    tf_data = data.copy()
                    tf_close = close
                    tf_dates = dates
                elif timeframe == 'weekly':
                    # 转换为周线数据
                    tf_data, tf_close, tf_dates = self._convert_to_weekly(data, close, dates)
                elif timeframe == 'monthly':
                    # 转换为月线数据
                    tf_data, tf_close, tf_dates = self._convert_to_monthly(data, close, dates)
                else:
                    continue
                
                # 计算TD9信号
                td9_signals = self._calculate_td9_signals(
                    tf_close, tf_dates, offset, count_target
                )
                
                # 如果指定了days_back，过滤最近N天的信号
                if days_back is not None:
                    end_date = self._get_date_range(data, 'max')
                    if end_date:
                        end_date_dt = pd.to_datetime(end_date)
                        start_date_dt = end_date_dt - pd.Timedelta(days=days_back)
                        start_date = start_date_dt.strftime('%Y-%m-%d')
                        
                        # 过滤买入信号
                        if 'buy' in signal_types:
                            td9_signals['buy_signals'] = [
                                signal for signal in td9_signals['buy_signals']
                                if pd.to_datetime(signal['date']) >= start_date_dt
                            ]
                            td9_signals['total_buy_signals'] = len(td9_signals['buy_signals'])
                            td9_signals['buy_dates'] = [signal['date'] for signal in td9_signals['buy_signals']]
                        
                        # 过滤卖出信号
                        if 'sell' in signal_types:
                            td9_signals['sell_signals'] = [
                                signal for signal in td9_signals['sell_signals']
                                if pd.to_datetime(signal['date']) >= start_date_dt
                            ]
                            td9_signals['total_sell_signals'] = len(td9_signals['sell_signals'])
                            td9_signals['sell_dates'] = [signal['date'] for signal in td9_signals['sell_signals']]
                
                # 根据signal_types过滤信号类型
                if 'buy' not in signal_types:
                    td9_signals['buy_signals'] = []
                    td9_signals['total_buy_signals'] = 0
                    td9_signals['buy_dates'] = []
                
                if 'sell' not in signal_types:
                    td9_signals['sell_signals'] = []
                    td9_signals['total_sell_signals'] = 0
                    td9_signals['sell_dates'] = []
                
                results[timeframe] = td9_signals
            
            return {
                'signals': results,
                'parameters': {
                    'timeframes': timeframes,
                    'offset': offset,
                    'count_target': count_target,
                    'signal_types': signal_types,
                    'days_back': days_back
                }
            }
            
        except Exception as e:
            self.logger.error(f"计算TD9序列失败: {str(e)}")
            raise StockAnalysisException(f"计算TD9序列失败: {str(e)}")
    
    def _convert_to_weekly(self, data: pd.DataFrame, close: pd.Series, dates: pd.Series):
        """转换为周线数据"""
        df = data.copy()
        
        # 使用索引作为日期，因为数据的date列可能为空
        df.reset_index(inplace=True)
        if 'date' not in df.columns and 'index' in df.columns:
            df.rename(columns={'index': 'date'}, inplace=True)
        
        df['date'] = pd.to_datetime(df['date'])
        df['week'] = df['date'].dt.to_period('W')
        
        weekly_df = df.groupby('week').agg({
            'date': 'last',
            'close': 'last'
        }).reset_index(drop=True)
        
        return weekly_df, pd.Series(weekly_df['close']), pd.Series(weekly_df['date'])
    
    def _convert_to_monthly(self, data: pd.DataFrame, close: pd.Series, dates: pd.Series):
        """转换为月线数据"""
        df = data.copy()
        
        # 使用索引作为日期，因为数据的date列可能为空
        df.reset_index(inplace=True)
        if 'date' not in df.columns and 'index' in df.columns:
            df.rename(columns={'index': 'date'}, inplace=True)
        
        df['date'] = pd.to_datetime(df['date'])
        df['month'] = df['date'].dt.to_period('M')
        
        monthly_df = df.groupby('month').agg({
            'date': 'last',
            'close': 'last'
        }).reset_index(drop=True)
        
        return monthly_df, pd.Series(monthly_df['close']), pd.Series(monthly_df['date'])
    
    def _calculate_td9_signals(self, close: pd.Series, dates: pd.Series, 
                              offset: int, count_target: int) -> Dict[str, Any]:
        """
        计算TD9信号
        
        Args:
            close: 收盘价序列
            dates: 日期序列
            offset: 比较偏移量
            count_target: 目标计数
            
        Returns:
            Dict[str, Any]: TD9信号结果
        """
        close_list = close.tolist()
        n = len(close_list)
        
        # 存储TD9信号
        td9_buy_signals = []  # TD9买入信号（连续9个下跌）
        td9_sell_signals = []  # TD9卖出信号（连续9个上涨）
        
        # 从第offset+count_target-1个位置开始检查
        for i in range(offset + count_target - 1, n):
            current_date = self._format_date(dates.iloc[i])
            
            # 检查TD9买入信号（连续count_target个收盘价低于offset周期前）
            buy_signal = True
            for j in range(count_target):
                current_close = close_list[i-j]
                compare_close = close_list[i-j-offset]
                if current_close >= compare_close:
                    buy_signal = False
                    break
            
            # 检查TD9卖出信号（连续count_target个收盘价高于offset周期前）
            sell_signal = True
            for j in range(count_target):
                current_close = close_list[i-j]
                compare_close = close_list[i-j-offset]
                if current_close <= compare_close:
                    sell_signal = False
                    break
            
            if buy_signal:
                td9_buy_signals.append({
                    'index': i,
                    'date': current_date,
                    'price': close_list[i],
                    'signal_type': 'buy',
                    'description': f'TD{count_target}买入信号'
                })
            
            if sell_signal:
                td9_sell_signals.append({
                    'index': i,
                    'date': current_date,
                    'price': close_list[i],
                    'signal_type': 'sell',
                    'description': f'TD{count_target}卖出信号'
                })
        
        return {
            'buy_signals': td9_buy_signals,
            'sell_signals': td9_sell_signals,
            'total_buy_signals': len(td9_buy_signals),
            'total_sell_signals': len(td9_sell_signals),
            'buy_dates': [signal['date'] for signal in td9_buy_signals],
            'sell_dates': [signal['date'] for signal in td9_sell_signals]
        }
    
    def _format_date(self, date_value) -> str:
        """
        格式化日期
        
        Args:
            date_value: 日期值
            
        Returns:
            str: 格式化后的日期字符串
        """
        try:
            if hasattr(date_value, 'strftime'):
                return date_value.strftime('%Y-%m-%d')
            else:
                # 尝试转换为datetime
                parsed_date = pd.to_datetime(date_value)
                return parsed_date.strftime('%Y-%m-%d')
        except Exception:
            return str(date_value)


if __name__ == '__main__':
    # 示例：使用新的TD9Indicator类
    import argparse
    
    parser = argparse.ArgumentParser(description='TD9指标分析')
    parser.add_argument('--symbol', default='002230', help='股票代码')
    parser.add_argument('--market', default='cn', help='市场类型')
    parser.add_argument('--start-date', default='2024-01-01', help='开始日期')
    parser.add_argument('--end-date', default='2025-07-31', help='结束日期')
    parser.add_argument('--timeframes', nargs='+', default=['daily', 'weekly'], 
                       help='时间周期')
    parser.add_argument('--force-update', action='store_true', help='强制更新数据')
    
    args = parser.parse_args()
    
    # 创建指标实例
    indicator = TD9Indicator()
    
    try:
        # 分析股票
        result = indicator.analyze_stock(
            symbol=args.symbol,
            market=args.market,
            start_date=args.start_date,
            end_date=args.end_date,
            timeframes=args.timeframes,
            force_update=args.force_update
        )
        
        # 显示结果
        stock_display = indicator.get_stock_display_name(args.symbol, args.market)
        print(f"\n分析股票: {stock_display}")
        print(f"指标名称: {indicator.name}")
        print(f"分析时间: {result['analysis_time']}")
        print(f"数据范围: {result['data_range']['start_date']} 至 {result['data_range']['end_date']}")
        print(f"数据条数: {result['data_range']['total_records']}")
        
        signals = result['signals']
        
        for timeframe, timeframe_signals in signals.items():
            print(f"\n=== {timeframe.upper()}线TD9信号 ===")
            
            buy_signals = timeframe_signals['buy_signals']
            sell_signals = timeframe_signals['sell_signals']
            
            print(f"买入信号数量: {len(buy_signals)}")
            if buy_signals:
                print("买入信号日期:")
                for signal in buy_signals[-5:]:  # 显示最近5个信号
                    print(f"  {signal['date']} - 价格: {signal['price']:.2f}")
            
            print(f"卖出信号数量: {len(sell_signals)}")
            if sell_signals:
                print("卖出信号日期:")
                for signal in sell_signals[-5:]:  # 显示最近5个信号
                    print(f"  {signal['date']} - 价格: {signal['price']:.2f}")
        
    except Exception as e:
        print(f"分析失败: {str(e)}")

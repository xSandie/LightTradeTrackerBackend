"""底部抬升策略回测服务"""

import pandas as pd
from typing import Dict, Any, List, Optional

try:
    from .base_backtest_service import BaseBacktestService
    from indicators.lifting_sequence import LiftingSequenceIndicator
except ImportError:
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

    from services.strategies.base_backtest_service import BaseBacktestService
    from indicators.lifting_sequence import LiftingSequenceIndicator


class LiftingBacktestService(BaseBacktestService):
    """底部抬升策略回测服务"""
    
    def __init__(self):
        super().__init__()
        self.lifting_indicator = LiftingSequenceIndicator()
    
    def run_strategy_backtest(self, symbol: str, market: str,
                             start_date: Optional[str] = None,
                             end_date: Optional[str] = None,
                             initial_capital: float = 100000.0,
                             position_size: float = 0.1,
                             **kwargs) -> Dict[str, Any]:
        """
        运行底部抬升策略回测
        
        Args:
            symbol: 股票代码
            market: 市场代码
            start_date: 开始日期
            end_date: 结束日期
            initial_capital: 初始资金
            position_size: 仓位大小 (0-1)
            **kwargs: 策略参数
                - min_points: 最小点数 (默认3)
                - window: 窗口大小 (默认20)
                - min_gap: 最小间隔 (默认2)
                - max_range: 最大波动范围 (默认0.1)
                - span: 跨度 (默认2)
                - hold_days: 持有天数 (默认10)
            
        Returns:
            Dict[str, Any]: 回测结果
        """
        try:
            # 加载数据
            data = self.load_stock_data(symbol, market, start_date, end_date)
            
            # 生成交易信号
            signals = self.generate_signals(data, **kwargs)
            
            # 执行回测
            hold_days = kwargs.get('hold_days', 10)
            backtest_result = self.execute_backtest_with_signals(
                data=data,
                signals=signals,
                initial_capital=initial_capital,
                position_size=position_size,
                hold_days=hold_days
            )
            
            # 运行底部抬升分析（用于展示）
            lifting_result = self.lifting_indicator.calculate(
                data=data,
                min_points=kwargs.get('min_points', 3),
                window=kwargs.get('window', 20),
                min_gap=kwargs.get('min_gap', 2),
                max_range=kwargs.get('max_range', 0.1),
                span=kwargs.get('span', 2)
            )
            
            # 合并结果
            result = {
                'symbol': symbol,
                'market': market,
                'strategy': 'lifting_sequence',
                'period': {
                    'start_date': data['date'].iloc[0].strftime('%Y-%m-%d'),
                    'end_date': data['date'].iloc[-1].strftime('%Y-%m-%d'),
                    'total_days': len(data)
                },
                'strategy_analysis': lifting_result,
                'backtest_result': backtest_result,
                'parameters': {
                    'min_points': kwargs.get('min_points', 3),
                    'window': kwargs.get('window', 20),
                    'min_gap': kwargs.get('min_gap', 2),
                    'max_range': kwargs.get('max_range', 0.1),
                    'span': kwargs.get('span', 2),
                    'hold_days': hold_days,
                    'initial_capital': initial_capital,
                    'position_size': position_size
                }
            }
            
            return result
            
        except Exception as e:
            self.logger.error(f"底部抬升策略回测执行失败: {e}")
            raise
    
    def generate_signals(self, data: pd.DataFrame, **kwargs) -> List[Dict[str, Any]]:
        """
        基于底部抬升区域生成交易信号
        
        Args:
            data: 股票数据
            **kwargs: 策略参数
            
        Returns:
            List[Dict[str, Any]]: 交易信号列表
        """
        # 运行底部抬升算法
        lifting_result = self.lifting_indicator.calculate(
            data=data,
            min_points=kwargs.get('min_points', 3),
            window=kwargs.get('window', 20),
            min_gap=kwargs.get('min_gap', 2),
            max_range=kwargs.get('max_range', 0.1),
            span=kwargs.get('span', 2)
        )
        
        signals = []
        
        # 为每个抬升区域生成买入信号
        for region in lifting_result['regions']:
            signal = {
                'type': 'buy',
                'buy_date': region['end_date'],  # 在抬升区域结束时买入
                'signal_strength': region['window_gain'],  # 信号强度为窗口涨幅
                'region_info': {
                    'start_date': region['start_date'],
                    'end_date': region['end_date'],
                    'duration_days': region['duration_days'],
                    'window_gain': region['window_gain'],
                    'minima_count': region['minima_count']
                }
            }
            signals.append(signal)
        
        return signals
    
    def get_strategy_name(self) -> str:
        """获取策略名称"""
        return "底部抬升策略"
    
    def get_strategy_description(self) -> str:
        """获取策略描述"""
        return "基于底部抬升模式识别买入时机，在抬升区域结束后买入并持有指定天数"
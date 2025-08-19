"""回测服务基类模块"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
import logging
from abc import ABC, abstractmethod

try:
    from repositories.stock_repository import DailyStockRepository
    from config.database import DatabaseManager
except ImportError:
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

    from repositories.stock_repository import DailyStockRepository
    from config.database import DatabaseManager


class BaseBacktestService(ABC):
    """回测服务类"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
        self.stock_repo = DailyStockRepository(self.db_manager)
        self.logger = logging.getLogger(__name__)
        
    def load_stock_data(self, symbol: str, market: str, 
                       start_date: Optional[str] = None, 
                       end_date: Optional[str] = None) -> pd.DataFrame:
        """
        加载指定股票的日线数据
        
        Args:
            symbol: 股票代码
            market: 市场代码
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)
            
        Returns:
            pd.DataFrame: 股票数据
        """
        try:
            # 获取股票数据
            stock_data = self.stock_repo.get_ohlcv_dataframe(
                symbol=symbol,
                market=market,
                start_date=start_date,
                end_date=end_date
            )
            
            if stock_data.empty:
                raise ValueError(f"未找到股票 {symbol} 的数据")
                
            # 重置索引，将date从索引转为普通列
            stock_data = stock_data.reset_index()
            
            self.logger.info(f"成功加载股票 {symbol} 数据，共 {len(stock_data)} 条记录")
            return stock_data
            
        except Exception as e:
            self.logger.error(f"加载股票数据失败: {e}")
            raise
    
    @abstractmethod
    def run_strategy_backtest(self, symbol: str, market: str,
                             start_date: Optional[str] = None,
                             end_date: Optional[str] = None,
                             initial_capital: float = 100000.0,
                             position_size: float = 0.1,
                             **kwargs) -> Dict[str, Any]:
        """
        运行策略回测（抽象方法，由子类实现具体策略）
        
        Args:
            symbol: 股票代码
            market: 市场代码
            start_date: 开始日期
            end_date: 结束日期
            initial_capital: 初始资金
            position_size: 仓位大小 (0-1)
            **kwargs: 其他策略参数
            
        Returns:
            Dict[str, Any]: 回测结果
        """
        pass
    
    @abstractmethod
    def generate_signals(self, data: pd.DataFrame, **kwargs) -> List[Dict[str, Any]]:
        """
        生成交易信号（抽象方法，由子类实现具体策略）
        
        Args:
            data: 股票数据
            **kwargs: 策略参数
            
        Returns:
            List[Dict[str, Any]]: 交易信号列表
        """
        pass
    
    def execute_backtest_with_signals(self, data: pd.DataFrame, signals: List[Dict[str, Any]],
                                     initial_capital: float, position_size: float,
                                     hold_days: int = 10) -> Dict[str, Any]:
        """
        根据交易信号执行回测逻辑
        
        Args:
            data: 股票数据
            signals: 交易信号列表
            initial_capital: 初始资金
            position_size: 仓位大小
            hold_days: 持有天数
            
        Returns:
            Dict[str, Any]: 回测结果
        """
        if not signals:
            return self._create_empty_backtest_result(initial_capital)
        
        # 初始化回测变量
        capital = initial_capital
        positions = []  # 持仓记录
        trades = []     # 交易记录
        equity_curve = []  # 资金曲线
        
        # 创建日期到索引的映射
        date_to_idx = {date.strftime('%Y-%m-%d'): idx for idx, date in enumerate(data['date'])}
        
        # 遍历每个交易信号进行交易
        for signal in signals:
            buy_date = signal.get('buy_date')
            signal_type = signal.get('type', 'buy')
            
            # 找到对应的数据索引
            if buy_date not in date_to_idx:
                continue
                
            buy_idx = date_to_idx[buy_date]
            
            # 执行买入
            if signal_type == 'buy':
                buy_price = data.iloc[buy_idx]['close']
                shares = int((capital * position_size) / buy_price)
                
                if shares > 0:
                    # 计算卖出时间
                    sell_idx = min(buy_idx + hold_days, len(data) - 1)
                    sell_price = data.iloc[sell_idx]['close']
                    
                    # 计算交易结果
                    cost = shares * buy_price
                    revenue = shares * sell_price
                    profit = revenue - cost
                    profit_rate = (profit / cost) * 100
                    
                    # 更新资金
                    capital += profit
                    
                    # 记录交易
                    trade = {
                        'buy_date': data.iloc[buy_idx]['date'].strftime('%Y-%m-%d'),
                        'sell_date': data.iloc[sell_idx]['date'].strftime('%Y-%m-%d'),
                        'buy_price': buy_price,
                        'sell_price': sell_price,
                        'shares': shares,
                        'cost': cost,
                        'revenue': revenue,
                        'profit': profit,
                        'profit_rate': profit_rate,
                        'hold_days': sell_idx - buy_idx,
                        'signal_info': signal
                    }
                    trades.append(trade)
        
        # 计算回测统计
        stats = self._calculate_backtest_stats(trades, initial_capital, capital)
        
        return {
            'trades': trades,
            'statistics': stats,
            'final_capital': capital,
            'total_return': ((capital - initial_capital) / initial_capital) * 100
        }
    
    def _calculate_backtest_stats(self, trades: List[Dict], 
                                 initial_capital: float, final_capital: float) -> Dict[str, Any]:
        """
        计算回测统计指标
        
        Args:
            trades: 交易记录
            initial_capital: 初始资金
            final_capital: 最终资金
            
        Returns:
            Dict[str, Any]: 统计指标
        """
        if not trades:
            return {
                'total_trades': 0,
                'winning_trades': 0,
                'losing_trades': 0,
                'win_rate': 0.0,
                'avg_profit': 0.0,
                'avg_profit_rate': 0.0,
                'max_profit': 0.0,
                'max_loss': 0.0,
                'total_return': 0.0
            }
        
        profits = [trade['profit'] for trade in trades]
        profit_rates = [trade['profit_rate'] for trade in trades]
        
        winning_trades = [p for p in profits if p > 0]
        losing_trades = [p for p in profits if p <= 0]
        
        return {
            'total_trades': len(trades),
            'winning_trades': len(winning_trades),
            'losing_trades': len(losing_trades),
            'win_rate': (len(winning_trades) / len(trades)) * 100 if trades else 0,
            'avg_profit': np.mean(profits),
            'avg_profit_rate': np.mean(profit_rates),
            'max_profit': max(profits) if profits else 0,
            'max_loss': min(profits) if profits else 0,
            'total_return': ((final_capital - initial_capital) / initial_capital) * 100
        }
    
    def _create_empty_backtest_result(self, initial_capital: float) -> Dict[str, Any]:
        """
        创建空的回测结果
        
        Args:
            initial_capital: 初始资金
            
        Returns:
            Dict[str, Any]: 空回测结果
        """
        return {
            'trades': [],
            'statistics': {
                'total_trades': 0,
                'winning_trades': 0,
                'losing_trades': 0,
                'win_rate': 0.0,
                'avg_profit': 0.0,
                'avg_profit_rate': 0.0,
                'max_profit': 0.0,
                'max_loss': 0.0,
                'total_return': 0.0
            },
            'final_capital': initial_capital,
            'total_return': 0.0
        }
    
    def run_multiple_stocks_backtest(self, stocks: List[Tuple[str, str]],
                                   start_date: Optional[str] = None,
                                   end_date: Optional[str] = None,
                                   initial_capital: float = 100000.0,
                                   position_size: float = 0.1) -> Dict[str, Any]:
        """
        运行多只股票的回测
        
        Args:
            stocks: 股票列表 [(symbol, market), ...]
            start_date: 开始日期
            end_date: 结束日期
            initial_capital: 初始资金
            position_size: 仓位大小
            
        Returns:
            Dict[str, Any]: 汇总回测结果
        """
        results = []
        total_trades = 0
        total_winning = 0
        total_profits = []
        
        for symbol, market in stocks:
            try:
                result = self.run_strategy_backtest(
                    symbol=symbol,
                    market=market,
                    start_date=start_date,
                    end_date=end_date,
                    initial_capital=initial_capital,
                    position_size=position_size
                )
                results.append(result)
                
                # 累计统计
                stats = result['backtest_result']['statistics']
                total_trades += stats['total_trades']
                total_winning += stats['winning_trades']
                
                for trade in result['backtest_result']['trades']:
                    total_profits.append(trade['profit'])
                    
            except Exception as e:
                self.logger.error(f"股票 {symbol} 回测失败: {e}")
                continue
        
        # 计算汇总统计
        summary_stats = {
            'total_stocks': len(stocks),
            'successful_backtests': len(results),
            'total_trades': total_trades,
            'total_winning_trades': total_winning,
            'overall_win_rate': (total_winning / total_trades * 100) if total_trades > 0 else 0,
            'avg_profit_per_trade': np.mean(total_profits) if total_profits else 0,
            'total_profit': sum(total_profits) if total_profits else 0
        }
        
        return {
            'individual_results': results,
            'summary_statistics': summary_stats
        }
    
    def print_backtest_result(self, result: Dict[str, Any]) -> None:
        """
        打印回测结果
        
        Args:
            result: 回测结果
        """
        print("\n" + "="*60)
        print(f"回测结果 - {result['symbol']} ({result['market']})")
        print("="*60)
        
        # 基本信息
        period = result['period']
        print(f"回测期间: {period['start_date']} ~ {period['end_date']} ({period['total_days']} 天)")
        
        # 策略分析
        strategy_analysis = result.get('strategy_analysis', {})
        print(f"\n策略分析:")
        print(f"  发现策略区域: {len(strategy_analysis.get('regions', []))} 个")
        if strategy_analysis.get('statistics', {}).get('total_regions', 0) > 0:
            stats = strategy_analysis['statistics']
            print(f"  平均持续时间: {stats['avg_duration']:.1f} 天")
            print(f"  平均涨幅: {stats['avg_gain']:.2f}%")
            print(f"  成功率: {stats['success_rate']:.1f}%")
        
        # 回测结果
        backtest = result['backtest_result']
        stats = backtest['statistics']
        print(f"\n交易统计:")
        print(f"  总交易次数: {stats['total_trades']}")
        print(f"  盈利交易: {stats['winning_trades']}")
        print(f"  亏损交易: {stats['losing_trades']}")
        print(f"  胜率: {stats['win_rate']:.1f}%")
        print(f"  平均收益: {stats['avg_profit']:.2f} 元")
        print(f"  平均收益率: {stats['avg_profit_rate']:.2f}%")
        print(f"  最大盈利: {stats['max_profit']:.2f} 元")
        print(f"  最大亏损: {stats['max_loss']:.2f} 元")
        print(f"  总收益率: {backtest['total_return']:.2f}%")
        print(f"  最终资金: {backtest['final_capital']:.2f} 元")
        
        # 交易明细
        if backtest['trades']:
            print(f"\n交易明细:")
            print("-" * 80)
            print(f"{'买入日期':<12} {'卖出日期':<12} {'买入价':<8} {'卖出价':<8} {'收益率':<8} {'持有天数':<8}")
            print("-" * 80)
            for trade in backtest['trades']:
                print(f"{trade['buy_date']:<12} {trade['sell_date']:<12} "
                      f"{trade['buy_price']:<8.2f} {trade['sell_price']:<8.2f} "
                      f"{trade['profit_rate']:<8.2f}% {trade['hold_days']:<8}")
        
        print("\n" + "="*60)
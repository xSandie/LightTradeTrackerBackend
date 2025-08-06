"""策略服务模块"""

from .base_backtest_service import BaseBacktestService
from .lifting_backtest_service import LiftingBacktestService

# 为了向后兼容，保留原有的 BacktestService 别名
BacktestService = LiftingBacktestService

__all__ = ['BaseBacktestService', 'LiftingBacktestService', 'BacktestService']
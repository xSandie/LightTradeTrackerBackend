# -*- coding: utf-8 -*-
"""
初始化模块

提供股票数据初始化相关功能
"""

try:
    from .watchlist_initializer import (
        init_watchlist_data,
        batch_update_watchlist_data
    )
    _watchlist_available = True
except ImportError:
    _watchlist_available = False

try:
    from .init_a_stock_market import AStockMarketInitializer
    _a_stock_available = True
except ImportError:
    _a_stock_available = False

__all__ = []

if _watchlist_available:
    __all__.extend([
        'init_watchlist_data',
        'batch_update_watchlist_data'
    ])

if _a_stock_available:
    __all__.extend([
        'AStockMarketInitializer'
    ])
# -*- coding: utf-8 -*-
"""
初始化模块

提供股票数据初始化相关功能
"""

from .watchlist_initializer import (
    init_watchlist_data,
    batch_update_watchlist_data
)

__all__ = [
    'init_watchlist_data',
    'batch_update_watchlist_data'
]
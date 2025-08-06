"""技术指标模块

本模块包含各种技术分析指标的实现。
所有指标都继承自BaseIndicator基类，提供统一的接口和行为。
"""

from .base_indicator import BaseIndicator
from .lifting_sequence import LiftingSequenceIndicator

__all__ = [
    'BaseIndicator',
    'LiftingSequenceIndicator', 
    'lifting_zones',
]

__version__ = '1.0.0'
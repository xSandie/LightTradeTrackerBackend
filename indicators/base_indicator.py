# 技术指标基类
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Union
import pandas as pd
import numpy as np
from datetime import datetime
import logging

from utils.data_fetcher import get_stock_data_smart
from utils.stock_info import format_stock_display
from core.exceptions import StockAnalysisException


class BaseIndicator(ABC):
    """技术指标基类
    
    所有技术指标都应该继承此基类，实现统一的接口和行为。
    """
    
    def __init__(self, name: str, description: str = ""):
        """
        初始化指标
        
        Args:
            name: 指标名称
            description: 指标描述
        """
        self.name = name
        self.description = description
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self._data = None
        self._results = None
    
    @abstractmethod
    def calculate(self, data: pd.DataFrame, **kwargs) -> Dict[str, Any]:
        """
        计算指标值
        
        Args:
            data: 股票数据DataFrame，包含date, open, high, low, close, volume列
            **kwargs: 指标特定参数
            
        Returns:
            Dict[str, Any]: 计算结果
        """
        pass
    
    @abstractmethod
    def validate_data(self, data: pd.DataFrame) -> bool:
        """
        验证输入数据格式
        
        Args:
            data: 股票数据DataFrame
            
        Returns:
            bool: 数据是否有效
        """
        return True
    
    def get_stock_data(self, symbol: str, market: str, 
                      start_date: Optional[str] = None, 
                      end_date: Optional[str] = None,
                      force_update: bool = False) -> pd.DataFrame:
        """
        获取股票数据
        
        Args:
            symbol: 股票代码
            market: 市场类型
            start_date: 开始日期
            end_date: 结束日期
            force_update: 是否强制更新数据
            
        Returns:
            pd.DataFrame: 股票数据
        """
        try:
            data = get_stock_data_smart(symbol, market, start_date, end_date, force_update=force_update)
            
            # 统一数据格式：确保date是索引
            if 'date' in data.columns:
                # 如果date是列，转换为索引
                data = data.set_index('date')
            
            # 确保索引是日期类型
            if not isinstance(data.index, pd.DatetimeIndex):
                data.index = pd.to_datetime(data.index)
            
            if not self.validate_data(data):
                raise StockAnalysisException(f"数据验证失败: {symbol} ({market})")
            return data
        except Exception as e:
            self.logger.error(f"获取股票数据失败: {symbol} ({market}), 错误: {str(e)}")
            raise StockAnalysisException(f"获取股票数据失败: {str(e)}")
    
    def analyze_stock(self, symbol: str, market: str = 'cn', 
                     start_date: Optional[str] = None, 
                     end_date: Optional[str] = None, 
                     **kwargs) -> Dict[str, Any]:
        """
        分析指定股票
        
        Args:
            symbol: 股票代码
            market: 市场类型
            start_date: 开始日期
            end_date: 结束日期
            **kwargs: 指标特定参数
            
        Returns:
            Dict[str, Any]: 分析结果
        """
        try:
            # 从 kwargs 中分离 force_update 参数
            force_update = kwargs.pop('force_update', False)
            
            # 获取股票数据
            data = self.get_stock_data(symbol, market, start_date, end_date, force_update=force_update)
            
            # 计算指标
            results = self.calculate(data, **kwargs)
            
            # 添加基础信息
            results.update({
                'symbol': symbol,
                'market': market,
                'indicator_name': self.name,
                'analysis_time': datetime.now().isoformat(),
                'data_range': {
                    'start_date': self._get_date_range(data, 'min') if not data.empty else None,
                    'end_date': self._get_date_range(data, 'max') if not data.empty else None,
                    'total_records': len(data)
                }
            })
            
            self._data = data
            self._results = results
            
            return results
            
        except Exception as e:
            self.logger.error(f"分析股票失败: {symbol} ({market}), 错误: {str(e)}")
            raise StockAnalysisException(f"分析股票失败: {str(e)}")
    
    def _get_date_range(self, data: pd.DataFrame, operation: str) -> str:
        """
        获取数据的日期范围
        
        Args:
            data: 股票数据DataFrame
            operation: 操作类型 ('min' 或 'max')
            
        Returns:
            str: 格式化后的日期字符串
        """
        try:
            if 'date' in data.columns:
                # date 是列的情况
                date_series = data['date']
            else:
                # date 是索引的情况
                date_series = data.index
            
            if operation == 'min':
                date_value = date_series.min()
            else:  # max
                date_value = date_series.max()
            
            # 格式化日期
            if hasattr(date_value, 'strftime'):
                return date_value.strftime('%Y-%m-%d')
            else:
                # 如果不是 datetime 对象，尝试转换
                parsed_date = pd.to_datetime(date_value)
                return parsed_date.strftime('%Y-%m-%d')
        except Exception as e:
            return str(date_value) if 'date_value' in locals() else 'Unknown'
    
    def get_display_name(self, symbol: str, market: str, show_market: bool = False) -> str:
        """
        获取股票显示名称
        
        Args:
            symbol: 股票代码
            market: 市场类型
            show_market: 是否显示市场信息
            
        Returns:
            str: 格式化的显示名称
        """
        return format_stock_display(symbol, market, show_market)
    
    def get_last_data(self) -> Optional[pd.DataFrame]:
        """
        获取最后一次分析的数据
        
        Returns:
            Optional[pd.DataFrame]: 数据或None
        """
        return self._data
    
    def get_last_results(self) -> Optional[Dict[str, Any]]:
        """
        获取最后一次分析的结果
        
        Returns:
            Optional[Dict[str, Any]]: 结果或None
        """
        return self._results
    
    def __str__(self) -> str:
        return f"{self.name}: {self.description}"
    
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}(name='{self.name}')>"
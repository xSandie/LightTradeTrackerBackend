"""数据服务层

提供数据处理、转换和验证等核心数据服务功能。
"""

import pandas as pd
from typing import List
from core.models import DailyStockDataDTO


class DataService:
    """数据服务类
    
    负责处理数据转换、验证和格式化等操作
    """
    
    @staticmethod
    def dataframe_to_stock_dto_list(df: pd.DataFrame, symbol: str, market: str) -> List[DailyStockDataDTO]:
        """将DataFrame转换为DailyStockDataDTO对象列表
        
        Args:
            df: 包含股票数据的DataFrame
            symbol: 股票代码
            market: 市场代码
            
        Returns:
            List[DailyStockDataDTO]: DailyStockDataDTO对象列表
        """
        stock_data_list = []
        
        for _, row in df.iterrows():
            stock_dto = DailyStockDataDTO(
                symbol=symbol,
                market=market,
                date=row['date'].strftime('%Y-%m-%d'),
                open=float(row['open']) if pd.notna(row['open']) else 0.0,
                high=float(row['high']) if pd.notna(row['high']) else 0.0,
                low=float(row['low']) if pd.notna(row['low']) else 0.0,
                close=float(row['close']) if pd.notna(row['close']) else 0.0,
                volume=int(row['volume']) if pd.notna(row['volume']) else 0,
                adj_close=float(row['adj_close']) if pd.notna(row.get('adj_close')) else None,
                turnover=float(row['turnover']) if pd.notna(row.get('turnover')) else None
            )
            stock_data_list.append(stock_dto)
        
        return stock_data_list
    
    @staticmethod
    def validate_stock_data(df: pd.DataFrame) -> bool:
        """验证股票数据DataFrame的格式
        
        Args:
            df: 股票数据DataFrame
            
        Returns:
            bool: 数据格式是否有效
        """
        required_columns = ['date', 'open', 'high', 'low', 'close', 'volume']
        return all(col in df.columns for col in required_columns)
    
    @staticmethod
    def clean_stock_data(df: pd.DataFrame) -> pd.DataFrame:
        """清理股票数据
        
        Args:
            df: 原始股票数据DataFrame
            
        Returns:
            pd.DataFrame: 清理后的数据
        """
        # 移除空值行
        df_cleaned = df.dropna(subset=['date', 'close'])
        
        # 确保日期格式正确
        if 'date' in df_cleaned.columns:
            df_cleaned['date'] = pd.to_datetime(df_cleaned['date'])
        
        # 确保数值列为数值类型
        numeric_columns = ['open', 'high', 'low', 'close', 'volume']
        for col in numeric_columns:
            if col in df_cleaned.columns:
                df_cleaned[col] = pd.to_numeric(df_cleaned[col], errors='coerce')
        
        return df_cleaned
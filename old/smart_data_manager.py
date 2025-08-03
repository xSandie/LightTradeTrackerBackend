"""智能数据管理模块

提供自动判断数据源的智能数据获取功能。
"""

import pandas as pd
from typing import Optional, Tuple

import sys
import os

# 处理相对导入和直接运行的兼容性
try:
    from ..database import init_database, get_local_data, save_to_database, need_update_data
    from .data_fetcher import fetch_stock_data, validate_stock_data
except ImportError:
    # 直接运行时使用绝对路径导入
    sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'database'))
    from db_operations import init_database, get_local_data, save_to_database, need_update_data
    sys.path.append(os.path.dirname(__file__))
    from data_fetcher import fetch_stock_data, validate_stock_data

def get_stock_data_smart(symbol: str, market: str, start_date: Optional[str] = None, 
                        end_date: Optional[str] = None, force_update: bool = False) -> Tuple[pd.DataFrame, str]:
    """智能获取股票数据
    
    自动判断是从本地数据库获取数据还是从API获取数据。
    
    Args:
        symbol: 股票代码
        market: 市场类型 ('us', 'hk', 'cn')
        start_date: 开始日期 (可选，格式: 'YYYY-MM-DD')
        end_date: 结束日期 (可选，格式: 'YYYY-MM-DD')
        force_update: 是否强制从API更新数据
        
    Returns:
        Tuple[pd.DataFrame, str]: (股票数据DataFrame, 数据来源说明)
        
    Raises:
        Exception: 当数据获取失败时
    """
    # 初始化数据库
    init_database()
    
    data_source = ""
    
    try:
        # 检查是否需要从API获取数据
        if force_update or need_update_data(symbol, market, start_date, end_date):
            print(f"正在从API获取 {symbol} ({market}) 的数据...")
            data_source = "API"
            
            # 使用工具函数从API拉取数据
            try:
                df = fetch_stock_data(symbol, market)
                validate_stock_data(df)
                print(f"成功从API获取 {symbol} ({market}) 的数据，共 {len(df)} 条记录")
            except Exception as e:
                print(f"从API获取数据失败: {e}")
                # 如果API失败，尝试从本地数据库获取
                print("尝试从本地数据库获取数据...")
                df = get_local_data(symbol, market, start_date, end_date)
                if df.empty:
                    raise Exception(f"API获取失败且本地无数据: {e}")
                data_source = "本地数据库(API失败后备用)"
                print(f"从本地数据库获取到 {len(df)} 条记录")
            else:
                # API获取成功，保存到数据库
                try:
                    save_to_database(df, symbol, market)
                    print(f"数据已保存到本地数据库")
                except Exception as e:
                    print(f"保存数据到数据库时出错: {e}")
                    # 保存失败不影响返回数据
                
                # 如果指定了日期范围，从完整数据中筛选
                if start_date or end_date:
                    df = get_local_data(symbol, market, start_date, end_date)
        else:
            # 从本地数据库获取数据
            print(f"从本地数据库获取 {symbol} ({market}) 的数据...")
            data_source = "本地数据库"
            df = get_local_data(symbol, market, start_date, end_date)
            
            if df.empty:
                raise Exception(f"本地数据库中没有找到 {symbol} ({market}) 的数据")
            
            print(f"从本地数据库获取到 {len(df)} 条记录")
        
        # 验证最终数据
        if df.empty:
            raise Exception(f"未能获取到 {symbol} ({market}) 的有效数据")
        
        # 确保数据按日期排序
        df = df.sort_values('date').reset_index(drop=True)
        
        return df, data_source
        
    except Exception as e:
        raise Exception(f"获取股票数据失败: {str(e)}")

def get_stock_data_with_info(symbol: str, market: str, start_date: Optional[str] = None, 
                           end_date: Optional[str] = None, force_update: bool = False, 
                           verbose: bool = True) -> pd.DataFrame:
    """获取股票数据并显示详细信息
    
    这是get_stock_data_smart的简化版本，只返回数据DataFrame。
    
    Args:
        symbol: 股票代码
        market: 市场类型 ('us', 'hk', 'cn')
        start_date: 开始日期 (可选，格式: 'YYYY-MM-DD')
        end_date: 结束日期 (可选，格式: 'YYYY-MM-DD')
        force_update: 是否强制从API更新数据
        verbose: 是否显示详细信息
        
    Returns:
        pd.DataFrame: 股票数据
        
    Raises:
        Exception: 当数据获取失败时
    """
    df, data_source = get_stock_data_smart(symbol, market, start_date, end_date, force_update)
    
    if verbose:
        date_range = f"{df['date'].min().strftime('%Y-%m-%d')} 至 {df['date'].max().strftime('%Y-%m-%d')}"
        print(f"数据来源: {data_source}")
        print(f"数据范围: {date_range}")
        print(f"数据条数: {len(df)}")
    
    return df
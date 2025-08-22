"""数据获取工具模块

提供从各种数据源获取股票数据的功能。"""

import akshare as ak
import pandas as pd
import sys
import os

# 添加项目根目录到路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

try:
    from config.database import db_manager
    from repositories.stock_repository import DailyStockRepository
except ImportError:
    # 如果导入失败，设置为None，在函数中处理
    db_manager = None
    DailyStockRepository = None

def fetch_stock_data(symbol, market):
    """从API获取股票数据
    
    Args:
        symbol: 股票代码
        market: 市场类型 ('us', 'hk', 'cn')
        
    Returns:
        pd.DataFrame: 包含股票数据的DataFrame，统一格式包含date和close列
        
    Raises:
        ValueError: 当市场类型未知时
        Exception: 当API调用失败时
    """
    try:
        if market == 'us':
            df = ak.stock_us_daily(symbol=symbol)
            df['date'] = pd.to_datetime(df['date'])
            # 确保包含必要的列
            required_columns = ['date', 'close']
            if 'open' in df.columns:
                required_columns.append('open')
            if 'high' in df.columns:
                required_columns.append('high')
            if 'low' in df.columns:
                required_columns.append('low')
            if 'volume' in df.columns:
                required_columns.append('volume')
            
        elif market == 'hk':
            df = ak.stock_hk_daily(symbol=symbol)
            df['date'] = pd.to_datetime(df['date'])
            required_columns = ['date', 'close']
            if 'open' in df.columns:
                required_columns.append('open')
            if 'high' in df.columns:
                required_columns.append('high')
            if 'low' in df.columns:
                required_columns.append('low')
            if 'volume' in df.columns:
                required_columns.append('volume')
                
        elif market == 'cn':
            df = ak.stock_zh_a_hist(symbol=symbol, period='daily', adjust='qfq')
            
            # 检查返回的数据是否为空
            if df is None or df.empty:
                raise Exception(f"akshare返回空数据，可能股票代码不存在或已退市")
            
            # 检查可能的日期列名
            date_column = None
            possible_date_columns = ['日期', 'date', '时间', 'Date', 'TIME']
            for col in possible_date_columns:
                if col in df.columns:
                    date_column = col
                    break
            
            if date_column is None:
                raise Exception(f"无法找到日期列，可用列: {list(df.columns)}")
            
            df['date'] = pd.to_datetime(df[date_column])
            
            # 重命名中文列名为英文
            column_mapping = {
                '收盘': 'close',
                '开盘': 'open', 
                '最高': 'high',
                '最低': 'low',
                '成交量': 'volume'
            }
            df = df.rename(columns=column_mapping)
            required_columns = ['date', 'close']
            for col in ['open', 'high', 'low', 'volume']:
                if col in df.columns:
                    required_columns.append(col)
                    
        else:
            raise ValueError(f'未知市场类型: {market}，支持的类型: us, hk, cn')
        
        # 只返回需要的列
        df = df[required_columns]
        
        # 确保数据按日期排序
        df = df.sort_values('date').reset_index(drop=True)
        
        return df
        
    except Exception as e:
        error_msg = str(e)
        # 特殊处理常见的网络错误
        if 'SSLError' in error_msg or 'SSL:' in error_msg:
            raise Exception(f"获取{market}市场股票{symbol}数据失败: 网络SSL连接错误，请检查网络连接或稍后重试")
        elif 'ConnectionError' in error_msg or 'timeout' in error_msg.lower():
            raise Exception(f"获取{market}市场股票{symbol}数据失败: 网络连接超时，请检查网络连接")
        elif 'akshare返回空数据' in error_msg:
            raise Exception(f"获取{market}市场股票{symbol}数据失败: {error_msg}")
        else:
            raise Exception(f"获取{market}市场股票{symbol}数据失败: {error_msg}")

def validate_stock_data(df):
    """验证股票数据的完整性
    
    Args:
        df: 股票数据DataFrame
        
    Returns:
        bool: 数据是否有效
        
    Raises:
        ValueError: 当数据无效时
    """
    if df.empty:
        raise ValueError("股票数据为空")
    
    required_columns = ['date', 'close']
    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        raise ValueError(f"缺少必要的列: {missing_columns}")
    
    # 检查是否有空值
    if df['close'].isnull().any():
        raise ValueError("收盘价数据包含空值")
    
    return True


def fetch_stock_data_with_date_range(symbol: str, market: str, start_date: str = None, end_date: str = None) -> pd.DataFrame:
    """从API获取指定日期范围内的股票数据
    
    Args:
        symbol: 股票代码
        market: 市场类型 ('us', 'hk', 'cn')
        start_date: 开始日期 (可选，格式: 'YYYY-MM-DD')
        end_date: 结束日期 (可选，格式: 'YYYY-MM-DD')
        
    Returns:
        pd.DataFrame: 包含股票数据的DataFrame，统一格式包含date和close列
        
    Raises:
        ValueError: 当市场类型未知时
        Exception: 当API调用失败时
    """
    try:
        if market == 'us':
            # 美股数据获取
            df = ak.stock_us_daily(symbol=symbol)
            df['date'] = pd.to_datetime(df['date'])
            # 确保包含必要的列
            required_columns = ['date', 'close']
            for col in ['open', 'high', 'low', 'volume', 'adj_close']:
                if col in df.columns:
                    required_columns.append(col)
            
        elif market == 'hk':
            # 港股数据获取
            df = ak.stock_hk_daily(symbol=symbol)
            df['date'] = pd.to_datetime(df['date'])
            required_columns = ['date', 'close']
            for col in ['open', 'high', 'low', 'volume']:
                if col in df.columns:
                    required_columns.append(col)
                
        elif market == 'cn':
            # A股数据获取，支持日期参数
            kwargs = {'symbol': symbol, 'period': 'daily', 'adjust': 'qfq'}
            if start_date:
                kwargs['start_date'] = start_date.replace('-', '')
            if end_date:
                kwargs['end_date'] = end_date.replace('-', '')
                
            df = ak.stock_zh_a_hist(**kwargs)
            
            # 检查返回的数据是否为空
            if df is None or df.empty:
                raise Exception(f"akshare返回空数据，可能股票代码不存在或已退市")
            
            # 检查可能的日期列名
            date_column = None
            possible_date_columns = ['日期', 'date', '时间', 'Date', 'TIME']
            for col in possible_date_columns:
                if col in df.columns:
                    date_column = col
                    break
            
            if date_column is None:
                raise Exception(f"无法找到日期列，可用列: {list(df.columns)}")
            
            df['date'] = pd.to_datetime(df[date_column])
            
            # 重命名中文列名为英文
            column_mapping = {
                '收盘': 'close',
                '开盘': 'open', 
                '最高': 'high',
                '最低': 'low',
                '成交量': 'volume',
                '换手率': 'turnover'
            }
            df = df.rename(columns=column_mapping)
            required_columns = ['date', 'close']
            for col in ['open', 'high', 'low', 'volume', 'turnover']:
                if col in df.columns:
                    required_columns.append(col)
                    
        else:
            raise ValueError(f'未知市场类型: {market}，支持的类型: us, hk, cn')
        
        # 只返回需要的列
        df = df[required_columns]
        
        # 按日期过滤（对于美股和港股，API不支持日期参数，需要手动过滤）
        if start_date:
            start_dt = pd.to_datetime(start_date)
            df = df[df['date'] >= start_dt]
        if end_date:
            end_dt = pd.to_datetime(end_date)
            df = df[df['date'] <= end_dt]
        
        # 确保数据按日期排序
        df = df.sort_values('date').reset_index(drop=True)
        
        return df
        
    except ValueError as e:
        # ValueError直接抛出，不包装
        raise e
    except Exception as e:
        error_msg = str(e)
        # 特殊处理常见的网络错误
        if 'SSLError' in error_msg or 'SSL:' in error_msg:
            raise Exception(f"获取{market}市场股票{symbol}数据失败（{start_date} ~ {end_date}）: 网络SSL连接错误，请检查网络连接或稍后重试")
        elif 'ConnectionError' in error_msg or 'timeout' in error_msg.lower():
            raise Exception(f"获取{market}市场股票{symbol}数据失败（{start_date} ~ {end_date}）: 网络连接超时，请检查网络连接")
        elif 'akshare返回空数据' in error_msg:
            raise Exception(f"获取{market}市场股票{symbol}数据失败（{start_date} ~ {end_date}）: {error_msg}")
        else:
            raise Exception(f"获取{market}市场股票{symbol}数据失败（{start_date} ~ {end_date}）: {error_msg}")


def get_stock_data_smart(symbol: str, market: str, start_date: str = None, end_date: str = None, force_update: bool = False) -> pd.DataFrame:
    """
    智能获取股票数据
    
    自动判断是从本地数据库获取数据还是从API获取数据。
    
    Args:
        symbol: 股票代码
        market: 市场类型 ('us', 'hk', 'cn')
        start_date: 开始日期 (可选，格式: 'YYYY-MM-DD')
        end_date: 结束日期 (可选，格式: 'YYYY-MM-DD')
        force_update: 是否强制从API更新数据
        
    Returns:
        pd.DataFrame: 股票数据
        
    Raises:
        Exception: 当数据获取失败时
    """
    try:
        # 首先尝试从数据库获取数据
        df = pd.DataFrame()
        
        if not force_update and db_manager and DailyStockRepository:
            try:
                stock_repo = DailyStockRepository(db_manager)
                df = stock_repo.get_ohlcv_dataframe(symbol, market, start_date, end_date)
            except Exception as db_error:
                print(f"数据库查询失败: {db_error}")
                df = pd.DataFrame()
        
        if df.empty or force_update:
            print(f"正在从API获取 {symbol} ({market}) 的数据...")
            # 从API获取数据，支持日期范围
            try:
                api_df = fetch_stock_data_with_date_range(symbol, market, start_date, end_date)
                
                if not api_df.empty:
                    # 保存到数据库（这里需要转换为DTO格式）
                    # 暂时直接返回API数据
                    date_info = f"（{start_date} ~ {end_date}）" if start_date or end_date else ""
                    print(f"成功从API获取 {symbol} ({market}) 的数据{date_info}，共 {len(api_df)} 条记录")
                    return api_df
                else:
                    if df.empty:
                        raise Exception(f"API返回空数据且本地无数据")
            except Exception as api_error:
                print(f"API获取失败: {api_error}")
                if df.empty:
                    raise Exception(f"API获取失败且本地无数据: {api_error}")
                print("使用本地数据")
        
        if not df.empty:
            print(f"从数据库获取 {symbol} ({market}) 的数据，共 {len(df)} 条记录")
            return df
        else:
            raise Exception(f"无法获取 {symbol} ({market}) 的数据")
        
    except Exception as e:
        print(f"获取股票数据失败: {str(e)}")
        raise
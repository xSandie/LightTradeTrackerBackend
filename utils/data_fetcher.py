"""数据获取工具模块

提供从各种数据源获取股票数据的功能。
"""

import akshare as ak
import pandas as pd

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
            df['date'] = pd.to_datetime(df['日期'])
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
        raise Exception(f"获取{market}市场股票{symbol}数据失败: {str(e)}")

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
"""数据获取工具模块

提供从各种数据源获取股票数据的功能。"""

import akshare as ak
import yfinance as yf
import pandas as pd
import sys
import os

# 添加项目根目录到路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

try:
    from config.database import db_manager
    from config.settings import settings
    from repositories.stock_repository import DailyStockRepository
    from core.models import AStockMarket
    from sqlalchemy.orm import sessionmaker
    from config.database import engine
    
    # 创建数据库会话
    Session = sessionmaker(bind=engine)
except ImportError as e:
    # 如果导入失败，设置为None，在函数中处理
    db_manager = None
    DailyStockRepository = None
    Session = None
    print(f"Import warning: {e}")

def _get_yfinance_symbol(symbol: str) -> str:
    """获取yfinance格式的股票代码
    
    Args:
        symbol: 原始股票代码
        
    Returns:
        str: yfinance格式的股票代码 (如: 000001.SZ)
    """
    if Session is None:
        # 如果数据库不可用，根据股票代码前缀判断
        if symbol.startswith(('60', '68', '90')):
            return f"{symbol}.SS"  # 上交所
        elif symbol.startswith(('00', '30', '20')):
            return f"{symbol}.SZ"  # 深交所
        elif symbol.startswith(('8', '92')):
            return f"{symbol}.BJ"  # 北交所
        else:
            return f"{symbol}.SS"  # 默认上交所
    
    try:
        # 从数据库查询交易所信息
        session = Session()
        stock_info = session.query(AStockMarket).filter_by(symbol=symbol).first()
        
        if stock_info:
            return stock_info.get_yfinance_symbol()
        else:
            # 如果数据库中没有找到，根据股票代码前缀判断
            if symbol.startswith(('60', '68', '90')):
                return f"{symbol}.SS"  # 上交所
            elif symbol.startswith(('00', '30', '20')):
                return f"{symbol}.SZ"  # 深交所
            elif symbol.startswith(('8', '92')):
                return f"{symbol}.BJ"  # 北交所
            else:
                return f"{symbol}.SS"  # 默认上交所
    except Exception as e:
        print(f"查询股票交易所信息失败: {e}")
        # 出错时根据股票代码前缀判断
        if symbol.startswith(('60', '68', '90')):
            return f"{symbol}.SS"  # 上交所
        elif symbol.startswith(('00', '30', '20')):
            return f"{symbol}.SZ"  # 深交所
        elif symbol.startswith(('8', '92')):
            return f"{symbol}.BJ"  # 北交所
        else:
            return f"{symbol}.SS"  # 默认上交所
    finally:
        if 'session' in locals():
            session.close()

def _process_yfinance_data(df: pd.DataFrame) -> pd.DataFrame:
    """处理yfinance返回的数据格式
    
    Args:
        df: yfinance返回的原始数据
        
    Returns:
        处理后的标准格式数据
    """
    # 重置索引，将日期从索引转为列
    df = df.reset_index()
    
    # yfinance返回的列名映射
    column_mapping = {
        'Date': 'date',
        'Open': 'open',
        'High': 'high',
        'Low': 'low',
        'Close': 'close',
        'Volume': 'volume',
        'Adj Close': 'adj_close'
    }
    df = df.rename(columns=column_mapping)
    
    # 转换日期格式
    df['date'] = pd.to_datetime(df['date'])
    
    # 转换数值类型
    numeric_columns = ['open', 'high', 'low', 'close', 'volume']
    for col in numeric_columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    # 按日期排序
    df = df.sort_values('date')
    
    return df

def _process_akshare_data(df: pd.DataFrame) -> pd.DataFrame:
    """处理akshare返回的数据格式
    
    Args:
        df: akshare返回的原始数据
        
    Returns:
        处理后的标准格式数据
    """
    # akshare返回的列名映射
    column_mapping = {
        '日期': 'date',
        '开盘': 'open',
        '收盘': 'close',
        '最高': 'high',
        '最低': 'low',
        '成交量': 'volume',
        '成交额': 'turnover'
    }
    df = df.rename(columns=column_mapping)
    
    # 转换日期格式
    df['date'] = pd.to_datetime(df['date'])
    
    # 转换数值类型
    numeric_columns = ['open', 'high', 'low', 'close', 'volume']
    for col in numeric_columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    # 按日期排序
    df = df.sort_values('date')
    
    return df

def _fetch_akshare_data(symbol: str, start_date: str = None, end_date: str = None) -> pd.DataFrame:
    """使用akshare获取A股数据
    
    Args:
        symbol: 股票代码
        start_date: 开始日期
        end_date: 结束日期
        
    Returns:
        处理后的股票数据
        
    Raises:
        Exception: 当数据获取失败时
    """
    df = ak.stock_zh_a_hist(symbol=symbol, period="daily", start_date=start_date, end_date=end_date, adjust="qfq")
    
    if df is None or df.empty:
        # 特殊处理北交所股票（8字头和92开头）
        if symbol.startswith('8') or symbol.startswith('92'):
            raise Exception(f"akshare暂不支持该北交所股票的历史数据: {symbol}，建议使用yfinance数据源")
        else:
            raise Exception(f"akshare返回空数据，可能股票代码不存在或已退市: {symbol}")
    
    return _process_akshare_data(df)

def _fetch_yfinance_data(symbol: str, start_date: str = None, end_date: str = None) -> pd.DataFrame:
    """使用yfinance获取A股数据
    
    Args:
        symbol: 股票代码
        start_date: 开始日期
        end_date: 结束日期
        
    Returns:
        处理后的股票数据
        
    Raises:
        Exception: 当数据获取失败时
    """
    yfinance_symbol = _get_yfinance_symbol(symbol)

    yf_end_date = end_date
    if end_date:
        try:
            from datetime import datetime, timedelta
            yf_end_date = (datetime.strptime(end_date, "%Y-%m-%d") + timedelta(days=1)).strftime("%Y-%m-%d")
        except Exception:
            yf_end_date = end_date
    
    # Configure proxy globally for yfinance if available (newer yfinance versions)
    if settings and settings.proxy and (settings.proxy.http_proxy or settings.proxy.https_proxy):
        try:
            # Try new set_config method if available (yfinance >= 0.2.x)
            if hasattr(yf, 'set_config'):
                yf.set_config(proxy=settings.proxy.proxies)
            # For Ticker instantiation, we can still pass it or rely on global/env
        except Exception as e:
            print(f"Warning setting yfinance config: {e}")

    # 创建yfinance Ticker对象
    try:
        # Ticker approach
        # Note: With yf.set_config used above, we should NOT pass proxy to Ticker constructor in newer versions
        ticker = yf.Ticker(yfinance_symbol) 
        
        df = ticker.history(start=start_date, end=yf_end_date, auto_adjust=True, prepost=True)
    except Exception as e:
         # If history fails (e.g. 'Ticker' object has no attribute '_data' bug in some versions),
         # we catch and try download below
         print(f"yfinance history() failed: {e}, trying download()...")
         df = pd.DataFrame()

    # 检查返回的数据是否为空
    if df is None or df.empty:
        # Fallback to yf.download which might handle things differently
        try:
            # yf.download handles multiple tickers but works for one too.
            # It returns a multi-index dataframe usually if multiple, but for one it might be simple.
            df = yf.download(yfinance_symbol, start=start_date, end=yf_end_date, auto_adjust=True, progress=False, proxy=settings.proxy.proxies)
        except Exception as download_error:
            raise Exception(f"yfinance下载失败: {download_error}")

    if df is None or df.empty:
         raise Exception(f"yfinance返回空数据: {yfinance_symbol}")
    
    return _process_yfinance_data(df)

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
            # A股数据获取
            from config.settings import settings
            default_source = settings.data_source.default_source
            fallback_source = settings.data_source.fallback_source
            
            # 定义A股需要的列
            required_columns = ['date', 'close']
            
            # 特殊处理北交所股票：优先使用akshare，因为yfinance可能不支持
            if symbol.startswith('8') or symbol.startswith('92'):
                print(f"检测到北交所股票 {symbol}，优先使用akshare数据源")
                try:
                    df = _fetch_akshare_data(symbol, start_date, end_date)
                except Exception as e:
                    akshare_error = str(e)
                    print(f"akshare获取北交所股票失败: {akshare_error}")
                    # 对于北交所股票，如果akshare失败，直接抛出异常，不尝试yfinance
                    raise Exception(f"北交所股票 {symbol} 数据获取失败: {akshare_error}。注意：yfinance可能不支持北交所股票，建议检查股票代码是否正确或联系数据源提供商")
            else:
                try:
                    if default_source == 'yfinance':
                        df = _fetch_yfinance_data(symbol, start_date, end_date)
                    elif default_source == 'akshare':
                        df = _fetch_akshare_data(symbol, start_date, end_date)
                    else:
                        raise Exception(f"不支持的默认数据源: {default_source}")
                except Exception as primary_error:
                    if fallback_source and fallback_source != default_source:
                        try:
                            if fallback_source == 'yfinance':
                                df = _fetch_yfinance_data(symbol, start_date, end_date)
                            elif fallback_source == 'akshare':
                                df = _fetch_akshare_data(symbol, start_date, end_date)
                            else:
                                raise Exception(f"不支持的备用数据源: {fallback_source}")
                        except Exception as fallback_error:
                            raise Exception(f"主数据源({default_source})和备用数据源({fallback_source})都失败: {primary_error}, {fallback_error}")
                    else:
                        raise primary_error
                    
            # 确保包含必要的列
            if 'open' in df.columns:
                required_columns.append('open')
            if 'high' in df.columns:
                required_columns.append('high')
            if 'low' in df.columns:
                required_columns.append('low')
            if 'volume' in df.columns:
                required_columns.append('volume')
                    
        else:
            raise ValueError(f'未知市场类型: {market}，支持的类型: us, hk, cn')
        
        # 只返回需要的列
        df = df[required_columns]
        
        # 按日期过滤（对于美股和港股，API不支持日期参数，需要手动过滤）
        if start_date:
            start_dt = pd.to_datetime(start_date)
            # 确保时区一致性
            if df['date'].dt.tz is not None:
                start_dt = start_dt.tz_localize(df['date'].dt.tz)
            df = df[df['date'] >= start_dt]
        if end_date:
            end_dt = pd.to_datetime(end_date)
            # 确保时区一致性
            if df['date'].dt.tz is not None:
                end_dt = end_dt.tz_localize(df['date'].dt.tz)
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
        elif 'yfinance返回空数据' in error_msg or 'akshare返回空数据' in error_msg:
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
        
        # 如果本地没有数据且不强制更新，直接返回空DataFrame
        if df.empty and not force_update:
            print(f"本地无数据且未启用数据刷新，跳过 {symbol} ({market})")
            return pd.DataFrame()
        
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

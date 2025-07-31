import akshare as ak
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys
import os

# 处理相对导入和直接运行的兼容性
try:
    from ..database import init_database, get_local_data, save_to_database, need_update_data, clear_cache, get_cache_info
except ImportError:
    # 直接运行时使用绝对路径导入
    sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'database'))
    from db_operations import init_database, get_local_data, save_to_database, need_update_data, clear_cache, get_cache_info

# 获取指定股票，指定日期范围内，价格偏离指定ma均线的正平均值最大值，负平均值最大值，目前偏离值。









def get_deviation_analysis(symbol, market='us', ma_n=20, start_date=None, end_date=None):
    """
    symbol: 股票代码（A股 000001，港股 00700，美股 AAPL/TSLA/BRK.B）
    market: 'us'（美股）,'hk'（港股）,'cn'（A股）
    ma_n: 均线天数（如20）
    start_date, end_date: 日期字符串'2024-01-01'
    """
    # 初始化数据库
    init_database()
    
    # 检查是否需要从API获取数据
    if need_update_data(symbol, market, start_date, end_date):
        print(f"正在从API获取 {symbol} ({market}) 的数据...")
        
        # 从API拉取数据
        if market == 'us':
            df = ak.stock_us_daily(symbol=symbol)
            df['date'] = pd.to_datetime(df['date'])
        elif market == 'hk':
            df = ak.stock_hk_daily(symbol=symbol)
            df['date'] = pd.to_datetime(df['date'])
        elif market == 'cn':
            df = ak.stock_zh_a_hist(symbol=symbol, period='daily', adjust='qfq')
            df['date'] = pd.to_datetime(df['日期'])
            df = df.rename(columns={'收盘': 'close'})
        else:
            raise ValueError('未知市场类型')
        
        # 保存到数据库
        try:
            save_to_database(df, symbol, market)
            print(f"数据已保存到本地数据库，共 {len(df)} 条记录")
        except Exception as e:
            print(f"保存数据到数据库时出错: {e}")
    
    # 从本地数据库获取数据
    print(f"从本地数据库获取 {symbol} ({market}) 的数据...")
    df = get_local_data(symbol, market, start_date, end_date)
    
    if df.empty:
        raise ValueError(f"无法获取 {symbol} ({market}) 的数据")

    # 筛选日期
    if start_date:
        df = df[df['date'] >= pd.to_datetime(start_date)]
    if end_date:
        df = df[df['date'] <= pd.to_datetime(end_date)]
    df = df.sort_values('date').reset_index(drop=True)

    # 计算MA和偏离
    df['ma'] = df['close'].rolling(ma_n).mean()
    df['dev'] = df['close'] - df['ma']

    # 只保留有效偏离
    df = df.dropna(subset=['dev'])

    # 正、负偏离统计
    pos_dev = df[df['dev'] > 0]['dev']
    neg_dev = df[df['dev'] < 0]['dev']
    result = {
        "pos_mean": pos_dev.mean() if not pos_dev.empty else 0,
        "pos_max": pos_dev.max() if not pos_dev.empty else 0,
        "neg_mean": neg_dev.mean() if not neg_dev.empty else 0,
        "neg_min": neg_dev.min() if not neg_dev.empty else 0,
        "latest_dev": df.iloc[-1]['dev'] if not df.empty else 0,
        "latest_date": df.iloc[-1]['date'].strftime('%Y-%m-%d') if not df.empty else None
    }
    return result




if __name__ == "__main__":
    # 示例：获取伯克希尔哈撒韦B股2023年全年，20日均线偏离统计
    print("=== 股票偏离分析示例 ===")
    result = get_deviation_analysis('BRK.B', market='us', ma_n=20, start_date='2023-01-01', end_date='2023-12-31')
    print("\n分析结果:")
    print(result)
    
    print("\n=== 缓存信息 ===")
    get_cache_info()
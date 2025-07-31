import sqlite3
import pandas as pd
import os
from datetime import datetime

# 数据库文件路径
DB_PATH = os.path.join(os.path.dirname(__file__), 'stock_data.db')

def init_database():
    """初始化数据库表"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 创建股票数据表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS stock_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT NOT NULL,
            market TEXT NOT NULL,
            date TEXT NOT NULL,
            close REAL NOT NULL,
            open REAL,
            high REAL,
            low REAL,
            volume INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(symbol, market, date)
        )
    ''')
    
    # 创建索引
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_symbol_market_date ON stock_data(symbol, market, date)')
    
    conn.commit()
    conn.close()

def get_local_data(symbol, market, start_date=None, end_date=None):
    """从本地数据库获取数据"""
    conn = sqlite3.connect(DB_PATH)
    
    query = "SELECT date, close, open, high, low, volume FROM stock_data WHERE symbol = ? AND market = ?"
    params = [symbol, market]
    
    if start_date:
        query += " AND date >= ?"
        params.append(start_date)
    if end_date:
        query += " AND date <= ?"
        params.append(end_date)
    
    query += " ORDER BY date"
    
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    
    if not df.empty:
        df['date'] = pd.to_datetime(df['date'])
    
    return df

def save_to_database(df, symbol, market):
    """保存数据到本地数据库"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 准备数据
    data_to_save = df.copy()
    data_to_save['symbol'] = symbol
    data_to_save['market'] = market
    data_to_save['date'] = data_to_save['date'].dt.strftime('%Y-%m-%d')
    
    # 选择需要的列
    columns = ['symbol', 'market', 'date', 'close']
    if 'open' in data_to_save.columns:
        columns.append('open')
    if 'high' in data_to_save.columns:
        columns.append('high')
    if 'low' in data_to_save.columns:
        columns.append('low')
    if 'volume' in data_to_save.columns:
        columns.append('volume')
    
    data_to_save = data_to_save[columns]
    
    # 使用INSERT OR IGNORE避免重复数据
    placeholders = ', '.join(['?' for _ in columns])
    sql = f"INSERT OR IGNORE INTO stock_data ({', '.join(columns)}) VALUES ({placeholders})"
    
    # 批量插入数据
    cursor.executemany(sql, data_to_save.values.tolist())
    
    conn.commit()
    conn.close()

def need_update_data(symbol, market, start_date=None, end_date=None):
    """检查是否需要更新数据"""
    local_df = get_local_data(symbol, market, start_date, end_date)
    
    if local_df.empty:
        return True
    
    # 检查日期范围是否完整
    if start_date:
        start_dt = pd.to_datetime(start_date)
        if local_df['date'].min() > start_dt:
            return True
    
    if end_date:
        end_dt = pd.to_datetime(end_date)
        if local_df['date'].max() < end_dt:
            return True
    
    # 检查最新数据是否是最近的（如果没有指定end_date）
    if not end_date:
        latest_date = local_df['date'].max()
        today = datetime.now().date()
        # 如果最新数据超过3天，则需要更新
        if (today - latest_date.date()).days > 3:
            return True
    
    return False

def clear_cache(symbol=None, market=None):
    """清除缓存数据"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    if symbol and market:
        cursor.execute("DELETE FROM stock_data WHERE symbol = ? AND market = ?", (symbol, market))
        print(f"已清除 {symbol} ({market}) 的缓存数据")
    else:
        cursor.execute("DELETE FROM stock_data")
        print("已清除所有缓存数据")
    
    conn.commit()
    conn.close()

def get_cache_info():
    """获取缓存信息"""
    if not os.path.exists(DB_PATH):
        print("数据库文件不存在")
        return
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 获取总记录数
    cursor.execute("SELECT COUNT(*) FROM stock_data")
    total_records = cursor.fetchone()[0]
    
    # 获取各股票的记录数
    cursor.execute("""
        SELECT symbol, market, COUNT(*) as count, 
               MIN(date) as start_date, MAX(date) as end_date
        FROM stock_data 
        GROUP BY symbol, market
        ORDER BY symbol, market
    """)
    
    results = cursor.fetchall()
    conn.close()
    
    print(f"数据库总记录数: {total_records}")
    print("\n各股票缓存情况:")
    for symbol, market, count, start_date, end_date in results:
        print(f"  {symbol} ({market}): {count} 条记录, {start_date} 至 {end_date}")
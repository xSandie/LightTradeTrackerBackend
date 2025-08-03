#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票价格偏离均线分析模块

提供股票价格相对于移动平均线的偏离分析功能，包括：
- 正负偏离的统计分析
- 偏离持续时间分析
- 当前偏离状态分析
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys
import os

# 添加项目根目录到路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

from config.database import db_manager
from repositories.stock_repository import DailyStockRepository
from utils.format_utils import round_to_2_decimal
from utils.stock_info import get_stock_name, format_stock_display
from utils.data_fetcher import fetch_stock_data, get_stock_data_smart

# 获取指定股票，指定日期范围内，价格偏离指定ma均线的正平均值最大值，负平均值最大值，目前偏离值。




def get_deviation_analysis(symbol, market='us', ma_n=20, start_date=None, end_date=None):
    """
    分析股票价格相对于移动平均线的偏离情况
    
    Args:
        symbol: 股票代码（A股 000001，港股 00700，美股 AAPL/TSLA/BRK.B）
        market: 'us'（美股）,'hk'（港股）,'cn'（A股）
        ma_n: 均线天数（如20）
        start_date, end_date: 日期字符串'2024-01-01'
    
    Returns:
        dict: 包含偏离分析结果的字典
        {
            "正偏离均线平均值": "正偏离的平均值（即股价高于均线时，平均偏离了多少）",
            "正偏离均线最大值": "正偏离的最大值（即股价高于均线时，最大偏离了多少）",
            "负偏离均线平均值": "负偏离的平均值（即股价低于均线时，平均偏离了多少，通常是负数）",
            "负偏离均线最大值": "负偏离的最小值（即股价低于均线时，最负、最偏离的数值，绝对值最大）",
            "最新偏离值": "最新一个交易日股价相对均线的偏离值",
            "最新日期": "最新交易日的日期"
        }
    """
    # 使用新的数据获取方法
    df = get_stock_data_smart(symbol, market, start_date, end_date)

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
    
    # 计算连续偏离持续时间
    def calculate_duration_stats(df):
        """计算正负偏离的持续时间统计"""
        df = df.copy()
        df['dev_sign'] = np.where(df['dev'] > 0, 1, np.where(df['dev'] < 0, -1, 0))
        
        # 找到连续序列的变化点
        df['group'] = (df['dev_sign'] != df['dev_sign'].shift()).cumsum()
        
        # 统计每个连续序列的长度
        duration_stats = df.groupby(['dev_sign', 'group']).size().reset_index(name='duration')
        
        # 分别统计正偏离和负偏离的持续时间
        pos_durations = duration_stats[duration_stats['dev_sign'] == 1]['duration']
        neg_durations = duration_stats[duration_stats['dev_sign'] == -1]['duration']
        
        return {
            'pos_max_duration': pos_durations.max() if not pos_durations.empty else 0,
            'pos_avg_duration': pos_durations.mean() if not pos_durations.empty else 0,
            'neg_max_duration': neg_durations.max() if not neg_durations.empty else 0,
            'neg_avg_duration': neg_durations.mean() if not neg_durations.empty else 0
        }
    
    duration_stats = calculate_duration_stats(df)
    
    # 计算当前偏离持续天数
    def get_current_deviation_duration(df):
        """计算当前偏离状态的持续天数"""
        if df.empty:
            return 0
        
        # 获取最新的偏离状态
        latest_dev = df.iloc[-1]['dev']
        if latest_dev == 0:
            return 0
        
        # 确定当前偏离方向
        current_sign = 1 if latest_dev > 0 else -1
        
        # 从最后一天开始向前计算连续天数
        duration = 0
        for i in range(len(df) - 1, -1, -1):
            dev_value = df.iloc[i]['dev']
            if (current_sign == 1 and dev_value > 0) or (current_sign == -1 and dev_value < 0):
                duration += 1
            else:
                break
        
        return duration
    
    current_duration = get_current_deviation_duration(df)
    
    result = {
            "正偏离均线平均值": round_to_2_decimal(pos_dev.mean() if not pos_dev.empty else 0),
            "正偏离均线最大值": round_to_2_decimal(pos_dev.max() if not pos_dev.empty else 0),
            "负偏离均线平均值": round_to_2_decimal(neg_dev.mean() if not neg_dev.empty else 0),
            "负偏离均线最大值": round_to_2_decimal(neg_dev.min() if not neg_dev.empty else 0),
            "正偏离最长持续天数": duration_stats['pos_max_duration'],
            "正偏离平均持续天数": round_to_2_decimal(duration_stats['pos_avg_duration']),
            "负偏离最长持续天数": duration_stats['neg_max_duration'],
            "负偏离平均持续天数": round_to_2_decimal(duration_stats['neg_avg_duration']),
            "当前偏离持续天数": current_duration,
            "最新偏离值": round_to_2_decimal(df.iloc[-1]['dev'] if not df.empty else 0),
            f"{ma_n}日均线价格": round_to_2_decimal(df['ma'].iloc[-1]),
            "最新价格": round_to_2_decimal(df['close'].iloc[-1]),
            "最新日期": df.iloc[-1]['date'].strftime('%Y-%m-%d') if not df.empty else None
        }
    return result




if __name__ == "__main__":
    # 示例：获取股票偏离分析，包含持续时间统计
    print("=== 股票偏离分析示例 ===")
    
    # 测试多个股票
    test_stocks = [
        ('600859', 'cn', 120),  # 王府井 - A股
        ('AAPL', 'us', 50),     # 苹果 - 美股
    ]
    
    for symbol, market, ma_n in test_stocks:
        print(f"\n{'='*60}")
        
        # 获取股票名称并格式化显示
        try:
            stock_name = get_stock_name(symbol, market)
            stock_display = f"{symbol} ({stock_name})"
        except:
            stock_display = symbol
        
        print(f"分析股票: {stock_display}")
        print(f"市场: {market.upper()}, 均线: {ma_n}日")
        
        try:
            result = get_deviation_analysis(symbol, market=market, ma_n=ma_n, start_date='2020-01-01')
            print(f"\n{ma_n}日均线 分析结果:")
            for key, value in result.items():
                print(f"{key}: {value}")
        except Exception as e:
            print(f"分析失败: {e}")
    
    print(f"\n{'='*60}")
    print("=== 数据库信息 ===")
    try:
        db_info = db_manager.get_database_info()
        print(f"数据库路径: {db_info.get('database_path', 'N/A')}")
        print(f"数据库大小: {db_info.get('size_mb', 'N/A')} MB")
        print(f"表数量: {db_info.get('table_count', 'N/A')}")
    except Exception as e:
        print(f"获取数据库信息失败: {e}")
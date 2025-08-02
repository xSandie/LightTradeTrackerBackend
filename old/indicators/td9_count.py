import akshare as ak
import pandas as pd
import numpy as np
import sys
import os

# 处理相对导入和直接运行的兼容性
try:
    from ..utils import get_stock_data_with_info
except ImportError:
    # 直接运行时使用绝对路径导入
    sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'utils'))
    from smart_data_manager import get_stock_data_with_info

def td_sequential_signal(close_list, n=9, offset=4):
    """返回所有TD9上涨和TD9下跌信号索引"""
    setup_up, setup_down = [], []
    for i in range(offset + n - 1, len(close_list)):
        up_flag = True
        down_flag = True
        for j in range(n):
            if close_list[i-j] <= close_list[i-j-offset]:
                up_flag = False
            if close_list[i-j] >= close_list[i-j-offset]:
                down_flag = False
        if up_flag:
            setup_up.append(i)
        if down_flag:
            setup_down.append(i)
    return setup_up, setup_down

def get_weekly_td9_stats_td(symbol, market='us', months=[1,3,5], start_date=None, end_date=None):
    # 1. 使用智能数据管理器获取日线数据
    df = get_stock_data_with_info(symbol, market, start_date, end_date)

    # 2. 周线
    df['week'] = df['date'].dt.to_period('W')
    week_df = df.groupby('week').agg({'date':'last', 'close':'last'}).reset_index(drop=True)
    closes = list(week_df['close'])

    # 3. 计算TD9顶底信号
    td9_up_idx, td9_down_idx = td_sequential_signal(closes, n=9, offset=4)
    
    result = {"TD9上涨统计": {}, "TD9下跌统计": {}}

    # 4. TD9上涨信号后的收益
    for label, idx_list in zip(["TD9上涨统计", "TD9下跌统计"], [td9_up_idx, td9_down_idx]):
        for m in months:
            gains, up_count = [], 0
            for idx in idx_list:
                start_date = week_df.iloc[idx]['date']
                end_dt = start_date + pd.DateOffset(months=m)
                after = week_df[(week_df['date'] > start_date) & (week_df['date'] <= end_dt)]
                if after.empty:
                    continue
                max_price = after['close'].max()
                gain = (max_price - week_df.iloc[idx]['close']) / week_df.iloc[idx]['close']
                gains.append(gain)
                if gain > 0:
                    up_count += 1
            if gains:
                result[label][f'{m}个月最大涨幅'] = round(np.max(gains)*100, 2)
                result[label][f'{m}个月平均涨幅'] = round(np.mean(gains)*100, 2)
                result[label][f'{m}个月上涨概率'] = round(up_count/len(gains)*100, 2)
            else:
                result[label][f'{m}个月最大涨幅'] = None
                result[label][f'{m}个月平均涨幅'] = None
                result[label][f'{m}个月上涨概率'] = None
        result[label]['TD9信号次数'] = len(idx_list)
    return result

# 示例
stats = get_weekly_td9_stats_td('BRK.B', market='us', months=[1,3,5], start_date='2019-01-01')
import json
print(json.dumps(stats, ensure_ascii=False, indent=2))

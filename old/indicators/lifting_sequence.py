# 纯K线形态+区间整体上涨的底部抬升识别
import pandas as pd
import numpy as np
import sys
import os

try:
    from ..utils import get_stock_data_with_info, format_stock_display
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'utils'))
    from smart_data_manager import get_stock_data_with_info
    from stock_info import format_stock_display

def find_local_minima(prices, span=2):
    minima = []
    for i in range(span, len(prices)-span):
        if all(prices[i] < prices[i-j] and prices[i] < prices[i+j] for j in range(1, span+1)):
            minima.append(i)
    return minima

def find_bottom_up_zones(prices, dates, min_points=3, window=20, min_gap=2, max_range=0.3, span=2):
    results = []
    n = len(prices)
    prices = pd.Series(prices)
    dates = pd.Series(dates)
    for start in range(0, n - window + 1):
        wnd_prices = prices[start:start+window]
        wnd_dates = dates[start:start+window]
        # 1. 整体振幅控制
        if wnd_prices.max() / wnd_prices.min() - 1 > max_range:
            continue
        # 2. 区间整体为上涨趋势：最后收盘价 > 区间首价（可设置阈值）
        if wnd_prices.iloc[-1] <= wnd_prices.iloc[0]:
            continue
        # 3. 找局部低点
        minima = find_local_minima(wnd_prices.values, span=span)
        for i in range(len(minima) - min_points + 1):
            idx_seq = [minima[i]]
            val_seq = [wnd_prices.iloc[minima[i]]]
            last_idx = minima[i]
            last_val = wnd_prices.iloc[minima[i]]
            for j in range(i+1, len(minima)):
                if minima[j] - last_idx >= min_gap and wnd_prices.iloc[minima[j]] > last_val:
                    idx_seq.append(minima[j])
                    last_idx = minima[j]
                    last_val = wnd_prices.iloc[minima[j]]
                    if len(idx_seq) == min_points:
                        results.append({
                            'start_date': str(wnd_dates.iloc[0]),
                            'end_date': str(wnd_dates.iloc[-1]),
                            'minima_prices': [wnd_prices.iloc[k] for k in idx_seq],
                            'minima_dates': [str(wnd_dates.iloc[k]) for k in idx_seq],
                            'indices': [start + k for k in idx_seq],
                            'window_start': start,
                            'window_end': start+window-1,
                            'window_gain': (wnd_prices.iloc[-1]/wnd_prices.iloc[0]-1)*100
                        })
                        break
    return results

def merge_overlapping_regions(regions):
    if not regions:
        return []
    regions = sorted(regions, key=lambda x: x['window_start'])
    merged = [regions[0]]
    for cur in regions[1:]:
        prev = merged[-1]
        if cur['window_start'] <= prev['window_end']:
            prev['window_end'] = max(prev['window_end'], cur['window_end'])
            prev['indices'] = sorted(set(prev['indices'] + cur['indices']))
            prev['minima_prices'] = [prev['minima_prices'][0]] + [prev['minima_prices'][-1]]
            prev['minima_dates'] = [prev['minima_dates'][0]] + [prev['minima_dates'][-1]]
            prev['start_date'] = min(prev['start_date'], cur['start_date'])
            prev['end_date'] = max(prev['end_date'], cur['end_date'])
        else:
            merged.append(cur)
    return merged

def lifting_zones(symbol, market='cn', min_points=3, window=20, min_gap=2, max_range=0.3, span=2, start_date=None, end_date=None):
    df = get_stock_data_with_info(symbol, market, start_date, end_date)
    close = df['close']
    dates = df['date']
    close = pd.Series(close).reset_index(drop=True)
    dates = pd.Series(dates).reset_index(drop=True)
    regions = find_bottom_up_zones(
        close, 
        dates, 
        min_points=min_points, 
        window=window, 
        min_gap=min_gap, 
        max_range=max_range,
        span=span
    )
    merged = merge_overlapping_regions(regions)
    return merged

if __name__ == '__main__':
    symbol = '600584'
    market = 'cn'
    stock_display = format_stock_display(symbol, market)
    print(f"\n分析股票: {stock_display}")
    regions = lifting_zones(symbol, market, min_points=3, window=30, min_gap=2, max_range=0.3, span=2, start_date='2024-01-01', end_date='2025-07-31')
    print(f"在指定时间范围内找到 {len(regions)} 个抬升区域")
    if regions:
        print("第一个区域:", regions[0])
        print("最后一个区域:", regions[-1])
    else:
        print("在指定时间范围内未找到符合条件的抬升区域")


"""
你是一名pinescript专家，请你写个代码识别并标注图表中的收盘价底部抬升区域：
1. 窗口大小20根K；
2.一个窗口分成4块，每块的最小值是比前面最小值大，或者相等，或者不能低于前面最小值0.5%
3.整个窗口整体必须是上涨趋势，但是上涨幅度不能大于10%
4.识别整个窗口区域的最大值最小值不超过阈值
"""
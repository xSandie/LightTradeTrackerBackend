import pandas as pd
import sys
import os
sys.path.append('ashare/utils')
from smart_data_manager import get_stock_data_with_info
from ashare.indicators.lifting_sequence import find_local_minima

# 获取数据
df = get_stock_data_with_info('000938', 'cn', '2025-06-13', '2025-07-31')
prices = df['close'].values
print(f'数据长度: {len(prices)}个价格点')
print(f'价格范围: {prices[0]:.2f} -> {prices[-1]:.2f}')
print(f'总体趋势: {(prices[-1]/prices[0]-1)*100:.2f}%')

# 调试函数
def debug_find_lifting_sequence(prices, min_points=3, window=20, min_increase=0.0, max_range=0.3, min_span=1):
    results = []
    prices = pd.Series(prices)
    print(f"\n开始调试分析，窗口大小: {window}")
    
    for start in range(len(prices) - window + 1):
        sub = prices[start:start+window]
        window_start_price = sub.iloc[0]
        window_end_price = sub.iloc[-1]
        window_trend = (window_end_price / window_start_price - 1) * 100
        mins = find_local_minima(sub.values, span=min_span)
        
        if len(mins) >= min_points and window_trend > 0:
            print(f'\n窗口{start}: 趋势{window_trend:.2f}%, 低点数{len(mins)}')
            print(f'  低点位置: {mins}')
            print(f'  低点价格: {[sub.iloc[i] for i in mins]}')
            
            # 检查递增序列
            for i in range(len(mins)):
                idxs = [mins[i]]
                last_idx = mins[i]
                last_val = sub.iloc[mins[i]]
                
                for j in range(i+1, len(mins)):
                    if mins[j] > last_idx and sub.iloc[mins[j]] > last_val:
                        idxs.append(mins[j])
                        last_idx = mins[j]
                        last_val = sub.iloc[mins[j]]
                    
                if len(idxs) >= min_points:
                    first_low = sub.iloc[idxs[0]]
                    last_low = sub.iloc[idxs[-1]]
                    low_progression = (last_low / first_low - 1) * 100
                    print(f'  递增序列: 长度{len(idxs)}, 索引{idxs}, 价格{[round(sub.iloc[k],2) for k in idxs]}')
                    print(f'  低点递进: {first_low:.2f} -> {last_low:.2f} = {low_progression:.2f}%')
                    
                    # 检查位置限制
                    if idxs[-1] < window * 0.8:
                        print(f'    位置检查通过: 最后低点在{idxs[-1]}/{window*0.8:.1f}之前')
                        
                        # 检查后续上涨
                        if idxs[-1] < len(sub) - 3:
                            post_low_max = sub.iloc[idxs[-1]:].max()
                            low_to_high_gain = (post_low_max / last_low - 1) * 100
                            print(f'    后续上涨: {last_low:.2f} -> {post_low_max:.2f} = {low_to_high_gain:.2f}%')
                            
                            if window_trend >= 2.0 and low_to_high_gain >= 1.0:
                                print(f'    *** 识别为抬升区域 ***')
                                results.append({
                                    "window": (start, start+window-1),
                                    "dates": (df.iloc[start]['date'], df.iloc[start+window-1]['date']),
                                    "indices": idxs,
                                    "global_indices": [start + k for k in idxs],
                                    "prices": [sub.iloc[k] for k in idxs],
                                    "trend": window_trend,
                                    "progression": low_progression,
                                    "gain": low_to_high_gain
                                })
                            else:
                                print(f'    验证失败: 窗口趋势{window_trend:.2f}%<2.0% 或 后续上涨{low_to_high_gain:.2f}%<1.0%')
                        else:
                            print(f'    后续数据不足')
                    else:
                        print(f'    位置检查失败: 最后低点在{idxs[-1]}>={window*0.8:.1f}')
    
    return results

# 测试不同窗口大小
for window in [15, 20]:
    results = debug_find_lifting_sequence(prices, min_points=3, window=window, min_increase=0.0)
    print(f"\n窗口{window}找到 {len(results)} 个抬升区域")
    
    if results:
        print("\n找到的抬升区域详情:")
        for i, r in enumerate(results):
            print(f"区域{i+1}: 日期{r['dates'][0].strftime('%m-%d')}至{r['dates'][1].strftime('%m-%d')}")
            print(f"  低点: {[df.iloc[idx]['date'].strftime('%m-%d') for idx in r['global_indices']]}")
            print(f"  价格: {[round(p,2) for p in r['prices']]}")
            print(f"  趋势: {r['trend']:.2f}%, 递进: {r['progression']:.2f}%, 后续上涨: {r['gain']:.2f}%")
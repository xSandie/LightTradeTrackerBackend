# 底部抬升区域可交互图表绘制模块
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
import sys
import os
from datetime import datetime

# 处理相对导入
try:
    from ..indicators.lifting_sequence import lifting_zones
    from ..utils import get_stock_data_with_info, format_stock_display
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'indicators'))
    sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'utils'))
    from lifting_sequence import lifting_zones
    from smart_data_manager import get_stock_data_with_info
    from stock_info import format_stock_display

def plot_lifting_zones_interactive(symbol, market='cn', min_points=3, window=20, 
                                 min_gap=2, max_range=0.3, span=2, 
                                 start_date=None, end_date=None, 
                                 show_volume=True, chart_height=1000):
    """
    绘制股票价格走势图并标出底部抬升区域的可交互图表
    
    参数:
    - symbol: 股票代码
    - market: 市场代码 ('cn', 'us', 'hk')
    - min_points: 最少抬升点数
    - window: 分析窗口大小
    - min_gap: 最小间隔
    - max_range: 最大振幅
    - span: 局部低点识别跨度
    - start_date: 开始日期
    - end_date: 结束日期
    - show_volume: 是否显示成交量
    - chart_height: 图表高度
    
    返回:
    - plotly图表对象
    """
    
    # 获取股票数据
    df = get_stock_data_with_info(symbol, market, start_date, end_date)
    stock_display = format_stock_display(symbol, market)
    
    # 获取抬升区域
    regions = lifting_zones(symbol, market, min_points, window, 
                          min_gap, max_range, span, start_date, end_date)
    
    # 创建子图
    if show_volume:
        fig = make_subplots(
            rows=2, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.05,
            subplot_titles=(f'{stock_display} 股价走势与底部抬升区域', '成交量'),
            row_heights=[0.75, 0.25],  # 主图占75%，成交量占25%
            specs=[[{"secondary_y": False}], [{"secondary_y": False}]]
        )
    else:
        fig = go.Figure()
    
    # 绘制K线图
    if 'open' in df.columns and 'high' in df.columns and 'low' in df.columns:
        # 如果有OHLC数据，绘制蜡烛图
        candlestick = go.Candlestick(
            x=df['date'],
            open=df['open'],
            high=df['high'],
            low=df['low'],
            close=df['close'],
            name='K线',
            increasing_line_color='#FF4444',  # 鲜艳的红色
            decreasing_line_color='#00AA00',  # 鲜艳的绿色
            increasing_fillcolor='#FF6666',
            decreasing_fillcolor='#66BB66',
            line=dict(width=1.5)
        )
        if show_volume:
            fig.add_trace(candlestick, row=1, col=1)
        else:
            fig.add_trace(candlestick)
    else:
        # 只有收盘价数据，绘制线图
        price_line = go.Scatter(
            x=df['date'],
            y=df['close'],
            mode='lines',
            name='收盘价',
            line=dict(color='#2E86AB', width=2.5)  # 更粗更鲜艳的蓝色线
        )
        if show_volume:
            fig.add_trace(price_line, row=1, col=1)
        else:
            fig.add_trace(price_line)
    
    # 标记抬升区域 - 使用更鲜艳的颜色
    colors = ['rgba(255,99,132,0.3)', 'rgba(54,162,235,0.3)', 'rgba(255,205,86,0.3)', 
              'rgba(75,192,192,0.3)', 'rgba(153,102,255,0.3)', 'rgba(255,159,64,0.3)',
              'rgba(199,199,199,0.3)', 'rgba(83,102,255,0.3)']
    
    for i, region in enumerate(regions):
        color = colors[i % len(colors)]
        
        # 获取区域的日期范围
        start_date_region = pd.to_datetime(region['start_date'])
        end_date_region = pd.to_datetime(region['end_date'])
        
        # 获取区域内的价格范围
        region_data = df[(df['date'] >= start_date_region) & (df['date'] <= end_date_region)]
        if not region_data.empty:
            y_min = region_data['low'].min() if 'low' in region_data.columns else region_data['close'].min()
            y_max = region_data['high'].max() if 'high' in region_data.columns else region_data['close'].max()
            
            # 添加抬升区域背景
            fig.add_shape(
                type="rect",
                x0=start_date_region,
                y0=y_min * 0.98,
                x1=end_date_region,
                y1=y_max * 1.02,
                fillcolor=color,
                opacity=0.3,
                line=dict(width=0),
                row=1 if show_volume else None,
                col=1 if show_volume else None
            )
            
            # 标记抬升区域标签
            fig.add_annotation(
                x=start_date_region + (end_date_region - start_date_region) / 2,
                y=y_max * 1.01,
                text=f"抬升区域{i+1}<br>增幅: {region.get('window_gain', 0):.1f}%",
                showarrow=True,
                arrowhead=2,
                arrowsize=1,
                arrowwidth=2,
                arrowcolor=color.replace('0.2', '0.8'),
                bgcolor="white",
                bordercolor=color.replace('0.2', '0.8'),
                borderwidth=1,
                font=dict(size=10),
                row=1 if show_volume else None,
                col=1 if show_volume else None
            )
        
        # 标记关键低点
        for j, (date_str, price) in enumerate(zip(region['minima_dates'], region['minima_prices'])):
            date_point = pd.to_datetime(date_str)
            
            # 添加低点标记
            marker_trace = go.Scatter(
                x=[date_point],
                y=[price],
                mode='markers',
                marker=dict(
                    symbol='triangle-up',
                    size=15,  # 增大标记尺寸
                    color='#FF1744',  # 更鲜艳的红色
                    line=dict(width=3, color='#B71C1C')  # 更粗的边框
                ),
                name=f'区域{i+1}-低点{j+1}',
                hovertemplate=f'<b>抬升低点{j+1}</b><br>' +
                             f'日期: {date_str}<br>' +
                             f'价格: {price:.2f}<br>' +
                             '<extra></extra>',
                showlegend=False
            )
            
            if show_volume:
                fig.add_trace(marker_trace, row=1, col=1)
            else:
                fig.add_trace(marker_trace)
    
    # 添加成交量图
    if show_volume and 'volume' in df.columns:
        # 处理开盘价可能为None的情况
        open_prices = df.get('open', df['close'])
        volume_colors = []
        for close, open_price in zip(df['close'], open_prices):
            if open_price is None or pd.isna(open_price):
                # 如果开盘价为空，使用前一日收盘价或当前收盘价
                color = '#FF4444'  # 默认红色
            else:
                color = '#FF4444' if close >= open_price else '#00AA00'
            volume_colors.append(color)
        
        volume_trace = go.Bar(
            x=df['date'],
            y=df['volume'],
            name='成交量',
            marker_color=volume_colors,
            opacity=0.8,  # 增加透明度
            marker_line=dict(width=0)  # 去掉边框
        )
        fig.add_trace(volume_trace, row=2, col=1)
    
    # 更新布局
    title = f'{stock_display} 底部抬升区域分析图'
    if regions:
        title += f' (发现 {len(regions)} 个抬升区域)'
    else:
        title += ' (未发现抬升区域)'
    
    fig.update_layout(
        title=dict(
            text=title,
            x=0.5,
            font=dict(size=20, color='#1f2937', family='Arial Black')  # 更大更醒目的标题
        ),
        height=chart_height,
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(size=12)
        ),
        hovermode='x unified',
        template='plotly_white',
        plot_bgcolor='white',
        paper_bgcolor='#f8fafc',  # 浅灰色背景
        margin=dict(l=60, r=60, t=80, b=60),  # 增加边距
        font=dict(family='Arial', size=12, color='#374151')  # 统一字体
    )
    
    # 更新x轴
    fig.update_xaxes(
        title_text="日期",
        rangeslider_visible=False,
        row=2 if show_volume else 1,
        col=1,
        gridcolor='#e5e7eb',
        gridwidth=1,
        showgrid=True,
        title_font=dict(size=14, color='#374151')
    )
    
    # 更新y轴
    fig.update_yaxes(
        title_text="价格 (元)",
        row=1,
        col=1,
        gridcolor='#e5e7eb',
        gridwidth=1,
        showgrid=True,
        title_font=dict(size=14, color='#374151'),
        tickformat='.2f'  # 价格显示两位小数
    )
    
    if show_volume:
        fig.update_yaxes(
            title_text="成交量",
            row=2,
            col=1,
            gridcolor='#e5e7eb',
            gridwidth=1,
            showgrid=True,
            title_font=dict(size=14, color='#374151')
        )
    
    return fig

def save_chart_html(fig, filename=None, auto_open=True):
    """
    保存图表为HTML文件
    
    参数:
    - fig: plotly图表对象
    - filename: 保存的文件名，如果为None则自动生成
    - auto_open: 是否自动打开浏览器
    
    返回:
    - 保存的文件路径
    """
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"lifting_zones_chart_{timestamp}.html"
    
    # 确保文件名以.html结尾
    if not filename.endswith('.html'):
        filename += '.html'
    
    # 保存到当前目录
    filepath = os.path.join(os.getcwd(), filename)
    fig.write_html(filepath, auto_open=auto_open)
    
    print(f"图表已保存到: {filepath}")
    return filepath

def show_chart_in_browser(fig):
    """
    在浏览器中显示图表
    
    参数:
    - fig: plotly图表对象
    """
    fig.show()

# 示例使用函数
def demo_chart(symbol='300010', market='cn'):
    """
    演示图表功能
    
    参数:
    - symbol: 股票代码
    - market: 市场代码
    """
    print(f"正在生成 {symbol} 的底部抬升区域分析图...")
    
    # 生成图表
    fig = plot_lifting_zones_interactive(
        symbol=symbol,
        market=market,
        min_points=3,
        window=30,
        min_gap=2,
        max_range=0.3,
        span=2,
        start_date='2020-01-01',
        end_date='2025-07-30',
        show_volume=True,
        chart_height=800
    )
    
    # 保存并显示图表
    save_chart_html(fig, f"{symbol}_lifting_zones.html", auto_open=True)
    
    return fig

if __name__ == '__main__':
    # 运行演示
    demo_chart("002241")
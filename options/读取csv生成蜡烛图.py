import pandas as pd
import plotly.graph_objects as go

filename = "O:TSLA241101P00240000_20241123145624.csv"
# 读取 CSV 文件
df = pd.read_csv(filename)

# 将 'timestamp' 列转换为 datetime 类型
df['timestamp'] = pd.to_datetime(df['timestamp'])

# 创建蜡烛图
fig = go.Figure(data=[go.Candlestick(x=df['timestamp'],
                                     open=df['open'],
                                     high=df['high'],
                                     low=df['low'],
                                     close=df['close'],
                                     increasing_line_color='red',  # 上涨使用红色
                                     decreasing_line_color='green'  # 下跌使用绿色
                                     )])

# 添加标题和轴标签
fig.update_layout(title=filename,
                  xaxis_title='日期',
                  yaxis_title='价格',
                  xaxis_rangeslider_visible=False)

# 显示图表
fig.show()

# 将图表保存为 HTML 文件
fig.write_html(f'{filename}.html')

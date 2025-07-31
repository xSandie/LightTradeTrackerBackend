import requests
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime

# 配置您的 API 密钥
API_KEY = 'iuXcS7y3qNZFzviqVJOpjPgAr0MllRsA'  # 请将 'YOUR_API_KEY' 替换为您的实际 Polygon.io API 密钥

def fetch_option_data(ticker, start_date, end_date, timespan, multiplier):
    """
    从 Polygon.io 获取期权数据。

    :param ticker: 期权合约代码，例如 'O:TSLA230113C00015000'
    :param start_date: 开始日期，格式为 'YYYY-MM-DD'
    :param end_date: 结束日期，格式为 'YYYY-MM-DD'
    :param timespan: 时间跨度，例如 'minute', 'hour', 'day'
    :param multiplier: 时间跨度的倍数，例如 1, 5, 15
    :return: 包含期权数据的 DataFrame
    """
    url = f'https://api.polygon.io/v2/aggs/ticker/{ticker}/range/{multiplier}/{timespan}/{start_date}/{end_date}'
    params = {
        'apiKey': API_KEY,
        'adjusted': 'true',
        'sort': 'asc',
        'limit': 50000
    }
    response = requests.get(url, params=params)
    data = response.json()

    if data.get('status') != 'OK':
        raise Exception(f"Error fetching data: {data.get('error')}")

    # 将数据转换为 DataFrame
    df = pd.DataFrame(data['results'])
    df['t'] = pd.to_datetime(df['t'], unit='ms')
    df.rename(columns={'t': 'timestamp', 'o': 'open', 'h': 'high', 'l': 'low', 'c': 'close', 'v': 'volume'}, inplace=True)
    return df

def plot_candlestick_chart(df, ticker):
    """
    绘制交互式蜡烛图。

    :param df: 包含期权数据的 DataFrame
    :param ticker: 期权合约代码
    """
    fig = go.Figure(data=[go.Candlestick(x=df['timestamp'],
                                         open=df['open'],
                                         high=df['high'],
                                         low=df['low'],
                                         close=df['close'],
                                         name=ticker)])
    fig.update_layout(title=f'{ticker} 蜡烛图',
                      xaxis_title='时间',
                      yaxis_title='价格',
                      xaxis_rangeslider_visible=False)
    fig.show()

def save_data_to_csv(df, ticker):
    """
    将数据保存为 CSV 文件。

    :param df: 包含期权数据的 DataFrame
    :param ticker: 期权合约代码
    """
    filename = f'{ticker}_{datetime.now().strftime("%Y%m%d%H%M%S")}.csv'
    df.to_csv(filename, index=False)
    print(f'数据已保存到 {filename}')

if __name__ == '__main__':
    # 用户输入
    option_ticker = input("请输入期权合约代码（例如 'O:TSLA230113C00015000'）：")
    day = '16'
    start_date = f"2024-07-{day}"
    end_date = f"2024-08-{day}"
    timespan = 'day'
    # timespan = input("请输入时间跨度（例如 'minute', 'hour', 'day'）：")
    multiplier = 1
    # multiplier = int(input("请输入时间跨度的倍数（例如 1, 5, 15）："))

    # 获取数据
    df = fetch_option_data(option_ticker, start_date, end_date, timespan, multiplier)

    # 绘制蜡烛图
    plot_candlestick_chart(df, option_ticker)

    # 保存数据
    save_data_to_csv(df, option_ticker)

def generate_option_code(ticker, expiration_date, option_type, strike_price):
    """
    生成期权代码。

    :param ticker: 标的资产代码，例如 'TSLA'
    :param expiration_date: 到期日期，格式为 'YYYY-MM-DD'
    :param option_type: 期权类型，'C' 表示看涨期权，'P' 表示看跌期权
    :param strike_price: 行权价格，单位为美元
    :return: 期权代码字符串
    """
    # 解析到期日期
    year = expiration_date[2:4]  # 取年份的后两位
    month = expiration_date[5:7]  # 取月份
    day = expiration_date[8:10]  # 取日期

    # 将行权价格乘以1000并转换为整数
    strike_price_int = int(strike_price * 1000)

    # 格式化行权价格为8位数字，前导补零
    strike_price_formatted = f"{strike_price_int:08d}"

    # 组合期权代码
    option_code = f"{ticker}{year}{month}{day}{option_type}{strike_price_formatted}"
    return option_code
# 示例用法
ticker = 'TSLA'
expiration_date = '2024-08-16'
option_type = 'P'  # 看涨期权
strike_price = 240.00

option_code = generate_option_code(ticker, expiration_date, option_type, strike_price)
print(f"O:{option_code}")  # 输出：TSLA241122C00350000

"""数值格式化工具模块

提供各种数值格式化功能，用于统一输出格式。
"""

def round_to_2_decimal(value):
    """保留2位小数
    
    Args:
        value: 数值，可以是int, float, numpy数值类型等
        
    Returns:
        float: 保留2位小数的数值
    """
    if value is None:
        return None
    
    try:
        # 处理numpy类型和普通数值类型
        return round(float(value), 2)
    except (ValueError, TypeError):
        return value

def format_percentage(value, decimal_places=2):
    """格式化为百分比
    
    Args:
        value: 数值
        decimal_places: 小数位数，默认2位
        
    Returns:
        str: 格式化后的百分比字符串
    """
    if value is None:
        return None
    
    try:
        return f"{round(float(value) * 100, decimal_places)}%"
    except (ValueError, TypeError):
        return str(value)

def format_stock_display_name(symbol, market, name=''):
    """格式化股票显示名称
    
    Args:
        symbol: 股票代码
        market: 市场代码
        name: 股票名称
        
    Returns:
        str: 格式化后的显示名称
    """
    if name:
        return f"{name}({symbol})"
    else:
        return f"{symbol}({market})"

def format_number(value, decimal_places=2):
    """格式化数字
    
    Args:
        value: 数值
        decimal_places: 小数位数，默认2位
        
    Returns:
        str: 格式化后的数字字符串
    """
    if value is None:
        return None
    
    try:
        return f"{round(float(value), decimal_places):,.{decimal_places}f}"
    except (ValueError, TypeError):
        return str(value)

def format_currency(value, currency_symbol='¥', decimal_places=2):
    """格式化为货币格式
    
    Args:
        value: 数值
        currency_symbol: 货币符号，默认人民币
        decimal_places: 小数位数，默认2位
        
    Returns:
        str: 格式化后的货币字符串
    """
    if value is None:
        return None
    
    try:
        return f"{currency_symbol}{round(float(value), decimal_places):,.{decimal_places}f}"
    except (ValueError, TypeError):
        return str(value)


# dataframe_to_stock_dto_list 函数已移动到 services/data_service.py
"""股票信息工具模块

提供获取股票基本信息的功能。
"""

import akshare as ak

def get_stock_name(symbol, market):
    """获取股票名称
    
    Args:
        symbol: 股票代码
        market: 市场类型 ('us', 'hk', 'cn')
        
    Returns:
        str: 股票名称，如果获取失败则返回股票代码
    """
    try:
        if market == 'cn':
            # 获取A股股票信息
            stock_info = ak.stock_individual_info_em(symbol=symbol)
            if not stock_info.empty:
                name_row = stock_info[stock_info['item'] == '股票简称']
                if not name_row.empty:
                    return name_row['value'].iloc[0]
        elif market == 'us':
            # 美股暂时返回代码
            return symbol
        elif market == 'hk':
            # 港股暂时返回代码
            return symbol
    except Exception as e:
        print(f"获取股票名称失败: {e}")
    
    return symbol  # 如果获取失败，返回代码

def get_stock_info(symbol, market):
    """获取股票详细信息
    
    Args:
        symbol: 股票代码
        market: 市场类型 ('us', 'hk', 'cn')
        
    Returns:
        dict: 包含股票基本信息的字典
    """
    info = {
        'symbol': symbol,
        'market': market,
        'name': get_stock_name(symbol, market)
    }
    
    try:
        if market == 'cn':
            # 获取A股详细信息
            stock_info = ak.stock_individual_info_em(symbol=symbol)
            if not stock_info.empty:
                # 提取常用信息
                info_dict = dict(zip(stock_info['item'], stock_info['value']))
                info.update({
                    'industry': info_dict.get('所处行业', ''),
                    'listing_date': info_dict.get('上市时间', ''),
                    'total_share': info_dict.get('总股本', ''),
                    'market_cap': info_dict.get('总市值', '')
                })
    except Exception as e:
        print(f"获取股票详细信息失败: {e}")
    
    return info

def format_stock_display(symbol, market, show_market=False):
    """格式化股票显示名称
    
    Args:
        symbol: 股票代码
        market: 市场类型
        show_market: 是否显示市场信息
        
    Returns:
        str: 格式化后的显示名称，如"股票名称（代码）"或"股票名称（代码-市场）"
    """
    name = get_stock_name(symbol, market)
    if show_market:
        return f"{name}（{symbol}-{market.upper()}）"
    else:
        return f"{name}（{symbol}）"
"""股票信息工具模块

提供获取股票基本信息的功能。
"""

import akshare as ak
try:
    import yfinance as yf
except ImportError:
    yf = None
    print("警告: 无法导入 yfinance 模块，美股信息获取将使用备用方法")

def get_stock_names_batch(symbols, market='us'):
    """批量获取股票名称
    
    Args:
        symbols: 股票代码列表或空格分隔的字符串
        market: 市场类型 ('us', 'hk', 'cn')，默认为'us'
        
    Returns:
        dict: {symbol: name} 的字典
    """
    result = {}
    
    if market == 'us' and yf:
        try:
            # 如果symbols是列表，转换为空格分隔的字符串
            if isinstance(symbols, list):
                symbols_str = ' '.join(symbols)
                symbol_list = symbols
            else:
                symbols_str = symbols
                symbol_list = symbols.split()
            
            # 使用yfinance批量获取
            tickers = yf.Tickers(symbols_str)
            
            for symbol in symbol_list:
                try:
                    if symbol in tickers.tickers:
                        ticker = tickers.tickers[symbol]
                        info = ticker.info
                        if info and 'longName' in info:
                            result[symbol] = info['longName']
                        elif info and 'shortName' in info:
                            result[symbol] = info['shortName']
                        else:
                            result[symbol] = symbol
                    else:
                        result[symbol] = symbol
                except Exception as e:
                    print(f"获取{symbol}信息失败: {e}")
                    result[symbol] = symbol
                    
        except Exception as e:
            print(f"批量获取美股信息失败: {e}")
            # 如果批量获取失败，回退到单个获取
            if isinstance(symbols, list):
                symbol_list = symbols
            else:
                symbol_list = symbols.split()
            
            for symbol in symbol_list:
                result[symbol] = get_stock_name(symbol, market)
    else:
        # 对于非美股或没有yfinance的情况，使用单个获取
        if isinstance(symbols, list):
            symbol_list = symbols
        else:
            symbol_list = symbols.split()
            
        for symbol in symbol_list:
            result[symbol] = get_stock_name(symbol, market)
    
    return result


def get_stock_name(symbol, market):
    """todo 获取股票名称 没啥用 准备删掉
    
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
            # 获取美股股票信息
            if yf:
                try:
                    # 使用yfinance获取美股基本信息
                    ticker = yf.Ticker(symbol)
                    info = ticker.info
                    if info and 'longName' in info:
                        return info['longName']
                    elif info and 'shortName' in info:
                        return info['shortName']
                except Exception as e:
                    print(f"yfinance获取美股信息失败: {e}")
            
            # 如果yfinance失败，尝试使用akshare
            try:
                stock_info = ak.stock_us_spot_em()
                if not stock_info.empty:
                    matched = stock_info[stock_info['代码'] == symbol]
                    if not matched.empty:
                        return matched['名称'].iloc[0]
            except Exception as e:
                print(f"akshare获取美股信息失败: {e}")
            
            # 如果akshare失败，尝试使用内置的美股名称映射
            us_stock_names = {
                'AAPL': '苹果',
                'MSFT': '微软', 
                'GOOGL': '谷歌-A',
                'GOOG': '谷歌-C',
                'AMZN': '亚马逊',
                'TSLA': '特斯拉',
                'META': 'Meta Platforms',
                'NVDA': '英伟达',
                'NFLX': '奈飞',
                'BABA': '阿里巴巴',
                'PDD': '拼多多',
                'JD': '京东',
                'BIDU': '百度',
                'NIO': '蔚来',
                'LI': '理想汽车',
                'XPEV': '小鹏汽车',
                'TME': '腾讯音乐',
                'BILI': '哔哩哔哩',
                'UBER': '优步',
                'PYPL': 'PayPal',
                'V': 'Visa',
                'MA': '万事达',
                'DIS': '迪士尼',
                'KO': '可口可乐',
                'MCD': '麦当劳',
                'SBUX': '星巴克',
                'WMT': '沃尔玛',
                'COST': '好市多',
                'BA': '波音',
                'GE': '通用电气',
                'F': '福特汽车',
                'GM': '通用汽车',
                'INTC': '英特尔',
                'AMD': '美国超微公司',
                'QCOM': '高通',
                'CRM': '赛富时',
                'ORCL': '甲骨文',
                'IBM': 'IBM Corp',
                'ADBE': 'Adobe',
                'SHOP': 'Shopify',
                'SQ': 'Block',
                'COIN': 'Coinbase',
                'HOOD': 'Robinhood',
                'PLTR': 'Palantir',
                'SNOW': 'Snowflake',
                'ZM': 'Zoom',
                'DOCU': 'DocuSign',
                'TWTR': '推特',
                'SNAP': 'Snapchat',
                'PINS': 'Pinterest',
                'SPOT': 'Spotify Techno',
                'RBLX': 'Roblox',
                'U': 'Unity Software',
                'NET': 'Cloudflare',
                'DDOG': 'Datadog',
                'CRWD': 'CrowdStrike',
                'ZS': 'Zscaler',
                'OKTA': 'Okta',
                'TEAM': 'Atlassian',
                'WDAY': 'Workday',
                'NOW': 'ServiceNow',
                'SPLK': 'Splunk',
                'MDB': 'MongoDB',
                'ESTC': 'Elastic',
                'DKNG': 'DraftKings',
                'PENN': 'Penn Entertainment',
                'MGM': '美高梅',
                'LVS': '金沙集团',
                'WYNN': '永利度假村',
                'ABNB': '爱彼迎',
                'UBER': '优步',
                'LYFT': 'Lyft',
                'DASH': 'DoorDash',
                'GRUB': 'Grubhub'
            }
            
            if symbol in us_stock_names:
                return us_stock_names[symbol]
            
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
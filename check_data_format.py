#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from repositories.stock_repository import DailyStockRepository
from config.database import db_manager
from utils.data_fetcher import get_stock_data_smart

# 检查数据库中的数据格式
repo = DailyStockRepository(db_manager)
data = repo.get_stock_data('000001', 'cn')

print('Database data count:', len(data))
if data:
    print('First record attributes:', [attr for attr in dir(data[0]) if not attr.startswith('_')])
    print('Sample values:')
    print('Symbol:', data[0].symbol)
    print('Date:', data[0].date)
    print('Open:', data[0].open)
    print('High:', data[0].high)
    print('Low:', data[0].low)
    print('Close:', data[0].close)
    print('Volume:', data[0].volume)

# 检查get_stock_data_smart返回的数据格式
print('\n' + '='*50)
print('Checking get_stock_data_smart format:')
df = get_stock_data_smart('000001', 'cn')
print('DataFrame columns:', df.columns.tolist())
print('DataFrame shape:', df.shape)
print('Sample data:')
print(df.head())
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票数据仓储类测试

测试 DailyStockRepository 的所有功能，包括数据的增删改查、
数据验证、异常处理等。
"""

import unittest
import tempfile
import os
from datetime import datetime, date
from decimal import Decimal
from typing import List
from contextlib import contextmanager
import logging

import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from config.database import Base, DatabaseManager
from repositories.stock_repository import DailyStockRepository
from core.models import DailyStockData, DailyStockDataDTO
from core.exceptions import (
    DatabaseError, DatabaseQueryError, DatabaseIntegrityError,
    DataNotFoundError, DataValidationError
)


class TestDailyStockRepository(unittest.TestCase):
    """股票数据仓储测试类"""
    
    def setUp(self):
        """测试前准备"""
        # 创建临时数据库文件
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        
        # 创建测试数据库管理器
        self.engine = create_engine(
            f'sqlite:///{self.temp_db.name}',
            echo=False,
            connect_args={'check_same_thread': False}
        )
        
        # 创建所有表
        Base.metadata.create_all(self.engine)
        
        # 创建会话工厂
        self.session_factory = sessionmaker(bind=self.engine)
        
        # 创建测试用的数据库管理器
        class TestDatabaseManager:
            def __init__(self, engine, session_factory):
                self.engine = engine
                self.session_factory = session_factory
                self.logger = logging.getLogger('TestDatabaseManager')
            
            @contextmanager
            def get_session(self):
                session = self.session_factory()
                try:
                    yield session
                    session.commit()
                except Exception:
                    session.rollback()
                    raise
                finally:
                    session.close()
        
        self.db_manager = TestDatabaseManager(self.engine, self.session_factory)
        
        # 创建仓储实例
        self.repository = DailyStockRepository(self.db_manager)
        
        # 准备测试数据
        self.sample_data = [
            DailyStockDataDTO(
                symbol='AAPL',
                market='us',
                date='2024-01-01',
                open=150.0,
                high=155.0,
                low=148.0,
                close=152.0,
                volume=1000000,
                adj_close=152.0,
                turnover=152000000.0
            ),
            DailyStockDataDTO(
                symbol='AAPL',
                market='us',
                date='2024-01-02',
                open=152.0,
                high=158.0,
                low=151.0,
                close=156.0,
                volume=1200000,
                adj_close=156.0,
                turnover=187200000.0
            ),
            DailyStockDataDTO(
                symbol='TSLA',
                market='us',
                date='2024-01-01',
                open=200.0,
                high=210.0,
                low=195.0,
                close=205.0,
                volume=800000,
                adj_close=205.0,
                turnover=164000000.0
            )
        ]
    
    def tearDown(self):
        """测试后清理"""
        # 关闭数据库连接
        if hasattr(self, 'engine'):
            self.engine.dispose()
        
        # 删除临时数据库文件
        if os.path.exists(self.temp_db.name):
            os.unlink(self.temp_db.name)
    
    def test_save_stock_data_single(self):
        """测试保存单条股票数据"""
        # 保存单条数据
        result = self.repository.save_stock_data([self.sample_data[0]])
        
        # 验证结果
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].symbol, 'AAPL')
        self.assertEqual(result[0].market, 'us')
        self.assertEqual(result[0].close, Decimal('152.0'))
    
    def test_save_stock_data_batch(self):
        """测试批量保存股票数据"""
        # 批量保存数据
        result = self.repository.save_stock_data(self.sample_data)
        
        # 验证结果
        self.assertEqual(len(result), 3)
        symbols = [r.symbol for r in result]
        self.assertIn('AAPL', symbols)
        self.assertIn('TSLA', symbols)
    
    def test_save_stock_data_update_existing(self):
        """测试更新已存在的股票数据"""
        # 先保存原始数据
        self.repository.save_stock_data([self.sample_data[0]])
        
        # 创建更新数据
        updated_data = DailyStockDataDTO(
            symbol='AAPL',
            market='us',
            date='2024-01-01',
            open=150.0,
            high=155.0,
            low=148.0,
            close=160.0,  # 更新收盘价
            volume=1100000,  # 更新成交量
            adj_close=160.0,
            turnover=176000000.0
        )
        
        # 保存更新数据
        result = self.repository.save_stock_data([updated_data])
        
        # 验证更新结果
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].close, Decimal('160.0'))
        self.assertEqual(result[0].volume, 1100000)
    
    def test_get_stock_data_basic(self):
        """测试基本股票数据查询"""
        # 先保存测试数据
        self.repository.save_stock_data(self.sample_data)
        
        # 查询AAPL数据
        result = self.repository.get_stock_data('AAPL', 'us')
        
        # 验证结果
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0].symbol, 'AAPL')
        self.assertEqual(result[1].symbol, 'AAPL')
        # 验证按日期排序
        self.assertLessEqual(result[0].date, result[1].date)
    
    def test_get_stock_data_with_date_range(self):
        """测试带日期范围的股票数据查询"""
        # 先保存测试数据
        self.repository.save_stock_data(self.sample_data)
        
        # 查询指定日期范围的数据
        result = self.repository.get_stock_data(
            'AAPL', 'us', 
            start_date='2024-01-01', 
            end_date='2024-01-01'
        )
        
        # 验证结果
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].date, date(2024, 1, 1))
    
    def test_get_stock_data_with_limit(self):
        """测试带限制条数的股票数据查询"""
        # 先保存测试数据
        self.repository.save_stock_data(self.sample_data)
        
        # 查询限制条数的数据
        result = self.repository.get_stock_data('AAPL', 'us', limit=1)
        
        # 验证结果
        self.assertEqual(len(result), 1)
    
    def test_get_latest_date(self):
        """测试获取最新日期"""
        # 先保存测试数据
        self.repository.save_stock_data(self.sample_data)
        
        # 获取AAPL的最新日期
        latest_date = self.repository.get_latest_date('AAPL', 'us')
        
        # 验证结果
        self.assertEqual(latest_date, date(2024, 1, 2))
    
    def test_get_latest_date_no_data(self):
        """测试获取不存在股票的最新日期"""
        # 获取不存在股票的最新日期
        latest_date = self.repository.get_latest_date('NONEXIST', 'us')
        
        # 验证结果
        self.assertIsNone(latest_date)
    
    def test_get_date_range(self):
        """测试获取日期范围"""
        # 先保存测试数据
        self.repository.save_stock_data(self.sample_data)
        
        # 获取AAPL的日期范围
        min_date, max_date = self.repository.get_date_range('AAPL', 'us')
        
        # 验证结果
        self.assertEqual(min_date, date(2024, 1, 1))
        self.assertEqual(max_date, date(2024, 1, 2))
    
    def test_delete_stock_data(self):
        """测试删除股票数据"""
        # 先保存测试数据
        self.repository.save_stock_data(self.sample_data)
        
        # 删除AAPL数据
        deleted_count = self.repository.delete_stock_data('AAPL', 'us')
        
        # 验证删除结果
        self.assertEqual(deleted_count, 2)
        
        # 验证数据已删除
        result = self.repository.get_stock_data('AAPL', 'us')
        self.assertEqual(len(result), 0)
    
    def test_delete_stock_data_with_date_range(self):
        """测试删除指定日期范围的股票数据"""
        # 先保存测试数据
        self.repository.save_stock_data(self.sample_data)
        
        # 删除指定日期的数据
        deleted_count = self.repository.delete_stock_data(
            'AAPL', 'us', 
            start_date='2024-01-01', 
            end_date='2024-01-01'
        )
        
        # 验证删除结果
        self.assertEqual(deleted_count, 1)
        
        # 验证剩余数据
        result = self.repository.get_stock_data('AAPL', 'us')
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].date, date(2024, 1, 2))
    
    def test_get_ohlcv_dataframe(self):
        """测试获取OHLCV DataFrame"""
        # 先保存测试数据
        self.repository.save_stock_data(self.sample_data)
        
        # 获取DataFrame
        df = self.repository.get_ohlcv_dataframe('AAPL', 'us')
        
        # 验证结果
        self.assertIsInstance(df, pd.DataFrame)
        self.assertEqual(len(df), 2)
        self.assertIn('open', df.columns)
        self.assertIn('high', df.columns)
        self.assertIn('low', df.columns)
        self.assertIn('close', df.columns)
        self.assertIn('volume', df.columns)
        
        # 验证索引是日期
        self.assertIsInstance(df.index[0], date)
    
    def test_get_ohlcv_dataframe_empty(self):
        """测试获取空数据的DataFrame"""
        # 获取不存在股票的DataFrame
        df = self.repository.get_ohlcv_dataframe('NONEXIST', 'us')
        
        # 验证结果
        self.assertIsInstance(df, pd.DataFrame)
        self.assertEqual(len(df), 0)
    
    def test_get_symbols_by_market(self):
        """测试获取市场中的所有股票代码"""
        # 先保存测试数据
        self.repository.save_stock_data(self.sample_data)
        
        # 获取美股市场的股票代码
        symbols = self.repository.get_symbols_by_market('us')
        
        # 验证结果
        self.assertEqual(len(symbols), 2)
        self.assertIn('AAPL', symbols)
        self.assertIn('TSLA', symbols)
    
    def test_get_markets(self):
        """测试获取所有市场"""
        # 先保存测试数据
        self.repository.save_stock_data(self.sample_data)
        
        # 获取所有市场
        markets = self.repository.get_markets()
        
        # 验证结果
        self.assertEqual(len(markets), 1)
        self.assertIn('us', markets)
    
    def test_get_data_summary(self):
        """测试获取数据摘要"""
        # 先保存测试数据
        self.repository.save_stock_data(self.sample_data)
        
        # 获取AAPL的数据摘要
        summary = self.repository.get_data_summary('AAPL', 'us')
        
        # 验证结果
        self.assertEqual(summary['symbol'], 'AAPL')
        self.assertEqual(summary['market'], 'us')
        self.assertEqual(summary['total_records'], 2)
        self.assertEqual(summary['start_date'], '2024-01-01')
        self.assertEqual(summary['end_date'], '2024-01-02')
        self.assertIsNotNone(summary['min_close'])
        self.assertIsNotNone(summary['max_close'])
        self.assertIsNotNone(summary['avg_close'])
    
    def test_get_data_summary_no_data(self):
        """测试获取无数据股票的摘要"""
        # 获取不存在股票的摘要
        summary = self.repository.get_data_summary('NONEXIST', 'us')
        
        # 验证结果
        self.assertEqual(summary['total_records'], 0)
        self.assertIn('message', summary)
    
    def test_bulk_delete_by_symbols(self):
        """测试批量删除股票数据"""
        # 先保存测试数据
        self.repository.save_stock_data(self.sample_data)
        
        # 批量删除
        deleted_count = self.repository.bulk_delete_by_symbols(['AAPL', 'TSLA'], 'us')
        
        # 验证删除结果
        self.assertEqual(deleted_count, 3)
        
        # 验证数据已删除
        aapl_data = self.repository.get_stock_data('AAPL', 'us')
        tsla_data = self.repository.get_stock_data('TSLA', 'us')
        self.assertEqual(len(aapl_data), 0)
        self.assertEqual(len(tsla_data), 0)
    
    def test_get_recent_data(self):
        """测试获取最近数据"""
        # 先保存测试数据
        self.repository.save_stock_data(self.sample_data)
        
        # 获取最近1天的数据
        recent_data = self.repository.get_recent_data('AAPL', 'us', days=1)
        
        # 验证结果
        self.assertEqual(len(recent_data), 1)
        self.assertEqual(recent_data[0].date, date(2024, 1, 2))
    
    def test_save_empty_data(self):
        """测试保存空数据列表"""
        # 保存空列表
        result = self.repository.save_stock_data([])
        
        # 验证结果
        self.assertEqual(len(result), 0)
    
    def test_bulk_delete_empty_symbols(self):
        """测试批量删除空股票代码列表"""
        # 批量删除空列表
        deleted_count = self.repository.bulk_delete_by_symbols([], 'us')
        
        # 验证结果
        self.assertEqual(deleted_count, 0)


if __name__ == '__main__':
    unittest.main()
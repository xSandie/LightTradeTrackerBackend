#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
仓储测试示例

演示如何运行仓储层的基本测试功能。
"""

import unittest
import tempfile
import os
import sys
from pathlib import Path
from datetime import datetime, date
from decimal import Decimal
from contextlib import contextmanager
import logging

import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from config.database import Base
from repositories.stock_repository import DailyStockRepository
from repositories.watchlist_repository import WatchlistRepository
from core.models import DailyStockData, DailyStockDataDTO, Watchlist, WatchlistItemDTO


class TestRepositoryExample(unittest.TestCase):
    """仓储测试示例类"""
    
    def setUp(self):
        """测试前准备"""
        # 创建临时数据库文件
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        
        # 创建测试数据库引擎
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
        self.stock_repo = DailyStockRepository(self.db_manager)
        self.watchlist_repo = WatchlistRepository(self.db_manager)
    
    def tearDown(self):
        """测试后清理"""
        # 关闭数据库连接
        if hasattr(self, 'engine'):
            self.engine.dispose()
        
        # 删除临时数据库文件
        if os.path.exists(self.temp_db.name):
            os.unlink(self.temp_db.name)
    
    def test_stock_repository_basic_operations(self):
        """测试股票仓储的基本操作"""
        # 创建测试数据
        stock_data = DailyStockDataDTO(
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
        )
        
        # 测试保存数据
        saved_data = self.stock_repo.save_stock_data([stock_data])
        self.assertEqual(len(saved_data), 1)
        self.assertEqual(saved_data[0].symbol, 'AAPL')
        
        # 测试查询数据
        retrieved_data = self.stock_repo.get_stock_data('AAPL', 'us')
        self.assertEqual(len(retrieved_data), 1)
        self.assertEqual(retrieved_data[0].symbol, 'AAPL')
        
        # 测试获取最新日期
        latest_date = self.stock_repo.get_latest_date('AAPL', 'us')
        self.assertEqual(latest_date, date(2024, 1, 1))
        
        print("✓ 股票仓储基本操作测试通过")
    
    def test_watchlist_repository_basic_operations(self):
        """测试自选股仓储的基本操作"""
        # 创建测试数据
        watchlist_item = WatchlistItemDTO(
            symbol='AAPL',
            name='苹果公司',
            market='us',
            source='manual',
            category='科技股',
            notes='优质科技股',
            is_active=True
        )
        
        # 测试添加自选股
        added_item = self.watchlist_repo.add_to_watchlist(watchlist_item)
        self.assertEqual(added_item.symbol, 'AAPL')
        self.assertEqual(added_item.name, '苹果公司')
        
        # 测试查询自选股
        watchlist = self.watchlist_repo.get_watchlist()
        self.assertEqual(len(watchlist), 1)
        self.assertEqual(watchlist[0].symbol, 'AAPL')
        
        # 测试检查是否在自选股中
        exists = self.watchlist_repo.is_in_watchlist('AAPL', 'us', 'manual')
        self.assertTrue(exists)
        
        # 测试移除自选股
        removed = self.watchlist_repo.remove_from_watchlist('AAPL', 'us', 'manual')
        self.assertTrue(removed)
        
        # 验证已移除
        exists_after_remove = self.watchlist_repo.is_in_watchlist('AAPL', 'us', 'manual')
        self.assertFalse(exists_after_remove)
        
        print("✓ 自选股仓储基本操作测试通过")
    
    def test_data_integration(self):
        """测试数据集成功能"""
        # 添加自选股
        watchlist_item = WatchlistItemDTO(
            symbol='TSLA',
            name='特斯拉',
            market='us',
            source='manual',
            category='新能源',
            is_active=True
        )
        self.watchlist_repo.add_to_watchlist(watchlist_item)
        
        # 添加对应的股票数据
        stock_data = DailyStockDataDTO(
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
        self.stock_repo.save_stock_data([stock_data])
        
        # 验证数据一致性
        watchlist = self.watchlist_repo.get_watchlist()
        self.assertEqual(len(watchlist), 1)
        
        stock_data_retrieved = self.stock_repo.get_stock_data('TSLA', 'us')
        self.assertEqual(len(stock_data_retrieved), 1)
        
        # 验证符号匹配
        self.assertEqual(watchlist[0].symbol, stock_data_retrieved[0].symbol)
        self.assertEqual(watchlist[0].market, stock_data_retrieved[0].market)
        
        print("✓ 数据集成测试通过")


def run_example_tests():
    """运行示例测试"""
    print("运行仓储层测试示例...")
    print("="*50)
    
    # 创建测试套件
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestRepositoryExample)
    
    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print("\n" + "="*50)
    print("测试示例完成")
    print(f"运行测试数: {result.testsRun}")
    print(f"失败数: {len(result.failures)}")
    print(f"错误数: {len(result.errors)}")
    
    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_example_tests()
    exit(0 if success else 1)
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
自选股仓储类测试

测试 WatchlistRepository 的所有功能，包括自选股的增删改查、
数据验证、异常处理等。
"""

import unittest
import tempfile
import os
from datetime import datetime
from typing import List, Dict, Any
from contextlib import contextmanager
import logging

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from config.database import Base, DatabaseManager
from repositories.watchlist_repository import WatchlistRepository
from core.models import Watchlist, WatchlistItemDTO
from core.exceptions import (
    DatabaseError, DatabaseQueryError, DatabaseIntegrityError,
    DataNotFoundError, DataValidationError
)


class TestWatchlistRepository(unittest.TestCase):
    """自选股仓储测试类"""
    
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
        self.repository = WatchlistRepository(self.db_manager)
        
        # 准备测试数据
        self.sample_items = [
            WatchlistItemDTO(
                symbol='AAPL',
                name='苹果公司',
                market='us',
                source='manual',
                category='科技股',
                notes='优质科技股',
                is_active=True
            ),
            WatchlistItemDTO(
                symbol='TSLA',
                name='特斯拉',
                market='us',
                source='manual',
                category='新能源',
                notes='电动汽车龙头',
                is_active=True
            ),
            WatchlistItemDTO(
                symbol='MSFT',
                name='微软',
                market='us',
                source='import',
                category='科技股',
                notes='云计算巨头',
                is_active=True
            ),
            WatchlistItemDTO(
                symbol='GOOGL',
                name='谷歌',
                market='us',
                source='import',
                category='科技股',
                notes='搜索引擎巨头',
                is_active=False  # 非活跃状态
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
    
    def test_add_to_watchlist_new_item(self):
        """测试添加新的自选股项目"""
        # 添加新项目
        result = self.repository.add_to_watchlist(self.sample_items[0])
        
        # 验证结果
        self.assertEqual(result.symbol, 'AAPL')
        self.assertEqual(result.name, '苹果公司')
        self.assertEqual(result.market, 'us')
        self.assertEqual(result.source, 'manual')
        self.assertEqual(result.category, '科技股')
        self.assertTrue(result.is_active)
    
    def test_add_to_watchlist_update_existing(self):
        """测试更新已存在的自选股项目"""
        # 先添加原始项目
        self.repository.add_to_watchlist(self.sample_items[0])
        
        # 创建更新项目
        updated_item = WatchlistItemDTO(
            symbol='AAPL',
            name='苹果公司（更新）',
            market='us',
            source='manual',
            category='大型科技股',
            notes='更新后的备注',
            is_active=True
        )
        
        # 更新项目
        result = self.repository.add_to_watchlist(updated_item)
        
        # 验证更新结果
        self.assertEqual(result.name, '苹果公司（更新）')
        self.assertEqual(result.category, '大型科技股')
        self.assertEqual(result.notes, '更新后的备注')
    
    def test_remove_from_watchlist_existing(self):
        """测试移除已存在的自选股项目"""
        # 先添加项目
        self.repository.add_to_watchlist(self.sample_items[0])
        
        # 移除项目
        success = self.repository.remove_from_watchlist('AAPL', 'us', 'manual')
        
        # 验证移除结果
        self.assertTrue(success)
        
        # 验证项目已被移除
        exists = self.repository.is_in_watchlist('AAPL', 'us', 'manual')
        self.assertFalse(exists)
    
    def test_remove_from_watchlist_nonexistent(self):
        """测试移除不存在的自选股项目"""
        # 移除不存在的项目
        success = self.repository.remove_from_watchlist('NONEXIST', 'us', 'manual')
        
        # 验证移除结果
        self.assertFalse(success)
    
    def test_get_watchlist_all(self):
        """测试获取所有自选股"""
        # 先添加测试数据
        for item in self.sample_items:
            self.repository.add_to_watchlist(item)
        
        # 获取所有自选股
        result = self.repository.get_watchlist()
        
        # 验证结果
        self.assertEqual(len(result), 4)
        symbols = [item.symbol for item in result]
        self.assertIn('AAPL', symbols)
        self.assertIn('TSLA', symbols)
        self.assertIn('MSFT', symbols)
        self.assertIn('GOOGL', symbols)
    
    def test_get_watchlist_by_source(self):
        """测试按数据源获取自选股"""
        # 先添加测试数据
        for item in self.sample_items:
            self.repository.add_to_watchlist(item)
        
        # 按数据源获取
        manual_items = self.repository.get_watchlist_by_source('manual')
        import_items = self.repository.get_watchlist_by_source('import')
        
        # 验证结果
        self.assertEqual(len(manual_items), 2)  # AAPL, TSLA
        self.assertEqual(len(import_items), 1)  # MSFT (GOOGL is inactive)
        
        manual_symbols = [item.symbol for item in manual_items]
        self.assertIn('AAPL', manual_symbols)
        self.assertIn('TSLA', manual_symbols)
    
    def test_get_watchlist_by_market(self):
        """测试按市场获取自选股"""
        # 先添加测试数据
        for item in self.sample_items:
            self.repository.add_to_watchlist(item)
        
        # 按市场获取
        us_items = self.repository.get_watchlist_by_market('us')
        
        # 验证结果
        self.assertEqual(len(us_items), 3)  # 排除非活跃的GOOGL
        symbols = [item.symbol for item in us_items]
        self.assertIn('AAPL', symbols)
        self.assertIn('TSLA', symbols)
        self.assertIn('MSFT', symbols)
        self.assertNotIn('GOOGL', symbols)  # 非活跃状态
    
    def test_get_watchlist_by_category(self):
        """测试按分类获取自选股"""
        # 先添加测试数据
        for item in self.sample_items:
            self.repository.add_to_watchlist(item)
        
        # 按分类获取
        tech_items = self.repository.get_watchlist_by_category('科技股')
        energy_items = self.repository.get_watchlist_by_category('新能源')
        
        # 验证结果
        self.assertEqual(len(tech_items), 2)  # AAPL, MSFT (GOOGL is inactive)
        self.assertEqual(len(energy_items), 1)  # TSLA
        
        tech_symbols = [item.symbol for item in tech_items]
        self.assertIn('AAPL', tech_symbols)
        self.assertIn('MSFT', tech_symbols)
    
    def test_get_watchlist_with_filters(self):
        """测试带多个过滤条件的查询"""
        # 先添加测试数据
        for item in self.sample_items:
            self.repository.add_to_watchlist(item)
        
        # 使用多个过滤条件
        result = self.repository.get_watchlist(
            source='manual',
            market='us',
            category='科技股',
            is_active=True
        )
        
        # 验证结果
        self.assertEqual(len(result), 1)  # 只有AAPL符合所有条件
        self.assertEqual(result[0].symbol, 'AAPL')
    
    def test_is_in_watchlist_existing(self):
        """测试检查已存在的自选股"""
        # 先添加项目
        self.repository.add_to_watchlist(self.sample_items[0])
        
        # 检查是否存在
        exists = self.repository.is_in_watchlist('AAPL', 'us', 'manual')
        
        # 验证结果
        self.assertTrue(exists)
    
    def test_is_in_watchlist_nonexistent(self):
        """测试检查不存在的自选股"""
        # 检查不存在的项目
        exists = self.repository.is_in_watchlist('NONEXIST', 'us', 'manual')
        
        # 验证结果
        self.assertFalse(exists)
    
    def test_is_in_watchlist_inactive(self):
        """测试检查非活跃的自选股"""
        # 先添加非活跃项目
        self.repository.add_to_watchlist(self.sample_items[3])  # GOOGL (inactive)
        
        # 检查是否存在（只检查活跃状态）
        exists = self.repository.is_in_watchlist('GOOGL', 'us', 'import')
        
        # 验证结果
        self.assertFalse(exists)  # 非活跃状态应返回False
    
    def test_update_watchlist_item_existing(self):
        """测试更新已存在的自选股项目"""
        # 先添加项目
        self.repository.add_to_watchlist(self.sample_items[0])
        
        # 更新项目
        updates = {
            'name': '苹果公司（已更新）',
            'category': '大型科技股',
            'notes': '更新后的备注信息'
        }
        
        result = self.repository.update_watchlist_item('AAPL', 'us', 'manual', updates)
        
        # 验证更新结果
        self.assertIsNotNone(result)
        self.assertEqual(result.name, '苹果公司（已更新）')
        self.assertEqual(result.category, '大型科技股')
        self.assertEqual(result.notes, '更新后的备注信息')
    
    def test_update_watchlist_item_nonexistent(self):
        """测试更新不存在的自选股项目"""
        # 更新不存在的项目
        updates = {'name': '不存在的股票'}
        result = self.repository.update_watchlist_item('NONEXIST', 'us', 'manual', updates)
        
        # 验证结果
        self.assertIsNone(result)
    
    def test_get_sources(self):
        """测试获取所有数据源"""
        # 先添加测试数据
        for item in self.sample_items:
            self.repository.add_to_watchlist(item)
        
        # 获取所有数据源
        sources = self.repository.get_sources()
        
        # 验证结果
        self.assertEqual(len(sources), 2)
        self.assertIn('manual', sources)
        self.assertIn('import', sources)
    
    def test_get_categories(self):
        """测试获取所有分类"""
        # 先添加测试数据
        for item in self.sample_items:
            self.repository.add_to_watchlist(item)
        
        # 获取所有分类
        categories = self.repository.get_categories()
        
        # 验证结果
        self.assertEqual(len(categories), 2)
        self.assertIn('科技股', categories)
        self.assertIn('新能源', categories)
    
    def test_get_categories_by_source(self):
        """测试按数据源获取分类"""
        # 先添加测试数据
        for item in self.sample_items:
            self.repository.add_to_watchlist(item)
        
        # 按数据源获取分类
        manual_categories = self.repository.get_categories('manual')
        import_categories = self.repository.get_categories('import')
        
        # 验证结果
        self.assertEqual(len(manual_categories), 2)  # 科技股, 新能源
        self.assertEqual(len(import_categories), 1)  # 科技股
        
        self.assertIn('科技股', manual_categories)
        self.assertIn('新能源', manual_categories)
        self.assertIn('科技股', import_categories)
    
    def test_get_watchlist_summary(self):
        """测试获取自选股摘要信息"""
        # 先添加测试数据
        for item in self.sample_items:
            self.repository.add_to_watchlist(item)
        
        # 获取摘要信息
        summary = self.repository.get_watchlist_summary()
        
        # 验证结果
        self.assertEqual(summary['total_count'], 4)
        self.assertEqual(summary['active_count'], 3)
        self.assertEqual(summary['inactive_count'], 1)
        
        # 验证按市场统计
        self.assertEqual(summary['by_market']['us'], 3)
        
        # 验证按数据源统计
        self.assertEqual(summary['by_source']['manual'], 2)
        self.assertEqual(summary['by_source']['import'], 1)
        
        # 验证按分类统计
        self.assertEqual(summary['by_category']['科技股'], 2)
        self.assertEqual(summary['by_category']['新能源'], 1)
    
    def test_bulk_add_to_watchlist(self):
        """测试批量添加自选股"""
        # 批量添加
        result = self.repository.bulk_add_to_watchlist(self.sample_items)
        
        # 验证结果
        self.assertEqual(len(result), 4)
        symbols = [item.symbol for item in result]
        self.assertIn('AAPL', symbols)
        self.assertIn('TSLA', symbols)
        self.assertIn('MSFT', symbols)
        self.assertIn('GOOGL', symbols)
    
    def test_bulk_add_to_watchlist_with_duplicates(self):
        """测试批量添加包含重复项的自选股"""
        # 先添加一个项目
        self.repository.add_to_watchlist(self.sample_items[0])
        
        # 批量添加（包含已存在的项目）
        result = self.repository.bulk_add_to_watchlist(self.sample_items)
        
        # 验证结果（应该更新已存在的项目）
        self.assertEqual(len(result), 4)
        
        # 验证总数据库记录数
        all_items = self.repository.get_watchlist()
        self.assertEqual(len(all_items), 4)
    
    def test_bulk_remove_from_watchlist(self):
        """测试批量移除自选股"""
        # 先添加测试数据
        for item in self.sample_items:
            self.repository.add_to_watchlist(item)
        
        # 批量移除
        symbols_to_remove = ['AAPL', 'TSLA']
        removed_count = self.repository.bulk_remove_from_watchlist(
            symbols_to_remove, 'us', 'manual'
        )
        
        # 验证移除结果
        self.assertEqual(removed_count, 2)
        
        # 验证项目已被移除
        remaining_items = self.repository.get_watchlist_by_source('manual')
        self.assertEqual(len(remaining_items), 0)
    
    def test_deactivate_watchlist_items(self):
        """测试批量停用自选股项目"""
        # 先添加测试数据
        for item in self.sample_items:
            self.repository.add_to_watchlist(item)
        
        # 批量停用
        symbols_to_deactivate = ['AAPL', 'TSLA']
        updated_count = self.repository.deactivate_watchlist_items(
            symbols_to_deactivate, 'us', 'manual'
        )
        
        # 验证停用结果
        self.assertEqual(updated_count, 2)
        
        # 验证项目已被停用
        active_items = self.repository.get_watchlist_by_source('manual')
        self.assertEqual(len(active_items), 0)  # 所有manual来源的项目都被停用
        
        # 验证项目仍存在但处于非活跃状态
        all_items = self.repository.get_watchlist(source='manual', is_active=False)
        self.assertEqual(len(all_items), 2)
    
    def test_bulk_operations_with_empty_lists(self):
        """测试空列表的批量操作"""
        # 批量添加空列表
        add_result = self.repository.bulk_add_to_watchlist([])
        self.assertEqual(len(add_result), 0)
        
        # 批量移除空列表
        remove_count = self.repository.bulk_remove_from_watchlist([], 'us', 'manual')
        self.assertEqual(remove_count, 0)
        
        # 批量停用空列表
        deactivate_count = self.repository.deactivate_watchlist_items([], 'us', 'manual')
        self.assertEqual(deactivate_count, 0)


if __name__ == '__main__':
    unittest.main()
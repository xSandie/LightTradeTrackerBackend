#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
仓储测试运行器

运行所有仓储层的单元测试，提供详细的测试报告。
"""

import unittest
import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# 导入测试模块
from tests.test_repository.test_stock_repository import TestDailyStockRepository
from tests.test_repository.test_watchlist_repository import TestWatchlistRepository


def create_test_suite():
    """创建测试套件"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # 添加股票仓储测试
    suite.addTest(loader.loadTestsFromTestCase(TestDailyStockRepository))
    
    # 添加自选股仓储测试
    suite.addTest(loader.loadTestsFromTestCase(TestWatchlistRepository))
    
    return suite


def run_tests(verbosity=2):
    """运行测试"""
    # 创建测试套件
    suite = create_test_suite()
    
    # 创建测试运行器
    runner = unittest.TextTestRunner(
        verbosity=verbosity,
        stream=sys.stdout,
        descriptions=True,
        failfast=False
    )
    
    # 运行测试
    print("="*70)
    print("运行仓储层单元测试")
    print("="*70)
    
    result = runner.run(suite)
    
    # 输出测试结果摘要
    print("\n" + "="*70)
    print("测试结果摘要")
    print("="*70)
    print(f"运行测试数: {result.testsRun}")
    print(f"失败数: {len(result.failures)}")
    print(f"错误数: {len(result.errors)}")
    print(f"跳过数: {len(result.skipped)}")
    
    if result.failures:
        print("\n失败的测试:")
        for test, traceback in result.failures:
            print(f"  - {test}")
    
    if result.errors:
        print("\n错误的测试:")
        for test, traceback in result.errors:
            print(f"  - {test}")
    
    # 返回是否所有测试都通过
    return result.wasSuccessful()


def run_specific_test(test_class_name=None, test_method_name=None):
    """运行特定的测试"""
    if test_class_name:
        # 获取测试类
        test_classes = {
            'TestDailyStockRepository': TestDailyStockRepository,
            'TestWatchlistRepository': TestWatchlistRepository
        }
        
        if test_class_name not in test_classes:
            print(f"错误: 未找到测试类 '{test_class_name}'")
            print(f"可用的测试类: {list(test_classes.keys())}")
            return False
        
        test_class = test_classes[test_class_name]
        
        if test_method_name:
            # 运行特定的测试方法
            suite = unittest.TestSuite()
            suite.addTest(test_class(test_method_name))
        else:
            # 运行整个测试类
            loader = unittest.TestLoader()
            suite = loader.loadTestsFromTestCase(test_class)
        
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        return result.wasSuccessful()
    
    return False


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='运行仓储层单元测试')
    parser.add_argument(
        '--class', 
        dest='test_class',
        help='运行特定的测试类 (TestDailyStockRepository, TestWatchlistRepository)'
    )
    parser.add_argument(
        '--method',
        dest='test_method', 
        help='运行特定的测试方法'
    )
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='详细输出'
    )
    
    args = parser.parse_args()
    
    # 设置详细程度
    verbosity = 2 if args.verbose else 1
    
    try:
        if args.test_class:
            # 运行特定测试
            success = run_specific_test(args.test_class, args.test_method)
        else:
            # 运行所有测试
            success = run_tests(verbosity)
        
        # 根据测试结果设置退出码
        sys.exit(0 if success else 1)
        
    except KeyboardInterrupt:
        print("\n测试被用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n运行测试时发生错误: {e}")
        sys.exit(1)
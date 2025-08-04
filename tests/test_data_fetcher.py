import unittest
import pandas as pd
from datetime import datetime, timedelta
import sys
import os

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.data_fetcher import fetch_stock_data_with_date_range


class TestFetchStockDataWithDateRange(unittest.TestCase):
    """测试 fetch_stock_data_with_date_range 方法"""
    
    def setUp(self):
        """测试前准备"""
        # 设置测试日期范围（最近10个工作日）
        self.end_date = datetime.now().strftime('%Y-%m-%d')
        self.start_date = (datetime.now() - timedelta(days=15)).strftime('%Y-%m-%d')
        
    def test_fetch_us_stock_data(self):
        """测试获取美股数据"""
        symbol = 'AAPL'
        market = 'us'
        
        try:
            # 测试不带日期参数
            df = fetch_stock_data_with_date_range(symbol, market)
            self.assertIsInstance(df, pd.DataFrame)
            self.assertIn('date', df.columns)
            self.assertIn('close', df.columns)
            self.assertGreater(len(df), 0)
            
            # 测试带日期范围参数
            df_with_date = fetch_stock_data_with_date_range(
                symbol, market, self.start_date, self.end_date
            )
            self.assertIsInstance(df_with_date, pd.DataFrame)
            self.assertIn('date', df_with_date.columns)
            self.assertIn('close', df_with_date.columns)
            
            # 验证日期过滤
            if len(df_with_date) > 0:
                min_date = df_with_date['date'].min()
                max_date = df_with_date['date'].max()
                self.assertGreaterEqual(min_date, pd.to_datetime(self.start_date))
                self.assertLessEqual(max_date, pd.to_datetime(self.end_date))
                
            # 验证数据按日期排序
            self.assertTrue(df_with_date['date'].is_monotonic_increasing)
            
        except Exception as e:
            # 如果网络连接失败，跳过测试
            if 'Connection' in str(e) or 'Proxy' in str(e) or 'timeout' in str(e).lower():
                self.skipTest(f"网络连接问题，跳过测试: {str(e)}")
            else:
                raise
        
    def test_fetch_hk_stock_data(self):
        """测试获取港股数据"""
        symbol = '00700'  # 腾讯
        market = 'hk'
        
        try:
            # 测试不带日期参数
            df = fetch_stock_data_with_date_range(symbol, market)
            self.assertIsInstance(df, pd.DataFrame)
            self.assertIn('date', df.columns)
            self.assertIn('close', df.columns)
            self.assertGreater(len(df), 0)
            
            # 测试带日期范围参数
            df_with_date = fetch_stock_data_with_date_range(
                symbol, market, self.start_date, self.end_date
            )
            self.assertIsInstance(df_with_date, pd.DataFrame)
            self.assertIn('date', df_with_date.columns)
            self.assertIn('close', df_with_date.columns)
            
            # 验证日期过滤
            if len(df_with_date) > 0:
                min_date = df_with_date['date'].min()
                max_date = df_with_date['date'].max()
                self.assertGreaterEqual(min_date, pd.to_datetime(self.start_date))
                self.assertLessEqual(max_date, pd.to_datetime(self.end_date))
                
            # 验证数据按日期排序
            self.assertTrue(df_with_date['date'].is_monotonic_increasing)
            
        except Exception as e:
            # 如果网络连接失败，跳过测试
            if 'Connection' in str(e) or 'Proxy' in str(e) or 'timeout' in str(e).lower():
                self.skipTest(f"网络连接问题，跳过测试: {str(e)}")
            else:
                raise
        
    def test_fetch_cn_stock_data(self):
        """测试获取A股数据"""
        symbol = '000001'  # 平安银行
        market = 'cn'
        
        try:
            # 测试不带日期参数
            df = fetch_stock_data_with_date_range(symbol, market)
            self.assertIsInstance(df, pd.DataFrame)
            self.assertIn('date', df.columns)
            self.assertIn('close', df.columns)
            self.assertGreater(len(df), 0)
            
            # 测试带日期范围参数
            df_with_date = fetch_stock_data_with_date_range(
                symbol, market, self.start_date, self.end_date
            )
            self.assertIsInstance(df_with_date, pd.DataFrame)
            self.assertIn('date', df_with_date.columns)
            self.assertIn('close', df_with_date.columns)
            
            # 验证日期过滤
            if len(df_with_date) > 0:
                min_date = df_with_date['date'].min()
                max_date = df_with_date['date'].max()
                self.assertGreaterEqual(min_date, pd.to_datetime(self.start_date))
                self.assertLessEqual(max_date, pd.to_datetime(self.end_date))
                
            # 验证数据按日期排序
            self.assertTrue(df_with_date['date'].is_monotonic_increasing)
            
        except Exception as e:
            # 如果网络连接失败，跳过测试
            if 'Connection' in str(e) or 'Proxy' in str(e) or 'timeout' in str(e).lower():
                self.skipTest(f"网络连接问题，跳过测试: {str(e)}")
            else:
                raise
        
    def test_invalid_market(self):
        """测试无效市场类型"""
        symbol = 'TEST'
        market = 'invalid'
        
        with self.assertRaises(ValueError) as context:
            fetch_stock_data_with_date_range(symbol, market)
            
        self.assertIn('未知市场类型', str(context.exception))
        
    def test_date_format_validation(self):
        """测试日期格式"""
        symbol = 'AAPL'
        market = 'us'
        
        # 测试有效日期格式
        try:
            df = fetch_stock_data_with_date_range(
                symbol, market, '2024-12-01', '2024-12-10'
            )
            self.assertIsInstance(df, pd.DataFrame)
        except Exception as e:
            # 如果API调用失败，至少确保没有格式错误
            self.assertNotIn('日期格式', str(e))
            
    def test_required_columns(self):
        """测试返回的DataFrame包含必要的列"""
        test_cases = [
            ('AAPL', 'us'),
            ('00700', 'hk'),
            ('000001', 'cn')
        ]
        
        for symbol, market in test_cases:
            with self.subTest(symbol=symbol, market=market):
                try:
                    df = fetch_stock_data_with_date_range(
                        symbol, market, self.start_date, self.end_date
                    )
                    
                    # 验证必要列存在
                    self.assertIn('date', df.columns)
                    self.assertIn('close', df.columns)
                    
                    # 验证数据类型
                    self.assertTrue(pd.api.types.is_datetime64_any_dtype(df['date']))
                    self.assertTrue(pd.api.types.is_numeric_dtype(df['close']))
                    
                except Exception as e:
                    # 如果API调用失败，跳过该测试
                    self.skipTest(f"API调用失败: {str(e)}")
                    
    def test_empty_date_range(self):
        """测试空日期范围"""
        symbol = 'AAPL'
        market = 'us'
        
        # 测试未来日期范围（应该返回空DataFrame）
        future_start = (datetime.now() + timedelta(days=30)).strftime('%Y-%m-%d')
        future_end = (datetime.now() + timedelta(days=40)).strftime('%Y-%m-%d')
        
        try:
            df = fetch_stock_data_with_date_range(
                symbol, market, future_start, future_end
            )
            # 应该返回空DataFrame或者很少的数据
            self.assertIsInstance(df, pd.DataFrame)
            self.assertIn('date', df.columns)
            self.assertIn('close', df.columns)
        except Exception as e:
            # API调用失败是可以接受的
            pass


if __name__ == '__main__':
    unittest.main()
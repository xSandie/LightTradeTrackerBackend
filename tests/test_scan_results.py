"""扫描结果抽象类的单元测试"""

import unittest
import json
from datetime import datetime
from models.scan_interface import (
    StockInfo, ScanResult, ScanResultFactory,
    TD9ScanParameters, MACDScanParameters, LiftingScanParameters,
    TD9ScanResultItem, MACDScanResultItem, LiftingScanResultItem,
    merge_scan_results, compare_scan_results
)


class TestStockInfo(unittest.TestCase):
    """测试股票信息类"""
    
    def test_stock_info_creation(self):
        """测试股票信息创建"""
        stock = StockInfo(symbol="AAPL", market="us", name="苹果公司")
        self.assertEqual(stock.symbol, "AAPL")
        self.assertEqual(stock.market, "us")
        self.assertEqual(stock.name, "苹果公司")
        self.assertEqual(stock.display_name, "苹果公司(AAPL)")
    
    def test_stock_info_custom_display_name(self):
        """测试自定义显示名称"""
        stock = StockInfo(
            symbol="AAPL", 
            market="us", 
            name="苹果公司",
            display_name="Apple Inc.(AAPL)"
        )
        self.assertEqual(stock.display_name, "Apple Inc.(AAPL)")


class TestScanParameters(unittest.TestCase):
    """测试扫描参数类"""
    
    def test_td9_parameters(self):
        """测试TD9扫描参数"""
        params = TD9ScanParameters(
            scan_scope="all",
            market="us",
            timeframes=["daily", "weekly"],
            signal_type="buy"
        )
        self.assertEqual(params.scan_scope, "all")
        self.assertEqual(params.market, "us")
        self.assertEqual(params.timeframes, ["daily", "weekly"])
        self.assertEqual(params.signal_type, "buy")
        
        # 测试转换为字典
        params_dict = params.to_dict()
        self.assertIsInstance(params_dict, dict)
        self.assertEqual(params_dict['scan_scope'], "all")
    
    def test_macd_parameters(self):
        """测试MACD扫描参数"""
        params = MACDScanParameters(
            scan_scope="watchlist",
            timeframes=["daily"],
            lookback_days=30
        )
        self.assertEqual(params.lookback_days, 30)
        self.assertEqual(params.timeframes, ["daily"])
    
    def test_lifting_parameters(self):
        """测试底部抬升扫描参数"""
        params = LiftingScanParameters(
            scan_scope="watchlist",
            scan_period="最近2个月"
        )
        self.assertEqual(params.scan_period, "最近2个月")


class TestScanResultItems(unittest.TestCase):
    """测试扫描结果项类"""
    
    def setUp(self):
        """设置测试数据"""
        self.stock_info = StockInfo(symbol="AAPL", market="us", name="苹果公司")
    
    def test_td9_result_item(self):
        """测试TD9结果项"""
        signals = {
            "daily": {
                "buy_signals": [{"date": "2025-01-08", "price": 150.0}],
                "sell_signals": []
            }
        }
        item = TD9ScanResultItem(
            stock_info=self.stock_info,
            signals=signals,
            total_signals_count=1
        )
        
        self.assertEqual(item.get_signal_count(), 1)
        self.assertEqual(item.stock_info.symbol, "AAPL")
        
        # 测试转换为字典
        item_dict = item.to_dict()
        self.assertEqual(item_dict['symbol'], "AAPL")
        self.assertEqual(item_dict['total_signals_count'], 1)
    
    def test_macd_result_item(self):
        """测试MACD结果项"""
        timeframe_results = {
            "daily": {
                "divergences": {
                    "bearish_divergences": [],
                    "bullish_divergences": [{}]
                },
                "bearish_count": 0,
                "bullish_count": 1
            }
        }
        total_divergences = {"bearish": 0, "bullish": 1}
        
        item = MACDScanResultItem(
            stock_info=self.stock_info,
            timeframe_results=timeframe_results,
            total_divergences_count=total_divergences
        )
        
        signal_count = item.get_signal_count()
        self.assertEqual(signal_count['bullish'], 1)
        self.assertEqual(signal_count['bearish'], 0)
    
    def test_lifting_result_item(self):
        """测试底部抬升结果项"""
        lifting_region = {
            "start_date": "2025-07-10",
            "end_date": "2025-08-07",
            "window_gain": 2.69,
            "duration_days": 28
        }
        statistics = {"avg_gain": 2.69, "success_rate": 100.0}
        
        item = LiftingScanResultItem(
            stock_info=self.stock_info,
            last_lifting_region=lifting_region,
            total_regions=1,
            statistics=statistics
        )
        
        self.assertEqual(item.get_signal_count(), 1)
        self.assertEqual(item.last_lifting_region['window_gain'], 2.69)


class TestScanResult(unittest.TestCase):
    """测试扫描结果类"""
    
    def setUp(self):
        """设置测试数据"""
        self.stock_info = StockInfo(symbol="AAPL", market="us", name="苹果公司")
        self.td9_item = TD9ScanResultItem(
            stock_info=self.stock_info,
            signals={"daily": {"buy_signals": [], "sell_signals": []}},
            total_signals_count=2
        )
        self.params = TD9ScanParameters(scan_scope="watchlist")
    
    def test_scan_result_properties(self):
        """测试扫描结果属性"""
        result = ScanResult(
            result_items=[self.td9_item],
            total_scanned=100,
            scan_time=datetime(2025, 1, 8, 10, 0, 0),
            scan_parameters=self.params,
            scan_type="td9"
        )
        
        self.assertEqual(result.hit_count, 1)
        self.assertEqual(result.hit_rate, 1.0)
        self.assertEqual(result.total_scanned, 100)
        self.assertEqual(result.scan_type, "td9")
    
    def test_get_stocks_by_signal_count(self):
        """测试按信号数量筛选股票"""
        result = ScanResult(
            result_items=[self.td9_item],
            total_scanned=100,
            scan_time=datetime.now(),
            scan_parameters=self.params,
            scan_type="td9"
        )
        
        # 筛选信号数量>=2的股票
        filtered = result.get_stocks_by_signal_count(min_count=2)
        self.assertEqual(len(filtered), 1)
        
        # 筛选信号数量>=3的股票
        filtered = result.get_stocks_by_signal_count(min_count=3)
        self.assertEqual(len(filtered), 0)
    
    def test_to_dict(self):
        """测试转换为字典"""
        result = ScanResult(
            result_items=[self.td9_item],
            total_scanned=100,
            scan_time=datetime(2025, 1, 8, 10, 0, 0),
            scan_parameters=self.params,
            scan_type="td9"
        )
        
        result_dict = result.to_dict()
        self.assertIn('stocks_with_signals', result_dict)
        self.assertEqual(result_dict['total_scanned'], 100)
        self.assertEqual(result_dict['scan_time'], '2025-01-08 10:00:00')
    
    def test_to_json(self):
        """测试转换为JSON"""
        result = ScanResult(
            result_items=[self.td9_item],
            total_scanned=100,
            scan_time=datetime(2025, 1, 8, 10, 0, 0),
            scan_parameters=self.params,
            scan_type="td9"
        )
        
        json_str = result.to_json()
        self.assertIsInstance(json_str, str)
        
        # 验证可以解析回字典
        parsed = json.loads(json_str)
        self.assertEqual(parsed['total_scanned'], 100)


class TestScanResultFactory(unittest.TestCase):
    """测试扫描结果工厂类"""
    
    def test_create_td9_result(self):
        """测试创建TD9结果"""
        result_items = [
            {
                "symbol": "AAPL",
                "market": "us",
                "name": "苹果公司",
                "display_name": "苹果公司(AAPL)",
                "signals": {"daily": {"buy_signals": [], "sell_signals": []}},
                "total_signals_count": 0
            }
        ]
        scan_parameters = {"scan_scope": "watchlist", "timeframes": ["daily"]}
        
        result = ScanResultFactory.create_td9_result(
            result_items=result_items,
            total_scanned=100,
            scan_time=datetime.now(),
            scan_parameters=scan_parameters
        )
        
        self.assertEqual(result.scan_type, "td9")
        self.assertEqual(len(result.result_items), 1)
        self.assertIsInstance(result.result_items[0], TD9ScanResultItem)
    
    def test_from_dict(self):
        """测试从字典创建结果"""
        data = {
            "stocks_with_signals": [
                {
                    "symbol": "AAPL",
                    "market": "us",
                    "name": "苹果公司",
                    "signals": {"daily": {"buy_signals": [], "sell_signals": []}},
                    "total_signals_count": 0
                }
            ],
            "total_scanned": 100,
            "scan_time": "2025-01-08 10:00:00",
            "scan_parameters": {"scan_scope": "watchlist"}
        }
        
        result = ScanResultFactory.from_dict(data, "td9")
        self.assertEqual(result.scan_type, "td9")
        self.assertEqual(result.total_scanned, 100)
    
    def test_from_json(self):
        """测试从JSON创建结果"""
        data = {
            "stocks_with_signals": [],
            "total_scanned": 50,
            "scan_time": "2025-01-08 10:00:00",
            "scan_parameters": {"scan_scope": "all"}
        }
        json_str = json.dumps(data)
        
        result = ScanResultFactory.from_json(json_str, "td9")
        self.assertEqual(result.total_scanned, 50)


class TestUtilityFunctions(unittest.TestCase):
    """测试工具函数"""
    
    def setUp(self):
        """设置测试数据"""
        self.stock_info1 = StockInfo(symbol="AAPL", market="us", name="苹果公司")
        self.stock_info2 = StockInfo(symbol="MSFT", market="us", name="微软公司")
        
        self.item1 = TD9ScanResultItem(
            stock_info=self.stock_info1,
            signals={"daily": {"buy_signals": [], "sell_signals": []}},
            total_signals_count=1
        )
        self.item2 = TD9ScanResultItem(
            stock_info=self.stock_info2,
            signals={"daily": {"buy_signals": [], "sell_signals": []}},
            total_signals_count=2
        )
        
        self.params = TD9ScanParameters(scan_scope="watchlist")
    
    def test_merge_scan_results(self):
        """测试合并扫描结果"""
        result1 = ScanResult(
            result_items=[self.item1],
            total_scanned=50,
            scan_time=datetime(2025, 1, 8, 10, 0, 0),
            scan_parameters=self.params,
            scan_type="td9"
        )
        
        result2 = ScanResult(
            result_items=[self.item2],
            total_scanned=60,
            scan_time=datetime(2025, 1, 8, 11, 0, 0),
            scan_parameters=self.params,
            scan_type="td9"
        )
        
        merged = merge_scan_results(result1, result2)
        self.assertEqual(merged.hit_count, 2)
        self.assertEqual(merged.total_scanned, 110)
        self.assertEqual(merged.scan_time, datetime(2025, 1, 8, 11, 0, 0))  # 最新时间
    
    def test_compare_scan_results(self):
        """测试比较扫描结果"""
        result1 = ScanResult(
            result_items=[self.item1],
            total_scanned=50,
            scan_time=datetime(2025, 1, 8, 10, 0, 0),
            scan_parameters=self.params,
            scan_type="td9"
        )
        
        result2 = ScanResult(
            result_items=[self.item2],
            total_scanned=60,
            scan_time=datetime(2025, 1, 8, 11, 0, 0),
            scan_parameters=self.params,
            scan_type="td9"
        )
        
        comparison = compare_scan_results(result1, result2)
        self.assertEqual(comparison['result1_count'], 1)
        self.assertEqual(comparison['result2_count'], 1)
        self.assertEqual(len(comparison['common_stocks']), 0)
        self.assertEqual(len(comparison['only_in_result1']), 1)
        self.assertEqual(len(comparison['only_in_result2']), 1)


if __name__ == '__main__':
    unittest.main()
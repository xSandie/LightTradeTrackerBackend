#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票扫描命令基础抽象类

提供统一的扫描接口和执行流程，所有具体的扫描命令都应继承此类。
"""

import os
import sys
import logging
from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Dict, Any, Optional
from repositories.stock_repository import DailyStockRepository


# 添加项目根目录到路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
sys.path.insert(0, project_root)

try:
    from config.database import DatabaseManager
    from repositories.watchlist_repository import WatchlistRepository
    from repositories.a_stock_market_repository import AStockMarketRepository
    from services.stock_refresh_service import StockRefreshService
except ImportError as e:
    print(f"导入错误: {e}")
    print("请确保项目依赖已正确安装")
    raise


class BaseScanCommand(ABC):
    """股票扫描命令基础抽象类
    
    定义了所有扫描命令的通用接口和执行流程。
    具体的扫描命令需要继承此类并实现抽象方法。
    """
    
    def __init__(self):
        """初始化基础组件"""
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self.db_manager = DatabaseManager()
        self.watchlist_repo = WatchlistRepository(self.db_manager)
        self.a_stock_repo = AStockMarketRepository(self.db_manager)
        self.stock_repo = DailyStockRepository(self.db_manager)
        self.refresh_service = StockRefreshService(self.db_manager)
        self._setup_indicators()
    
    @abstractmethod
    def _setup_indicators(self) -> None:
        """设置特定的技术指标实例
        
        子类需要在此方法中初始化所需的技术指标对象。
        例如：self.indicator = PriceBelowMAIndicator()
        """
        pass
    
    @abstractmethod
    def _get_scan_parameters(self, **kwargs) -> Dict[str, Any]:
        """获取扫描参数
        
        Args:
            **kwargs: 扫描参数
            
        Returns:
            Dict[str, Any]: 格式化后的扫描参数字典
        """
        pass
    
    @abstractmethod
    def _scan_stocks(self, stocks: List[Dict[str, Any]], **kwargs) -> List[Any]:
        """执行具体的股票扫描逻辑
        
        Args:
            stocks: 待扫描的股票列表
            **kwargs: 扫描参数
            
        Returns:
            List[Any]: 扫描结果项列表
        """
        pass
    
    @abstractmethod
    def _create_scan_result(self, scan_items: List[Any], 
                           total_scanned: int, 
                           scan_parameters: Dict[str, Any]) -> Any:
        """创建扫描结果对象
        
        Args:
            scan_items: 扫描到的股票项目列表
            total_scanned: 总扫描股票数量
            scan_parameters: 扫描参数
            
        Returns:
            Any: 扫描结果对象
        """
        pass
    
    @abstractmethod
    def _print_results(self, scan_result: Any) -> None:
        """打印扫描结果
        
        Args:
            scan_result: 扫描结果对象
        """
        pass
    
    @abstractmethod
    def _save_results(self, scan_result: Any, output_file: str) -> None:
        """保存扫描结果到文件
        
        Args:
            scan_result: 扫描结果对象
            output_file: 输出文件路径
        """
        pass
    
    @abstractmethod
    def _generate_auto_output_path(self) -> str:
        """生成自动输出文件路径
        
        Returns:
            str: 自动生成的输出文件路径
        """
        pass

    def _should_skip_refresh(self, symbol: str, market: str) -> bool:
        """检查是否应该跳过数据刷新
        
        如果数据库中已有今天的数据或者本周五的数据（对于周末），则跳过刷新
        
        Args:
            symbol: 股票代码
            market: 市场
            
        Returns:
            bool: True表示应该跳过刷新，False表示需要刷新
        """
        try:
            from datetime import datetime, timedelta
            
            # 获取当前日期
            today = datetime.now().date()
            
            # 获取股票的最新数据日期
            latest_date = self.stock_repo.get_latest_date(symbol, market)
            
            if latest_date is None:
                # 没有数据，需要刷新
                return False
            
            # 如果最新数据就是今天，跳过刷新
            if latest_date >= today:
                return True
            
            # 检查是否是周末，如果是周末且有本周五的数据，也跳过刷新
            current_weekday = today.weekday()  # 0=Monday, 6=Sunday
            
            if current_weekday >= 5:  # 周六(5)或周日(6)
                # 计算本周五的日期
                days_since_friday = current_weekday - 4  # 4=Friday
                if current_weekday == 6:  # 如果是周日
                    days_since_friday = 2
                elif current_weekday == 5:  # 如果是周六
                    days_since_friday = 1
                
                friday_date = today - timedelta(days=days_since_friday)
                
                # 如果有本周五的数据，跳过刷新
                if latest_date >= friday_date:
                    return True
            
            # 其他情况需要刷新
            return False
            
        except Exception as e:
            self.logger.warning(f"检查数据状态失败 {symbol}:{market}: {str(e)}")
            # 出错时保守处理，进行刷新
            return False
    
    def execute(self, 
                source: Optional[str] = None,
                market: Optional[str] = None,
                refresh_data: bool = True,
                force_refresh_days: Optional[int] = None,
                output_file: Optional[str] = None,
                scan_scope: str = 'watchlist',
                **kwargs) -> Any:
        """执行扫描命令的模板方法
        
        这是主要的执行入口，定义了标准的扫描流程：
        1. 获取扫描参数
        2. 获取股票列表
        3. 刷新数据（可选）
        4. 执行扫描
        5. 创建结果
        6. 输出和保存结果
        
        Args:
            source: 自选股来源过滤
            market: 市场过滤
            refresh_data: 是否刷新数据
            force_refresh_days: 强制刷新指定天数范围内的数据。
                              - None: 默认增量刷新
                              - 0: 强制刷新所有历史数据
                              - >0: 强制刷新最近N天的数据（用于解决盘中数据不准确问题）
            output_file: 输出文件路径
            scan_scope: 扫描范围（'watchlist' 或 'all'）
            **kwargs: 其他扫描参数
            
        Returns:
            ScanResult: 扫描结果对象
        """
        # 1. 获取扫描参数
        scan_parameters = self._get_scan_parameters(
            source=source, market=market, refresh_data=refresh_data,
            force_refresh_days=force_refresh_days, 
            scan_scope=scan_scope, **kwargs
        )
        
        # 2. 获取股票列表
        stocks = self._get_stock_list(scan_scope, source, market)
        if not stocks:
            return self._create_empty_result(scan_parameters)
        
        # 3. 刷新数据
        if refresh_data:
            self._refresh_stock_data(stocks, force_refresh_days)
        
        # 4. 执行扫描
        scan_items = self._scan_stocks(stocks, **kwargs)
        
        # 5. 创建结果
        scan_result = self._create_scan_result(
            scan_items, len(stocks), scan_parameters
        )
        
        # 6. 输出和保存结果
        self._output_results(scan_result, output_file)
        
        return scan_result
    
    def _get_stock_list(self, scan_scope: str, 
                       source: Optional[str] = None, 
                       market: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取股票列表
        
        Args:
            scan_scope: 扫描范围（'watchlist' 或 'all'）
            source: 自选股来源过滤
            market: 市场过滤
            
        Returns:
            List[Dict[str, Any]]: 股票列表
        """
        if scan_scope == 'all':
            return self._get_all_stocks(market)
        else:
            return self._get_watchlist(source, market)
    
    def _get_watchlist(self, source: Optional[str] = None, 
                      market: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取自选股票列表
        
        Args:
            source: 自选股来源过滤
            market: 市场过滤
            
        Returns:
            List[Dict[str, Any]]: 自选股票列表
        """
        try:
            watchlist_items = self.watchlist_repo.get_watchlist(
                source=source, market=market, is_active=True
            )
            return [{
                'symbol': item.symbol,
                'market': item.market,
                'name': item.name or '',
                'source': item.source
            } for item in watchlist_items]
        except Exception as e:
            self.logger.error(f"获取自选股票列表失败: {str(e)}")
            return []
    
    def _get_all_stocks(self, market: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取全市场股票列表
        
        Args:
            market: 市场过滤
            
        Returns:
            List[Dict[str, Any]]: 全市场股票列表
        """
        try:
            a_stocks = self.a_stock_repo.get_all_stocks(is_active=True)
            stocks = []
            for stock in a_stocks:
                if market and market != 'cn':
                    continue
                stocks.append({
                    'symbol': stock.symbol,
                    'market': 'cn',
                    'name': stock.name or '',
                    'source': 'a_stock_market'
                })
            return stocks
        except Exception as e:
            self.logger.error(f"获取全市场股票列表失败: {str(e)}")
            return []
    
    def _refresh_stock_data(self, stocks: List[Dict[str, Any]], 
                           force_refresh_days: Optional[int] = None) -> None:
        """刷新股票数据
        
        Args:
            stocks: 股票列表
            force_refresh_days: 强制刷新指定天数范围内的数据
                              - None: 默认增量刷新
                              - 0: 强制刷新所有历史数据
                              - >0: 强制刷新最近N天的数据（用于解决盘中数据不准确问题）
        """
        print(f"\n刷新 {len(stocks)} 只股票的数据...")
        
        # 批量刷新
        stock_tuples = [(stock['symbol'], stock['market']) for stock in stocks]
        try:
            # 根据参数选择刷新模式
            if force_refresh_days is not None:
                if force_refresh_days == 0:
                    # 强制全量刷新
                    print("执行强制全量刷新")
                    self.refresh_service.batch_refresh_stocks(
                        stock_tuples, 
                        mode='full'
                    )
                else:
                    # 强制刷新指定天数范围内的数据
                    from datetime import datetime, timedelta
                    end_date = datetime.now().strftime('%Y-%m-%d')
                    start_date = (datetime.now() - timedelta(days=force_refresh_days)).strftime('%Y-%m-%d')
                    
                    print(f"强制刷新最近 {force_refresh_days} 天的数据 ({start_date} ~ {end_date})")
                    self.refresh_service.batch_refresh_stocks(
                        stock_tuples, 
                        mode='range',
                        start_date=start_date,
                        end_date=end_date
                    )
            else:
                # 默认增量刷新
                self.refresh_service.batch_refresh_stocks(
                    stock_tuples, 
                    mode='incremental'
                )
            
            print("数据刷新完成")
        except Exception as e:
            self.logger.error(f"批量刷新失败: {str(e)}")
    
    def _create_empty_result(self, scan_parameters: Dict[str, Any]) -> Any:
        """创建空的扫描结果
        
        Args:
            scan_parameters: 扫描参数
            
        Returns:
            Any: 空的扫描结果对象
        """
        return self._create_scan_result([], 0, scan_parameters)
    
    def _output_results(self, scan_result: Any, 
                       output_file: Optional[str] = None) -> None:
        """输出扫描结果（打印和保存）
        
        Args:
            scan_result: 扫描结果对象
            output_file: 输出文件路径，如果为None则不保存
        """
        # 打印结果
        self._print_results(scan_result)
        
        # 保存结果（如果指定了输出文件）
        if output_file:
            self._save_results(scan_result, output_file)
        else:
            auto_output_path = self._generate_auto_output_path()
            self._save_results(scan_result, auto_output_path)
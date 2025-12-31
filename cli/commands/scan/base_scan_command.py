#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票扫描命令基础抽象类

提供统一的扫描接口和执行流程，所有具体的扫描命令都应继承此类。
"""

import os
import sys
import time
import csv
import logging
from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Dict, Any, Optional
from repositories.stock_repository import DailyStockRepository
import pandas as pd


# 添加项目根目录到路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
sys.path.insert(0, project_root)

try:
    from config.database import DatabaseManager
    from repositories.tag_repository import TagRepository
    from repositories.a_stock_market_repository import AStockMarketRepository
    from repositories.us_stock_market_repository import USStockMarketRepository
    from services.stock_refresh_service import StockRefreshService
    from utils.data_fetcher import get_stock_data_smart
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
        self.tag_repo = TagRepository(self.db_manager)
        self.a_stock_repo = AStockMarketRepository(self.db_manager)
        self.us_stock_repo = USStockMarketRepository(self.db_manager)
        self.stock_repo = DailyStockRepository(self.db_manager)
        self.refresh_service = StockRefreshService(self.db_manager)
        self._setup_indicators()
    
    @classmethod
    def add_common_arguments(cls, parser):
        """添加通用的命令行参数
        
        Args:
            parser: argparse.ArgumentParser 实例
        """
        # 数据刷新相关参数
        parser.add_argument('--no-refresh', action='store_true',
                          help='不刷新数据，直接使用本地数据库中的数据')
        parser.add_argument('--force-refresh', type=int, nargs='?', const=0, metavar='N',
                          help='强制刷新数据。不带参数时刷新所有历史数据，带数字时刷新最近N天数据')
        
        # 输出相关参数
        parser.add_argument('-o', '--output', type=str,
                          help='输出文件路径（支持JSON和CSV格式）')
        parser.add_argument('--no-csv', action='store_true',
                          help='不生成CSV格式的输出文件')
        
        # 扫描范围参数
        parser.add_argument('--scan-scope', choices=['watchlist', 'all'], default='watchlist',
                          help='扫描范围：watchlist=自选股（默认），all=全市场')
        parser.add_argument('--source', type=str,
                          help='自选股来源过滤（仅在扫描自选股时有效）')
        parser.add_argument('--market', type=str,
                          help='市场过滤')
        
        # 刷新模式参数
        parser.add_argument('--slow-refresh', action='store_true',
                          help='启用慢刷新模式，每次请求前延迟10秒以避免API封禁')
    
    @classmethod
    def parse_common_arguments(cls, args):
        """解析通用的命令行参数
        
        Args:
            args: argparse.Namespace 对象
            
        Returns:
            Dict[str, Any]: 解析后的参数字典
        """
        # 处理数据刷新逻辑
        refresh_data = True
        force_refresh_days = None
        
        if args.no_refresh:
            refresh_data = False
        elif args.force_refresh is not None:
            refresh_data = True
            force_refresh_days = args.force_refresh
        
        return {
            'refresh_data': refresh_data,
            'force_refresh_days': force_refresh_days,
            'output_file': args.output,
            'output_csv': not args.no_csv,
            'scan_scope': args.scan_scope,
            'source': args.source,
            'market': args.market,
            'slow_refresh': args.slow_refresh
        }
    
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
    
    def _get_stock_data(self, symbol: str, market: str, 
                           start_date: Optional[str] = None, 
                           end_date: Optional[str] = None,
                           force_update: bool = False) -> pd.DataFrame:
        """获取股票数据
        
        Args:
            symbol: 股票代码
            market: 市场类型
            start_date: 开始日期
            end_date: 结束日期
            force_update: 是否强制更新数据
            
        Returns:
            pd.DataFrame: 股票数据
        """
        try:
            return get_stock_data_smart(symbol, market, start_date, end_date, force_update=force_update)
        except Exception as e:
            self.logger.error(f"获取股票数据失败: {symbol} ({market}), 错误: {str(e)}")
            return pd.DataFrame()
    
    def _scan_stocks_with_data(self, stocks: List[Dict[str, Any]], **kwargs) -> List[Any]:
        """执行股票扫描，负责数据获取和传递给indicator
        
        Args:
            stocks: 待扫描的股票列表
            **kwargs: 扫描参数
            
        Returns:
            List[Any]: 扫描结果项列表
        """
        scan_results = []
        
        for stock in stocks:
            try:
                # 获取股票数据
                data = self._get_stock_data(
                    stock['symbol'], 
                    stock['market'],
                    force_update=kwargs.get('force_update', False)
                )
                
                if data.empty:
                    self.logger.warning(f"股票 {stock['symbol']} 数据为空，跳过")
                    continue
                
                # 调用子类的扫描逻辑
                result = self._scan_single_stock(stock, data, **kwargs)
                if result is not None:
                    # 处理返回单个对象或列表的情况
                    if isinstance(result, list):
                        scan_results.extend(result)
                    else:
                        scan_results.append(result)
                    
            except Exception as e:
                self.logger.error(f"扫描股票 {stock['symbol']} 失败: {str(e)}")
                continue
        
        return scan_results
    
    @abstractmethod
    def _scan_single_stock(self, stock: Dict[str, Any], data: pd.DataFrame, **kwargs) -> Any:
        """扫描单只股票的逻辑
        
        Args:
            stock: 股票信息字典
            data: 股票数据DataFrame
            **kwargs: 扫描参数
            
        Returns:
            Any: 扫描结果项，如果不符合条件返回None
        """
        pass
    
    @abstractmethod
    def _scan_stocks(self, stocks: List[Dict[str, Any]], **kwargs) -> List[Any]:
        """执行具体的股票扫描逻辑（保留向后兼容）
        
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
                           scan_parameters: Any) -> Any:
        """创建扫描结果对象
        
        Args:
            scan_items: 扫描到的项目列表
            total_scanned: 总扫描数量
            scan_parameters: 扫描参数
            
        Returns:
            扫描结果对象
        """
        pass
    
    @abstractmethod
    def _get_csv_headers(self) -> List[str]:
        """获取CSV文件的列标题
        
        Returns:
            List[str]: CSV列标题列表
        """
        pass
    
    @abstractmethod
    def _format_csv_row(self, result_item: Any) -> List[Any]:
        """将结果项格式化为CSV行数据
        
        Args:
            result_item: 扫描结果项
            
        Returns:
            List[Any]: CSV行数据列表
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
    
    def _generate_auto_output_path(self) -> str:
        """生成自动输出文件路径
        
        Returns:
            str: 自动生成的输出文件路径
        """
        try:
            from config.settings import settings
            
            timestamp_format = getattr(
                getattr(settings, "export", None),
                "filename_timestamp_format",
                "%Y%m%d_%H%M%S"
            )
            timestamp = datetime.now().strftime(timestamp_format)
            
            class_name = self.__class__.__name__
            base_name = class_name
            for suffix in ("ScanCommand", "Scanner"):
                if base_name.endswith(suffix):
                    base_name = base_name[:-len(suffix)]
                    break
            
            snake_name_chars = []
            for index, ch in enumerate(base_name):
                if ch.isupper() and index > 0:
                    snake_name_chars.append("_")
                snake_name_chars.append(ch.lower())
            scan_name = "".join(snake_name_chars) or "scan"
            
            filename = f"{scan_name}_scan_results_{timestamp}.json"
            output_dir = settings.get_export_path()
            os.makedirs(output_dir, exist_ok=True)
            return str(output_dir / filename)
        except Exception:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"scan_results_{timestamp}.json"
            output_dir = os.path.join(os.getcwd(), "data", "exports")
            os.makedirs(output_dir, exist_ok=True)
            return os.path.join(output_dir, filename)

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
                slow_refresh: bool = False,
                output_csv: bool = True,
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
            slow_refresh: 是否启用慢刷新模式（默认False），启用后会在每次请求前延迟10秒
            output_csv: 是否同时输出CSV格式文件（默认True）
            **kwargs: 其他扫描参数
            
        Returns:
            ScanResult: 扫描结果对象
        """
        # 1. 获取扫描参数
        scan_parameters = self._get_scan_parameters(
            source=source, market=market, refresh_data=refresh_data,
            force_refresh_days=force_refresh_days, 
            scan_scope=scan_scope, slow_refresh=slow_refresh, **kwargs
        )
        
        # 2. 获取股票列表
        stocks = self._get_stock_list(scan_scope, source, market)
        if not stocks:
            return self._create_empty_result(scan_parameters)
        
        # 3. 刷新数据
        if refresh_data:
            self._refresh_stock_data(stocks, force_refresh_days, slow_refresh)
        
        # 4. 执行扫描
        scan_items = self._scan_stocks_with_data(stocks, **kwargs)
        
        # 5. 创建结果
        scan_result = self._create_scan_result(
            scan_items, len(stocks), scan_parameters
        )
        
        # 6. 输出和保存结果
        self._output_results(scan_result, output_file, output_csv)
        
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
        """获取自选股票列表 (通过 'Watchlist' 标签)
        
        Args:
            source: 暂不支持 (原自选股来源)
            market: 市场过滤
            
        Returns:
            List[Dict[str, Any]]: 自选股票列表
        """
        try:
            # 使用 'Watchlist' 标签获取股票
            stocks = self.tag_repo.get_stocks_by_tag('Watchlist')
            
            # 过滤市场
            if market:
                stocks = [s for s in stocks if s['market'].lower() == market.lower()]
            
            # 补充名称等信息 (可选，如果后续逻辑需要)
            # 这里简单返回 symbol 和 market，source 设为 default
            result = []
            for item in stocks:
                result.append({
                    'symbol': item['symbol'],
                    'market': item['market'],
                    'name': '', # 名称获取需要额外查询，暂时置空或后续优化
                    'source': 'tag:Watchlist'
                })
                
            return result
        except Exception as e:
            self.logger.error(f"获取自选股票列表失败: {str(e)}")
            return []
    
    def _get_all_stocks(self, market: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取全市场股票列表
        
        Args:
            market: 市场过滤 ('cn'=A股, 'us'=美股, None=所有市场)
            
        Returns:
            List[Dict[str, Any]]: 全市场股票列表
        """
        stocks = []
        
        try:
            # 获取A股数据
            if market is None or market == 'cn':
                a_stocks = self.a_stock_repo.get_all_stocks(is_active=True)
                for stock in a_stocks:
                    stocks.append({
                        'symbol': stock.symbol,
                        'market': 'cn',
                        'name': stock.name or '',
                        'source': 'a_stock_market'
                    })
            
            # 获取美股数据
            if market is None or market == 'us':
                us_stocks = self.us_stock_repo.get_all_stocks(is_active=True)
                for stock in us_stocks:
                    stocks.append({
                        'symbol': stock.symbol,
                        'market': 'us',
                        'name': stock.name or '',
                        'source': 'us_stock_market'
                    })
            
            return stocks
            
        except Exception as e:
            self.logger.error(f"获取全市场股票列表失败: {str(e)}")
            return []
    
    def _refresh_stock_data(self, stocks: List[Dict[str, Any]], 
                           force_refresh_days: Optional[int] = None,
                           slow_refresh: bool = False) -> None:
        """刷新股票数据
        
        Args:
            stocks: 股票列表
            force_refresh_days: 强制刷新指定天数范围内的数据
                              - None: 默认增量刷新
                              - 0: 强制刷新所有历史数据
                              - >0: 强制刷新最近N天的数据（用于解决盘中数据不准确问题）
            slow_refresh: 是否启用慢刷新模式，启用后会在每次请求前延迟10秒
        """
        refresh_mode_text = "慢刷新模式" if slow_refresh else "正常模式"
        print(f"\n刷新 {len(stocks)} 只股票的数据...（{refresh_mode_text}）")
        
        if slow_refresh:
            print("启用慢刷新模式，每次请求前将延迟10秒以避免API封禁")
        
        # 生成错误日志文件路径（使用配置文件）
        from config.settings import settings
        error_log_file = settings.get_error_log_path()
        
        # 如果是强制刷新，直接批量刷新
        if force_refresh_days is not None:
            stock_tuples = [(stock['symbol'], stock['market']) for stock in stocks]
            try:
                if force_refresh_days == 0:
                    # 强制全量刷新
                    print("执行强制全量刷新")
                    self.refresh_service.batch_refresh_stocks(
                        stock_tuples, 
                        mode='full',
                        slow_refresh=slow_refresh,
                        error_log_file=error_log_file
                    )
                else:
                    # 强制刷新指定天数范围内的数据
                    from datetime import timedelta
                    end_date = datetime.now().strftime('%Y-%m-%d')
                    start_date = (datetime.now() - timedelta(days=force_refresh_days)).strftime('%Y-%m-%d')
                    
                    print(f"强制刷新最近 {force_refresh_days} 天的数据 ({start_date} ~ {end_date})")
                    self.refresh_service.batch_refresh_stocks(
                        stock_tuples, 
                        mode='range',
                        start_date=start_date,
                        end_date=end_date,
                        slow_refresh=slow_refresh,
                        error_log_file=error_log_file
                    )
                
                print("数据刷新完成")
                if os.path.exists(error_log_file):
                    print(f"刷新错误日志已保存到: {error_log_file}")
            except Exception as e:
                self.logger.error(f"批量刷新失败: {str(e)}")
            return
        
        # 默认增量刷新，但需要检查每只股票是否需要跳过
        stocks_to_refresh = []
        skipped_count = 0
        
        for stock in stocks:
            symbol = stock['symbol']
            market = stock['market']
            
            # 检查是否应该跳过刷新
            if self._should_skip_refresh(symbol, market):
                skipped_count += 1
                continue
            
            stocks_to_refresh.append(stock)
        
        if skipped_count > 0:
            print(f"跳过 {skipped_count} 只股票的刷新（数据已是最新）")
        
        if stocks_to_refresh:
            stock_tuples = [(stock['symbol'], stock['market']) for stock in stocks_to_refresh]
            try:
                print(f"刷新 {len(stocks_to_refresh)} 只股票...")
                
                # 批量刷新（包含慢刷新和错误日志支持）
                self.refresh_service.batch_refresh_stocks(
                    stock_tuples, 
                    mode='incremental',
                    slow_refresh=slow_refresh,
                    error_log_file=error_log_file
                )
                
                print("数据刷新完成")
                if os.path.exists(error_log_file):
                    print(f"刷新错误日志已保存到: {error_log_file}")
            except Exception as e:
                self.logger.error(f"批量刷新失败: {str(e)}")
        else:
            print("所有股票数据都是最新的，无需刷新")
    
    def _create_empty_result(self, scan_parameters: Dict[str, Any]) -> Any:
        """创建空的扫描结果
        
        Args:
            scan_parameters: 扫描参数
            
        Returns:
            Any: 空的扫描结果对象
        """
        return self._create_scan_result([], 0, scan_parameters)
    
    def _save_results_to_csv(self, scan_result: Any, csv_file: str) -> None:
        """保存扫描结果到CSV文件
        
        Args:
            scan_result: 扫描结果对象
            csv_file: CSV输出文件路径
        """
        try:
            if not csv_file:
                self.logger.error("CSV文件路径为空")
                print("CSV文件路径为空")
                return
                
            # 确保目录存在
            csv_dir = os.path.dirname(csv_file)
            if csv_dir:  # 只有当目录路径不为空时才创建
                os.makedirs(csv_dir, exist_ok=True)
            
            # 如果没有结果项，创建空的CSV文件
            if not hasattr(scan_result, 'result_items') or not scan_result.result_items:
                with open(csv_file, 'w', encoding='utf-8', newline='') as f:
                    writer = csv.writer(f)
                    writer.writerow(['扫描时间', '扫描类型', '总扫描数量', '符合条件数量', '备注'])
                    writer.writerow([
                        scan_result.scan_time.strftime('%Y-%m-%d %H:%M:%S') if hasattr(scan_result, 'scan_time') else '',
                        getattr(scan_result, 'scan_type', ''),
                        getattr(scan_result, 'total_scanned', 0),
                        getattr(scan_result, 'hit_count', 0),
                        '未找到符合条件的股票'
                    ])
                print(f"\nCSV结果已保存到: {csv_file}")
                return
            
            # 使用子类实现的CSV格式化方法
            csv_headers = self._get_csv_headers()
            
            # 写入CSV文件
            with open(csv_file, 'w', encoding='utf-8', newline='') as f:
                writer = csv.writer(f)
                
                # 写入表头
                writer.writerow(csv_headers)
                
                # 写入数据行
                for item in scan_result.result_items:
                    row = self._format_csv_row(item)
                    writer.writerow(row)
            
            print(f"\nCSV结果已保存到: {csv_file}")
            
        except Exception as e:
            self.logger.error(f"保存CSV结果失败: {str(e)}")
            print(f"保存CSV结果失败: {str(e)}")
    
    def _generate_auto_csv_output_path(self) -> str:
        """生成自动CSV输出文件路径
        
        Returns:
            str: 自动生成的CSV输出文件路径
        """
        # 获取原始输出路径并替换扩展名为.csv
        original_path = self._generate_auto_output_path()
        base_path = os.path.splitext(original_path)[0]
        return f"{base_path}.csv"
    
    def _output_results(self, scan_result: Any, 
                       output_file: Optional[str] = None,
                       output_csv: bool = True) -> None:
        """输出扫描结果（打印和保存）
        
        Args:
            scan_result: 扫描结果对象
            output_file: 输出文件路径，如果为None则不保存
            output_csv: 是否同时输出CSV格式文件
        """
        # 打印结果
        self._print_results(scan_result)
        
        # 保存结果（如果指定了输出文件）
        if output_file:
            # 保存原始格式（JSON）
            self._save_results(scan_result, output_file)
            
            # 同时保存CSV格式（如果启用）
            if output_csv:
                csv_file = os.path.splitext(output_file)[0] + '.csv'
                self._save_results_to_csv(scan_result, csv_file)
        else:
            # 自动生成输出路径
            auto_output_path = self._generate_auto_output_path()
            self._save_results(scan_result, auto_output_path)
            
            # 自动生成CSV输出路径（如果启用）
            if output_csv:
                auto_csv_path = self._generate_auto_csv_output_path()
                self._save_results_to_csv(scan_result, auto_csv_path)

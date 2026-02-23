"""股票数据刷新服务

提供股票数据的增量更新和全量刷新功能。
"""

import logging
from datetime import datetime, date, timedelta
from typing import List, Optional, Dict, Any, Tuple
import pandas as pd
import time
import csv
import os

from config.database import DatabaseManager
from repositories.stock_repository import DailyStockRepository
from services.data_service import DataService
from utils.data_fetcher import get_stock_data_smart, fetch_stock_data_with_date_range
from core.models import DailyStockDataDTO
from core.exceptions import DataNotFoundError, DataValidationError


class StockRefreshService:
    """股票数据刷新服务类
    
    负责股票数据的获取、验证和更新操作
    """
    
    def __init__(self, db_manager: DatabaseManager = None):
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        
        # 如果没有提供db_manager，使用全局实例
        if db_manager is None:
            from config.database import db_manager as global_db_manager
            self.db_manager = global_db_manager
        else:
            self.db_manager = db_manager
            
        self.stock_repo = DailyStockRepository(self.db_manager)
        self.data_service = DataService()
    
    def refresh_stock_data(self, 
                          symbol: str, 
                          market: str, 
                          mode: str = 'incremental',
                          days_back: int = 30,
                          start_date: Optional[str] = None,
                          end_date: Optional[str] = None,
                          slow_refresh: bool = False) -> Dict[str, Any]:
        """刷新指定股票的数据
        
        Args:
            symbol: 股票代码
            market: 市场代码 ('us', 'hk', 'cn')
            mode: 刷新模式 ('incremental' 增量更新, 'full' 全量更新, 'range' 指定日期范围)
            days_back: 增量更新时，如果没有历史数据则向前追溯的天数
            start_date: 指定开始日期 (可选，格式: 'YYYY-MM-DD')
            end_date: 指定结束日期 (可选，格式: 'YYYY-MM-DD')
            slow_refresh: 是否启用慢刷新模式，每次请求前延迟10秒
            
        Returns:
            Dict[str, Any]: 刷新结果统计
        """
        self.logger.info(f"开始刷新股票数据: {symbol} ({market}), 模式: {mode}")
        
        result = {
            'symbol': symbol,
            'market': market,
            'mode': mode,
            'success': False,
            'records_added': 0,
            'records_updated': 0,
            'latest_date': None,
            'message': '',
            'start_time': datetime.now(),
            'end_time': None
        }
        
        try:
            # 慢刷新模式：在开始处理前等待10秒
            if slow_refresh:
                self.logger.debug(f"慢刷新模式：等待10秒后开始处理 {symbol} ({market})")
                time.sleep(5)
            
            # 1. 确定数据获取的日期范围
            if mode == 'range' and (start_date or end_date):
                if not start_date and end_date and days_back is not None:
                    try:
                        end_dt = datetime.strptime(end_date, '%Y-%m-%d').date()
                        start_dt = end_dt - timedelta(days=days_back)
                        start_date = start_dt.strftime('%Y-%m-%d')
                    except Exception:
                        pass
                fetch_start_date = start_date
                fetch_end_date = end_date
            else:
                # 使用传统的起始日期确定逻辑
                fetch_start_date = self._determine_start_date(symbol, market, mode, days_back)
                fetch_end_date = end_date  # 可能为None
                
                # 检查是否需要跳过更新
                if fetch_start_date == 'SKIP_UPDATE':
                    result.update({
                        'success': True,
                        'message': '数据已是最新，跳过更新'
                    })
                    self.logger.info(f"股票 {symbol} ({market}) 数据已是最新，跳过更新")
                    return result
            
            # 2. 获取股票数据
            force_update = (mode == 'full')
            df = self._fetch_stock_data(symbol, market, fetch_start_date, fetch_end_date, force_update=force_update)
            
            if df is None or df.empty:
                result['message'] = '未获取到股票数据'
                self.logger.warning(f"未获取到股票数据: {symbol} ({market})")
                return result
            
            # 3. 数据验证和清理
            df_cleaned = self._validate_and_clean_data(df)
            
            if df_cleaned.empty:
                result['message'] = '数据验证失败，无有效数据'
                self.logger.warning(f"数据验证失败: {symbol} ({market})")
                return result
            
            # 4. 转换为DTO并保存到数据库
            saved_count, updated_count = self._save_to_database(df_cleaned, symbol, market)
            
            # 5. 更新结果
            result.update({
                'success': True,
                'records_added': saved_count - updated_count,
                'records_updated': updated_count,
                'latest_date': df_cleaned['date'].max().strftime('%Y-%m-%d'),
                'message': f'成功刷新数据，新增 {saved_count - updated_count} 条，更新 {updated_count} 条'
            })
            
            self.logger.info(f"股票数据刷新完成: {symbol} ({market}), 新增: {saved_count - updated_count}, 更新: {updated_count}")
            
        except Exception as e:
            result['message'] = f'刷新失败: {str(e)}'
            self.logger.error(f"股票数据刷新失败: {symbol} ({market}), 错误: {str(e)}")
            
        finally:
            result['end_time'] = datetime.now()
            result['duration_seconds'] = (result['end_time'] - result['start_time']).total_seconds()
        
        return result
    
    def batch_refresh_stocks(self, 
                           stock_list: List[Tuple[str, str]], 
                           mode: str = 'incremental',
                           days_back: int = 30,
                           start_date: Optional[str] = None,
                           end_date: Optional[str] = None,
                           slow_refresh: bool = False,
                           error_log_file: Optional[str] = None) -> List[Dict[str, Any]]:
        """批量刷新多只股票的数据
        
        Args:
            stock_list: 股票列表，每个元素为 (symbol, market) 元组
            mode: 刷新模式 ('incremental', 'full', 'range')
            days_back: 增量更新时，如果没有历史数据则向前追溯的天数
            start_date: 指定开始日期 (可选，格式: 'YYYY-MM-DD')
            end_date: 指定结束日期 (可选，格式: 'YYYY-MM-DD')
            slow_refresh: 是否启用慢刷新模式，每次请求前延迟10秒
            error_log_file: 错误日志文件路径，用于保存刷新失败的股票信息
            
        Returns:
            List[Dict[str, Any]]: 每只股票的刷新结果
        """
        refresh_mode_desc = f"{mode}{'(慢刷新)' if slow_refresh else ''}"
        self.logger.info(f"开始批量刷新 {len(stock_list)} 只股票，模式: {refresh_mode_desc}")
        
        results = []
        success_count = 0
        failed_stocks = []  # 用于记录失败的股票
        
        for symbol, market in stock_list:
            try:
                result = self.refresh_stock_data(
                    symbol, market, mode, days_back, start_date, end_date, slow_refresh
                )
                results.append(result)
                
                if result['success']:
                    success_count += 1
                else:
                    # 记录失败的股票
                    failed_stocks.append({
                        'symbol': symbol,
                        'market': market,
                        'error': result.get('message', '未知错误'),
                        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    })
                    
            except Exception as e:
                error_msg = str(e)
                self.logger.error(f"批量刷新失败: {symbol} ({market}), 错误: {error_msg}")
                
                # 记录失败的股票
                failed_stocks.append({
                    'symbol': symbol,
                    'market': market,
                    'error': error_msg,
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                })
                
                results.append({
                    'symbol': symbol,
                    'market': market,
                    'success': False,
                    'message': f'刷新失败: {error_msg}'
                })
        
        # 如果有失败的股票且指定了错误日志文件，写入CSV文件
        if failed_stocks and error_log_file:
            self._write_error_log_csv(failed_stocks, error_log_file)
        
        self.logger.info(f"批量刷新完成，成功: {success_count}/{len(stock_list)}")
        return results
    
    def refresh_existing_stocks_to_latest(self, 
                                        max_days_behind: int = 1,
                                        markets: Optional[List[str]] = None) -> Dict[str, Any]:
        """刷新有日线数据的股票到最新状态
        
        Args:
            max_days_behind: 最大允许落后天数，超过此天数的股票将被刷新
            markets: 指定要刷新的市场列表，如果为None则刷新所有市场
            
        Returns:
            Dict[str, Any]: 刷新结果统计
        """
        self.logger.info(f"开始刷新有数据的股票到最新状态，最大落后天数: {max_days_behind}")
        
        result = {
            'success': False,
            'total_stocks_checked': 0,
            'stocks_need_refresh': 0,
            'stocks_refreshed': 0,
            'refresh_results': [],
            'errors': [],
            'start_time': datetime.now(),
            'end_time': None
        }
        
        try:
            # 1. 获取所有市场
            if markets is None:
                markets = self.stock_repo.get_markets()
            
            self.logger.info(f"将检查市场: {markets}")
            
            # 2. 收集需要刷新的股票
            stocks_to_refresh = []
            today = date.today()
            
            for market in markets:
                try:
                    # 获取该市场的所有股票代码
                    symbols = self.stock_repo.get_symbols_by_market(market)
                    self.logger.info(f"市场 {market} 有 {len(symbols)} 只股票")
                    
                    for symbol in symbols:
                        result['total_stocks_checked'] += 1
                        
                        try:
                            # 获取最新日期
                            latest_date = self.stock_repo.get_latest_date(symbol, market)
                            
                            if latest_date:
                                days_behind = (today - latest_date).days
                                
                                # 如果数据落后超过指定天数，加入刷新列表
                                if days_behind > max_days_behind:
                                    stocks_to_refresh.append((symbol, market, days_behind))
                                    result['stocks_need_refresh'] += 1
                                    self.logger.debug(f"股票 {symbol} ({market}) 数据落后 {days_behind} 天，需要刷新")
                            
                        except Exception as e:
                            error_msg = f"检查股票 {symbol} ({market}) 状态失败: {str(e)}"
                            self.logger.warning(error_msg)
                            result['errors'].append(error_msg)
                            
                except Exception as e:
                    error_msg = f"获取市场 {market} 股票列表失败: {str(e)}"
                    self.logger.error(error_msg)
                    result['errors'].append(error_msg)
            
            self.logger.info(f"检查完成，共 {result['total_stocks_checked']} 只股票，其中 {result['stocks_need_refresh']} 只需要刷新")
            
            # 3. 批量刷新需要更新的股票
            if stocks_to_refresh:
                self.logger.info(f"开始刷新 {len(stocks_to_refresh)} 只股票")
                
                # 准备股票列表（去掉days_behind信息）
                stock_list = [(symbol, market) for symbol, market, _ in stocks_to_refresh]
                
                # 使用增量模式刷新，从最新日期的下一天开始获取数据
                refresh_results = self.batch_refresh_stocks(
                    stock_list=stock_list,
                    mode='incremental',
                    days_back=7  # 仅在没有历史数据时使用的回溯天数
                )
                
                result['refresh_results'] = refresh_results
                
                # 统计成功刷新的股票数量
                result['stocks_refreshed'] = sum(1 for r in refresh_results if r.get('success', False))
                
                self.logger.info(f"刷新完成，成功刷新 {result['stocks_refreshed']}/{len(stocks_to_refresh)} 只股票")
            else:
                self.logger.info("所有股票数据都是最新的，无需刷新")
            
            result['success'] = True
            
        except Exception as e:
            error_msg = f"刷新有数据股票失败: {str(e)}"
            self.logger.error(error_msg)
            result['errors'].append(error_msg)
            
        finally:
            result['end_time'] = datetime.now()
            result['duration_seconds'] = (result['end_time'] - result['start_time']).total_seconds()
        
        return result
    
    def get_refresh_status(self, symbol: str, market: str) -> Dict[str, Any]:
        """获取股票数据的刷新状态
        
        Args:
            symbol: 股票代码
            market: 市场代码
            
        Returns:
            Dict[str, Any]: 数据状态信息
        """
        try:
            # 获取数据摘要
            summary = self.stock_repo.get_data_summary(symbol, market)
            
            if not summary['has_data']:
                return {
                    'symbol': symbol,
                    'market': market,
                    'has_data': False,
                    'message': '暂无数据'
                }
            
            # 计算数据新鲜度
            latest_date = summary['latest_date']
            today = date.today()
            days_behind = (today - latest_date).days if latest_date else None
            
            # 判断是否需要更新
            needs_update = days_behind is not None and days_behind > 1
            
            return {
                'symbol': symbol,
                'market': market,
                'has_data': True,
                'total_records': summary['total_records'],
                'date_range': summary['date_range'],
                'latest_date': latest_date.strftime('%Y-%m-%d') if latest_date else None,
                'days_behind': days_behind,
                'needs_update': needs_update,
                'data_quality': 'good' if days_behind is not None and days_behind <= 1 else 'stale'
            }
            
        except Exception as e:
            self.logger.error(f"获取刷新状态失败: {symbol} ({market}), 错误: {str(e)}")
            return {
                'symbol': symbol,
                'market': market,
                'has_data': False,
                'error': str(e)
            }
    
    def _determine_start_date(self, 
                             symbol: str, 
                             market: str, 
                             mode: str, 
                             days_back: int) -> Optional[str]:
        """确定数据获取的起始日期"""
        if mode == 'full':
            try:
                from config.settings import settings
                if settings.data_source.default_source == "yfinance":
                    return "2000-01-01"
            except Exception:
                pass
            return None
        
        # 增量更新模式
        try:
            latest_date = self.stock_repo.get_latest_date(symbol, market)
            if latest_date:
                today = date.today()
                days_behind = (today - latest_date).days
                
                # 如果数据已经是最新的（今天的数据），跳过更新
                if days_behind == 0:
                    self.logger.debug(f"股票 {symbol} ({market}) 数据已是最新，跳过更新")
                    return 'SKIP_UPDATE'  # 返回特殊标记表示跳过更新
                
                # 从最新日期的下一天开始，避免重复获取数据
                start_date = latest_date + timedelta(days=1)
                return start_date.strftime('%Y-%m-%d')
            else:
                # 如果没有历史数据，获取最近一段时间的数据
                start_date = date.today() - timedelta(days=days_back * 2)
                return start_date.strftime('%Y-%m-%d')
                
        except Exception as e:
            self.logger.warning(f"确定起始日期失败: {symbol} ({market}), 错误: {str(e)}")
            # 默认获取最近一段时间的数据
            start_date = date.today() - timedelta(days=days_back)
            return start_date.strftime('%Y-%m-%d')
    
    def _fetch_stock_data(self, 
                         symbol: str, 
                         market: str, 
                         start_date: Optional[str] = None,
                         end_date: Optional[str] = None,
                         force_update: bool = False) -> Optional[pd.DataFrame]:
        """获取股票数据
        
        Args:
            symbol: 股票代码
            market: 市场代码
            start_date: 开始日期 (可选，格式: 'YYYY-MM-DD')
            end_date: 结束日期 (可选，格式: 'YYYY-MM-DD')
            
        Returns:
            Optional[pd.DataFrame]: 股票数据，如果获取失败则返回None
        """
        try:
            self.logger.debug(f"获取股票数据: {symbol} ({market}), 日期范围: {start_date} ~ {end_date}")
            
            # 优先使用新的日期范围获取方法
            if start_date or end_date:
                df = fetch_stock_data_with_date_range(
                    symbol=symbol, 
                    market=market, 
                    start_date=start_date,
                    end_date=end_date
                )
            else:
                # 如果没有指定日期范围，使用原有的智能获取方法
                df = get_stock_data_smart(symbol, market, start_date, end_date, force_update=force_update)
            
            if df is not None and not df.empty:
                if 'date' not in df.columns:
                    df = df.reset_index()
                    if 'date' not in df.columns:
                        df = df.rename(columns={df.columns[0]: 'date'})
                start_date_log = df['date'].min()
                end_date_log = df['date'].max()
                self.logger.debug(f"成功获取 {len(df)} 条数据，日期范围: {start_date_log} ~ {end_date_log}")
                return df
            else:
                self.logger.warning(f"未获取到数据: {symbol} ({market})")
                return None
                
        except Exception as e:
            self.logger.error(f"获取股票数据失败: {symbol} ({market}), 错误: {str(e)}")
            return None
    
    def _validate_and_clean_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """验证和清理数据"""
        try:
            # 使用数据服务的验证方法
            if not self.data_service.validate_stock_data(df):
                raise DataValidationError("数据格式验证失败")
            
            # 使用数据服务的清理方法
            df_cleaned = self.data_service.clean_stock_data(df)
            
            # 去重（基于日期）
            df_cleaned = df_cleaned.drop_duplicates(subset=['date'], keep='last')
            
            # 按日期排序
            df_cleaned = df_cleaned.sort_values('date')
            
            self.logger.debug(f"数据清理完成，有效数据: {len(df_cleaned)} 条")
            return df_cleaned
            
        except Exception as e:
            self.logger.error(f"数据验证和清理失败: {str(e)}")
            return pd.DataFrame()
    
    def _save_to_database(self, 
                         df: pd.DataFrame, 
                         symbol: str, 
                         market: str) -> Tuple[int, int]:
        """保存数据到数据库
        
        Returns:
            Tuple[int, int]: (总保存数量, 更新数量)
        """
        try:
            # 转换为DTO列表
            stock_data_list = self.data_service.dataframe_to_stock_dto_list(df, symbol, market)
            
            # 统计更新数量（检查哪些记录已存在）
            updated_count = 0
            for dto in stock_data_list:
                existing = self.stock_repo.get_stock_data(
                    symbol=symbol, 
                    market=market, 
                    start_date=dto.date, 
                    end_date=dto.date
                )
                if existing:
                    updated_count += 1
            
            # 保存数据
            saved_records = self.stock_repo.save_stock_data(stock_data_list)
            
            return len(saved_records), updated_count
            
        except Exception as e:
            self.logger.error(f"保存数据到数据库失败: {str(e)}")
            raise
    
    def _write_error_log_csv(self, failed_stocks: List[Dict[str, Any]], error_log_file: str) -> None:
        """将刷新失败的股票信息写入CSV文件
        
        Args:
            failed_stocks: 失败的股票列表，每个元素包含symbol, market, error, timestamp
            error_log_file: CSV文件路径
        """
        try:
            # 确保目录存在
            os.makedirs(os.path.dirname(error_log_file), exist_ok=True)
            
            # 检查文件是否存在，如果不存在则写入表头
            file_exists = os.path.exists(error_log_file)
            
            with open(error_log_file, 'a', newline='', encoding='utf-8') as csvfile:
                fieldnames = ['timestamp', 'symbol', 'market', 'error']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                
                # 如果文件不存在，写入表头
                if not file_exists:
                    writer.writeheader()
                
                # 写入失败的股票数据
                for stock in failed_stocks:
                    writer.writerow({
                        'timestamp': stock['timestamp'],
                        'symbol': stock['symbol'],
                        'market': stock['market'],
                        'error': stock['error']
                    })
            
            self.logger.info(f"已将 {len(failed_stocks)} 条错误记录写入CSV文件: {error_log_file}")
            
        except Exception as e:
            self.logger.error(f"写入错误日志CSV文件失败: {str(e)}")

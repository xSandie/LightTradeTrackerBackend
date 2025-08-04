"""股票数据刷新服务

提供股票数据的增量更新和全量刷新功能。
"""

import logging
from datetime import datetime, date, timedelta
from typing import List, Optional, Dict, Any, Tuple
import pandas as pd

from config.database import DatabaseManager
from repositories.stock_repository import DailyStockRepository
from services.data_service import DataService
from utils.data_fetcher import get_stock_data_smart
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
                          days_back: int = 30) -> Dict[str, Any]:
        """刷新指定股票的数据
        
        Args:
            symbol: 股票代码
            market: 市场代码 ('us', 'hk', 'cn')
            mode: 刷新模式 ('incremental' 增量更新, 'full' 全量更新)
            days_back: 增量更新时向前追溯的天数
            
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
            # 1. 确定数据获取的起始日期
            start_date = self._determine_start_date(symbol, market, mode, days_back)
            
            # 2. 获取股票数据
            df = self._fetch_stock_data(symbol, market, start_date)
            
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
                           days_back: int = 30) -> List[Dict[str, Any]]:
        """批量刷新多只股票的数据
        
        Args:
            stock_list: 股票列表，每个元素为 (symbol, market) 元组
            mode: 刷新模式
            days_back: 增量更新时向前追溯的天数
            
        Returns:
            List[Dict[str, Any]]: 每只股票的刷新结果
        """
        self.logger.info(f"开始批量刷新 {len(stock_list)} 只股票")
        
        results = []
        success_count = 0
        
        for symbol, market in stock_list:
            try:
                result = self.refresh_stock_data(symbol, market, mode, days_back)
                results.append(result)
                
                if result['success']:
                    success_count += 1
                    
            except Exception as e:
                self.logger.error(f"批量刷新失败: {symbol} ({market}), 错误: {str(e)}")
                results.append({
                    'symbol': symbol,
                    'market': market,
                    'success': False,
                    'message': f'刷新失败: {str(e)}'
                })
        
        self.logger.info(f"批量刷新完成，成功: {success_count}/{len(stock_list)}")
        return results
    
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
            return None  # 全量更新，不指定起始日期
        
        # 增量更新模式
        try:
            latest_date = self.stock_repo.get_latest_date(symbol, market)
            if latest_date:
                # 从最新日期前几天开始，确保数据连续性
                start_date = latest_date - timedelta(days=days_back)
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
                         start_date: Optional[str] = None) -> Optional[pd.DataFrame]:
        """获取股票数据"""
        try:
            self.logger.debug(f"获取股票数据: {symbol} ({market}), 起始日期: {start_date}")
            
            # 使用现有的数据获取工具
            df = get_stock_data_smart(symbol, market, start_date=start_date)
            
            if df is not None and not df.empty:
                self.logger.debug(f"成功获取 {len(df)} 条数据")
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
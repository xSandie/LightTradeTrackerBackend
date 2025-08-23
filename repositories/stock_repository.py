#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票数据仓储类

实现股票数据的具体数据访问逻辑，包括股票数据的存储、查询、
更新和删除操作，以及特定的业务查询方法。
"""

from datetime import datetime, date
from typing import List, Optional, Dict, Any, Tuple
import logging
import pandas as pd

from sqlalchemy import and_, or_, desc, asc, func
from sqlalchemy.exc import SQLAlchemyError, IntegrityError

from repositories.base_repository import BaseRepository
from core.models import DailyStockData, DailyStockDataDTO, Watchlist, AStockMarket
from core.exceptions import (
    DatabaseError, DatabaseQueryError, DatabaseIntegrityError,
    DataNotFoundError, DataValidationError
)
from config.database import DatabaseManager

logger = logging.getLogger(__name__)


class DailyStockRepository(BaseRepository[DailyStockData]):
    """日线股票数据仓储类"""
    
    def __init__(self, db_manager: DatabaseManager):
        super().__init__(db_manager, DailyStockData)
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    def get_table_name(self) -> str:
        """获取表名"""
        return 'stock_data'
    
    def save_stock_data(self, stock_data_list: List[DailyStockDataDTO]) -> List[DailyStockData]:
        """批量保存股票数据"""
        if not stock_data_list:
            return []
        
        try:
            # 转换DTO为模型
            stock_models = [dto.to_model() for dto in stock_data_list]
            
            with self.get_session() as session:
                # 使用批量插入或更新策略
                saved_models = []
                
                for model in stock_models:
                    # 检查是否已存在
                    existing = session.query(DailyStockData).filter(
                        and_(
                            DailyStockData.symbol == model.symbol,
                            DailyStockData.market == model.market,
                            DailyStockData.date == model.date
                        )
                    ).first()
                    
                    if existing:
                        # 更新现有记录
                        existing.open = model.open
                        existing.high = model.high
                        existing.low = model.low
                        existing.close = model.close
                        existing.volume = model.volume
                        existing.adj_close = model.adj_close
                        existing.turnover = model.turnover
                        existing.updated_at = datetime.now()
                        saved_models.append(existing)
                    else:
                        # 插入新记录
                        session.add(model)
                        saved_models.append(model)
                
                session.commit()
                
                # 刷新所有模型以获取最新数据
                for model in saved_models:
                    session.refresh(model)
                
                self.logger.info(f"Saved {len(saved_models)} stock data records")
                return saved_models
                
        except IntegrityError as e:
            self.logger.error(f"Integrity error saving stock data: {e}")
            raise DatabaseIntegrityError(f"Data integrity violation: {str(e)}") from e
        except SQLAlchemyError as e:
            self.logger.error(f"Database error saving stock data: {e}")
            raise DatabaseQueryError(f"Failed to save stock data: {str(e)}") from e
    
    def get_stock_data(self, 
                      symbol: str, 
                      market: str,
                      start_date: Optional[str] = None,
                      end_date: Optional[str] = None,
                      limit: Optional[int] = None) -> List[DailyStockData]:
        """获取股票数据"""
        try:
            with self.get_session() as session:
                query = session.query(DailyStockData).filter(
                    and_(
                        DailyStockData.symbol == symbol,
                        DailyStockData.market == market
                    )
                )
                
                # 添加日期范围过滤
                if start_date:
                    start_dt = datetime.strptime(start_date, '%Y-%m-%d').date()
                    query = query.filter(DailyStockData.date >= start_dt)
                
                if end_date:
                    end_dt = datetime.strptime(end_date, '%Y-%m-%d').date()
                    query = query.filter(DailyStockData.date <= end_dt)
                
                # 按日期排序
                query = query.order_by(asc(DailyStockData.date))
                
                # 应用限制
                if limit:
                    query = query.limit(limit)
                
                stock_data = query.all()
                self.logger.debug(f"Retrieved {len(stock_data)} records for {symbol}:{market}")
                return stock_data
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error getting stock data: {e}")
            raise DatabaseQueryError(f"Failed to get stock data: {str(e)}") from e
    
    def get_latest_date(self, symbol: str, market: str) -> Optional[date]:
        """获取指定股票的最新日期"""
        try:
            with self.get_session() as session:
                result = session.query(func.max(DailyStockData.date)).filter(
                    and_(
                        DailyStockData.symbol == symbol,
                        DailyStockData.market == market
                    )
                ).scalar()
                
                self.logger.debug(f"Latest date for {symbol}:{market}: {result}")
                return result
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error getting latest date: {e}")
            raise DatabaseQueryError(f"Failed to get latest date: {str(e)}") from e
    
    def get_date_range(self, symbol: str, market: str) -> Tuple[Optional[date], Optional[date]]:
        """获取指定股票的日期范围"""
        try:
            with self.get_session() as session:
                result = session.query(
                    func.min(DailyStockData.date),
                    func.max(DailyStockData.date)
                ).filter(
                    and_(
                        DailyStockData.symbol == symbol,
                        DailyStockData.market == market
                    )
                ).first()
                
                min_date, max_date = result if result else (None, None)
                self.logger.debug(f"Date range for {symbol}:{market}: {min_date} to {max_date}")
                return min_date, max_date
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error getting date range: {e}")
            raise DatabaseQueryError(f"Failed to get date range: {str(e)}") from e
    
    def delete_stock_data(self, 
                         symbol: str, 
                         market: str,
                         start_date: Optional[str] = None,
                         end_date: Optional[str] = None) -> int:
        """删除股票数据"""
        try:
            with self.get_session() as session:
                query = session.query(DailyStockData).filter(
                    and_(
                        DailyStockData.symbol == symbol,
                        DailyStockData.market == market
                    )
                )
                
                # 添加日期范围过滤
                if start_date:
                    start_dt = datetime.strptime(start_date, '%Y-%m-%d').date()
                    query = query.filter(DailyStockData.date >= start_dt)
                
                if end_date:
                    end_dt = datetime.strptime(end_date, '%Y-%m-%d').date()
                    query = query.filter(DailyStockData.date <= end_dt)
                
                deleted_count = query.delete()
                session.commit()
                
                self.logger.info(f"Deleted {deleted_count} records for {symbol}:{market}")
                return deleted_count
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error deleting stock data: {e}")
            raise DatabaseQueryError(f"Failed to delete stock data: {str(e)}") from e
    
    def get_ohlcv_dataframe(self, 
                           symbol: str, 
                           market: str,
                           start_date: Optional[str] = None,
                           end_date: Optional[str] = None) -> pd.DataFrame:
        """获取OHLCV数据并转换为DataFrame"""
        try:
            stock_data = self.get_stock_data(symbol, market, start_date, end_date)
            
            if not stock_data:
                self.logger.warning(f"No data found for {symbol}:{market}")
                return pd.DataFrame()
            
            # 转换为DataFrame
            data_list = []
            for record in stock_data:
                data_list.append({
                    'date': record.date,
                    'open': float(record.open) if record.open else None,
                    'high': float(record.high) if record.high else None,
                    'low': float(record.low) if record.low else None,
                    'close': float(record.close) if record.close else None,
                    'volume': record.volume,
                    'adj_close': float(record.adj_close) if record.adj_close else None,
                    'turnover': float(record.turnover) if record.turnover else None
                })
            
            df = pd.DataFrame(data_list)
            df.set_index('date', inplace=True)
            df.sort_index(inplace=True)
            
            self.logger.debug(f"Created DataFrame with {len(df)} rows for {symbol}:{market}")
            return df
            
        except Exception as e:
            self.logger.error(f"Error creating DataFrame: {e}")
            raise DataValidationError(f"Failed to create DataFrame: {str(e)}") from e
    
    def get_symbols_by_market(self, market: str) -> List[str]:
        """获取指定市场的所有股票代码"""
        try:
            with self.get_session() as session:
                symbols = session.query(DailyStockData.symbol).filter(
                    DailyStockData.market == market
                ).distinct().all()
                
                symbol_list = [symbol[0] for symbol in symbols]
                self.logger.debug(f"Found {len(symbol_list)} symbols in market {market}")
                return symbol_list
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error getting symbols: {e}")
            raise DatabaseQueryError(f"Failed to get symbols: {str(e)}") from e
    
    def get_markets(self) -> List[str]:
        """获取所有市场"""
        try:
            with self.get_session() as session:
                markets = session.query(DailyStockData.market).distinct().all()
                
                market_list = [market[0] for market in markets]
                self.logger.debug(f"Found markets: {market_list}")
                return market_list
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error getting markets: {e}")
            raise DatabaseQueryError(f"Failed to get markets: {str(e)}") from e
    
    def get_data_summary(self, symbol: str, market: str) -> Dict[str, Any]:
        """获取数据摘要信息"""
        try:
            with self.get_session() as session:
                # 基本统计信息
                stats = session.query(
                    func.count(DailyStockData.id).label('total_records'),
                    func.min(DailyStockData.date).label('start_date'),
                    func.max(DailyStockData.date).label('end_date'),
                    func.min(DailyStockData.close).label('min_close'),
                    func.max(DailyStockData.close).label('max_close'),
                    func.avg(DailyStockData.close).label('avg_close'),
                    func.sum(DailyStockData.volume).label('total_volume')
                ).filter(
                    and_(
                        DailyStockData.symbol == symbol,
                        DailyStockData.market == market
                    )
                ).first()
                
                if not stats or stats.total_records == 0:
                    return {
                        'symbol': symbol,
                        'market': market,
                        'has_data': False,
                        'total_records': 0,
                        'latest_date': None,
                        'date_range': None,
                        'message': 'No data found'
                    }
                
                # 构建日期范围字符串
                date_range = None
                if stats.start_date and stats.end_date:
                    date_range = f"{stats.start_date.isoformat()} ~ {stats.end_date.isoformat()}"
                
                summary = {
                    'symbol': symbol,
                    'market': market,
                    'has_data': True,
                    'total_records': stats.total_records,
                    'latest_date': stats.end_date,  # 最新日期
                    'date_range': date_range,
                    'start_date': stats.start_date.isoformat() if stats.start_date else None,
                    'end_date': stats.end_date.isoformat() if stats.end_date else None,
                    'min_close': float(stats.min_close) if stats.min_close else None,
                    'max_close': float(stats.max_close) if stats.max_close else None,
                    'avg_close': float(stats.avg_close) if stats.avg_close else None,
                    'total_volume': stats.total_volume or 0
                }
                
                self.logger.debug(f"Generated summary for {symbol}:{market}")
                return summary
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error getting data summary: {e}")
            raise DatabaseQueryError(f"Failed to get data summary: {str(e)}") from e
    
    def bulk_delete_by_symbols(self, symbols: List[str], market: str) -> int:
        """批量删除指定股票的数据"""
        if not symbols:
            return 0
        
        try:
            with self.get_session() as session:
                deleted_count = session.query(DailyStockData).filter(
                    and_(
                        DailyStockData.symbol.in_(symbols),
                        DailyStockData.market == market
                    )
                ).delete(synchronize_session=False)
                
                session.commit()
                
                self.logger.info(f"Bulk deleted {deleted_count} records for {len(symbols)} symbols in {market}")
                return deleted_count
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error in bulk delete: {e}")
            raise DatabaseQueryError(f"Failed to bulk delete: {str(e)}") from e
    
    def get_recent_data(self, symbol: str, market: str, days: int = 30) -> List[DailyStockData]:
        """获取最近N天的数据"""
        try:
            with self.get_session() as session:
                query = session.query(DailyStockData).filter(
                    and_(
                        DailyStockData.symbol == symbol,
                        DailyStockData.market == market
                    )
                ).order_by(desc(DailyStockData.date)).limit(days)
                
                recent_data = query.all()
                # 按日期正序排列
                recent_data.reverse()
                
                self.logger.debug(f"Retrieved {len(recent_data)} recent records for {symbol}:{market}")
                return recent_data
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error getting recent data: {e}")
            raise DatabaseQueryError(f"Failed to get recent data: {str(e)}") from e
    
    def count_records(self, symbol: str, market: str, start_date: Optional[str] = None, end_date: Optional[str] = None) -> int:
        """统计指定条件下的记录数量"""
        try:
            with self.get_session() as session:
                query = session.query(func.count(DailyStockData.id)).filter(
                    and_(
                        DailyStockData.symbol == symbol,
                        DailyStockData.market == market
                    )
                )
                
                # 添加日期范围过滤
                if start_date:
                    query = query.filter(DailyStockData.date >= start_date)
                if end_date:
                    query = query.filter(DailyStockData.date <= end_date)
                
                count = query.scalar()
                self.logger.debug(f"Counted {count} records for {symbol}:{market}")
                return count
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error counting records: {e}")
            raise DatabaseQueryError(f"Failed to count records: {str(e)}") from e
    
    def get_watchlist_stocks(self, source: str = 'default') -> List[Tuple[str, str]]:
        """获取自选股列表
        
        Args:
            source: 自选股来源
            
        Returns:
            List[Tuple[str, str]]: (symbol, market) 元组列表
        """
        try:
            with self.get_session() as session:
                query = session.query(Watchlist.symbol, Watchlist.market).filter(
                    and_(
                        Watchlist.source == source,
                        Watchlist.is_active == True
                    )
                ).order_by(Watchlist.symbol)
                
                stocks = query.all()
                self.logger.debug(f"Retrieved {len(stocks)} watchlist stocks from source: {source}")
                return [(stock.symbol, stock.market) for stock in stocks]
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error getting watchlist stocks: {e}")
            raise DatabaseQueryError(f"Failed to get watchlist stocks: {str(e)}") from e
    
    def get_stocks_by_market(self, market: str = 'A股') -> List[Tuple[str, str]]:
        """获取指定市场的所有股票
        
        Args:
            market: 市场名称
            
        Returns:
            List[Tuple[str, str]]: (symbol, market) 元组列表
        """
        try:
            with self.get_session() as session:
                if market == 'A股':
                    # 从A股市场表获取
                    query = session.query(AStockMarket.symbol).filter(
                        AStockMarket.is_active == True
                    ).order_by(AStockMarket.symbol)
                    
                    stocks = query.all()
                    result = [(stock.symbol, 'A股') for stock in stocks]
                else:
                    # todo 之后考虑修改逻辑 从日线数据表获取唯一股票
                    query = session.query(DailyStockData.symbol).filter(
                        DailyStockData.market == market
                    ).distinct().order_by(DailyStockData.symbol)
                    
                    stocks = query.all()
                    result = [(stock.symbol, market) for stock in stocks]
                
                self.logger.debug(f"Retrieved {len(result)} stocks from market: {market}")
                return result
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error getting stocks by market: {e}")
            raise DatabaseQueryError(f"Failed to get stocks by market: {str(e)}") from e
    
    def get_all_stocks(self) -> List[Tuple[str, str]]:
        """获取所有股票
        
        Returns:
            List[Tuple[str, str]]: (symbol, market) 元组列表
        """
        try:
            with self.get_session() as session:
                # 从日线数据表获取所有唯一的股票和市场组合
                query = session.query(
                    DailyStockData.symbol, 
                    DailyStockData.market
                ).distinct().order_by(
                    DailyStockData.market, 
                    DailyStockData.symbol
                )
                
                stocks = query.all()
                result = [(stock.symbol, stock.market) for stock in stocks]
                
                self.logger.debug(f"Retrieved {len(result)} unique stocks from all markets")
                return result
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error getting all stocks: {e}")
            raise DatabaseQueryError(f"Failed to get all stocks: {str(e)}") from e


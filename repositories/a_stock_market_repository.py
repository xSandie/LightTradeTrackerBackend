#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股市场仓储类

提供A股市场表的数据访问操作。
"""

import logging
from typing import List, Optional, Dict, Any
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import and_, or_, desc, asc

from repositories.base_repository import BaseRepository
from core.models import AStockMarket, AStockMarketDTO
from core.exceptions import DatabaseQueryError, DatabaseIntegrityError
from config.database import DatabaseManager


class AStockMarketRepository(BaseRepository[AStockMarket]):
    """A股市场仓储类"""
    
    def __init__(self, db_manager: DatabaseManager):
        super().__init__(db_manager, AStockMarket)
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    def get_table_name(self) -> str:
        """获取表名"""
        return 'a_stock_market'
    
    def get_all_stocks(self, is_active: bool = True) -> List[AStockMarketDTO]:
        """
        获取所有A股股票
        
        Args:
            is_active: 是否只获取活跃股票
            
        Returns:
            List[AStockMarketDTO]: 股票列表
        """
        try:
            with self.get_session() as session:
                query = session.query(AStockMarket)
                
                if is_active:
                    query = query.filter(AStockMarket.is_active == True)
                
                stocks = query.order_by(AStockMarket.symbol).all()
                
                return [AStockMarketDTO.from_model(stock) for stock in stocks]
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error getting all stocks: {e}")
            raise DatabaseQueryError(f"Failed to get all stocks: {str(e)}") from e
    
    def get_stock_by_symbol(self, symbol: str) -> Optional[AStockMarketDTO]:
        """
        根据股票代码获取股票信息
        
        Args:
            symbol: 股票代码
            
        Returns:
            Optional[AStockMarketDTO]: 股票信息
        """
        try:
            with self.get_session() as session:
                stock = session.query(AStockMarket).filter(
                    AStockMarket.symbol == symbol
                ).first()
                
                return AStockMarketDTO.from_model(stock) if stock else None
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error getting stock by symbol {symbol}: {e}")
            raise DatabaseQueryError(f"Failed to get stock by symbol: {str(e)}") from e
    
    def get_stocks_by_industry(self, industry: str, is_active: bool = True) -> List[AStockMarketDTO]:
        """
        根据行业获取股票列表
        
        Args:
            industry: 行业名称
            is_active: 是否只获取活跃股票
            
        Returns:
            List[AStockMarketDTO]: 股票列表
        """
        try:
            with self.get_session() as session:
                query = session.query(AStockMarket).filter(
                    AStockMarket.industry == industry
                )
                
                if is_active:
                    query = query.filter(AStockMarket.is_active == True)
                
                stocks = query.order_by(AStockMarket.symbol).all()
                
                return [AStockMarketDTO.from_model(stock) for stock in stocks]
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error getting stocks by industry {industry}: {e}")
            raise DatabaseQueryError(f"Failed to get stocks by industry: {str(e)}") from e
    
    def get_stocks_by_exchange(self, exchange: str, is_active: bool = True) -> List[AStockMarketDTO]:
        """
        根据交易所获取股票列表
        
        Args:
            exchange: 交易所名称
            is_active: 是否只获取活跃股票
            
        Returns:
            List[AStockMarketDTO]: 股票列表
        """
        try:
            with self.get_session() as session:
                query = session.query(AStockMarket).filter(
                    AStockMarket.exchange == exchange
                )
                
                if is_active:
                    query = query.filter(AStockMarket.is_active == True)
                
                stocks = query.order_by(AStockMarket.symbol).all()
                
                return [AStockMarketDTO.from_model(stock) for stock in stocks]
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error getting stocks by exchange {exchange}: {e}")
            raise DatabaseQueryError(f"Failed to get stocks by exchange: {str(e)}") from e
    
    def search_stocks(self, keyword: str, is_active: bool = True) -> List[AStockMarketDTO]:
        """
        搜索股票（按代码或名称）
        
        Args:
            keyword: 搜索关键词
            is_active: 是否只搜索活跃股票
            
        Returns:
            List[AStockMarketDTO]: 股票列表
        """
        try:
            with self.get_session() as session:
                query = session.query(AStockMarket).filter(
                    or_(
                        AStockMarket.symbol.like(f"%{keyword}%"),
                        AStockMarket.name.like(f"%{keyword}%")
                    )
                )
                
                if is_active:
                    query = query.filter(AStockMarket.is_active == True)
                
                stocks = query.order_by(AStockMarket.symbol).all()
                
                return [AStockMarketDTO.from_model(stock) for stock in stocks]
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error searching stocks with keyword {keyword}: {e}")
            raise DatabaseQueryError(f"Failed to search stocks: {str(e)}") from e
    
    def get_industries(self) -> List[str]:
        """
        获取所有行业列表
        
        Returns:
            List[str]: 行业列表
        """
        try:
            with self.get_session() as session:
                industries = session.query(AStockMarket.industry).filter(
                    AStockMarket.industry.isnot(None),
                    AStockMarket.industry != ''
                ).distinct().all()
                
                return [industry[0] for industry in industries if industry[0]]
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error getting industries: {e}")
            raise DatabaseQueryError(f"Failed to get industries: {str(e)}") from e
    
    def get_exchanges(self) -> List[str]:
        """
        获取所有交易所列表
        
        Returns:
            List[str]: 交易所列表
        """
        try:
            with self.get_session() as session:
                exchanges = session.query(AStockMarket.exchange).filter(
                    AStockMarket.exchange.isnot(None),
                    AStockMarket.exchange != ''
                ).distinct().all()
                
                return [exchange[0] for exchange in exchanges if exchange[0]]
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error getting exchanges: {e}")
            raise DatabaseQueryError(f"Failed to get exchanges: {str(e)}") from e
    
    def get_stock_count(self, is_active: bool = True) -> int:
        """
        获取股票总数
        
        Args:
            is_active: 是否只统计活跃股票
            
        Returns:
            int: 股票总数
        """
        try:
            with self.get_session() as session:
                query = session.query(AStockMarket)
                
                if is_active:
                    query = query.filter(AStockMarket.is_active == True)
                
                return query.count()
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error getting stock count: {e}")
            raise DatabaseQueryError(f"Failed to get stock count: {str(e)}") from e
    
    def get_industry_stats(self) -> List[Dict[str, Any]]:
        """
        获取行业统计信息
        
        Returns:
            List[Dict]: 行业统计列表
        """
        try:
            with self.get_session() as session:
                from sqlalchemy import func
                
                stats = session.query(
                    AStockMarket.industry,
                    func.count(AStockMarket.id).label('count')
                ).filter(
                    AStockMarket.industry.isnot(None),
                    AStockMarket.industry != '',
                    AStockMarket.is_active == True
                ).group_by(
                    AStockMarket.industry
                ).order_by(
                    desc('count')
                ).all()
                
                return [
                    {'industry': stat.industry, 'count': stat.count}
                    for stat in stats
                ]
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error getting industry stats: {e}")
            raise DatabaseQueryError(f"Failed to get industry stats: {str(e)}") from e
    
    def add_stock(self, stock_dto: AStockMarketDTO) -> bool:
        """
        添加股票
        
        Args:
            stock_dto: 股票DTO
            
        Returns:
            bool: 是否成功
        """
        try:
            with self.get_session() as session:
                # 检查是否已存在
                existing = session.query(AStockMarket).filter(
                    AStockMarket.symbol == stock_dto.symbol
                ).first()
                
                if existing:
                    self.logger.warning(f"Stock {stock_dto.symbol} already exists")
                    return False
                
                # 添加新股票
                stock = stock_dto.to_model()
                session.add(stock)
                session.commit()
                
                self.logger.info(f"Successfully added stock {stock_dto.symbol}")
                return True
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error adding stock {stock_dto.symbol}: {e}")
            raise DatabaseIntegrityError(f"Failed to add stock: {str(e)}") from e
    
    def update_stock(self, symbol: str, **kwargs) -> bool:
        """
        更新股票信息
        
        Args:
            symbol: 股票代码
            **kwargs: 更新字段
            
        Returns:
            bool: 是否成功
        """
        try:
            with self.get_session() as session:
                stock = session.query(AStockMarket).filter(
                    AStockMarket.symbol == symbol
                ).first()
                
                if not stock:
                    self.logger.warning(f"Stock {symbol} not found")
                    return False
                
                # 更新字段
                for key, value in kwargs.items():
                    if hasattr(stock, key):
                        setattr(stock, key, value)
                
                session.commit()
                
                self.logger.info(f"Successfully updated stock {symbol}")
                return True
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error updating stock {symbol}: {e}")
            raise DatabaseIntegrityError(f"Failed to update stock: {str(e)}") from e
    
    def deactivate_stock(self, symbol: str) -> bool:
        """
        停用股票
        
        Args:
            symbol: 股票代码
            
        Returns:
            bool: 是否成功
        """
        return self.update_stock(symbol, is_active=False)
    
    def activate_stock(self, symbol: str) -> bool:
        """
        激活股票
        
        Args:
            symbol: 股票代码
            
        Returns:
            bool: 是否成功
        """
        return self.update_stock(symbol, is_active=True)
    
    def delete_stock(self, symbol: str) -> bool:
        """
        删除指定股票代码的股票
        
        Args:
            symbol: 股票代码
            
        Returns:
            bool: 是否成功删除
        """
        try:
            with self.get_session() as session:
                stock = session.query(AStockMarket).filter(
                    AStockMarket.symbol == symbol
                ).first()
                
                if not stock:
                    self.logger.warning(f"Stock {symbol} not found")
                    return False
                
                session.delete(stock)
                session.commit()
                
                self.logger.info(f"Successfully deleted stock {symbol}")
                return True
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error deleting stock {symbol}: {e}")
            raise DatabaseIntegrityError(f"Failed to delete stock: {str(e)}") from e
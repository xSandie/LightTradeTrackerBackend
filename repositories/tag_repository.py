#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
标签仓储类

实现标签和股票-标签关联的数据访问逻辑
"""

from typing import List, Optional, Dict, Any
import logging
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from sqlalchemy import and_

from repositories.base_repository import BaseRepository
from core.models import Tag, StockTag, AStockMarket, USStockMarket
from core.exceptions import DatabaseQueryError, DatabaseIntegrityError
from config.database import DatabaseManager

logger = logging.getLogger(__name__)

class TagRepository(BaseRepository[Tag]):
    """标签仓储类"""
    
    def __init__(self, db_manager: DatabaseManager):
        super().__init__(db_manager, Tag)
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    def get_all(self, keyword: str = None) -> List[Tag]:
        """获取所有标签"""
        try:
            with self.get_session() as session:
                query = session.query(Tag)
                if keyword:
                    query = query.filter(Tag.name.ilike(f'%{keyword}%'))
                return query.all()
        except SQLAlchemyError as e:
             self.logger.error(f"Error getting all tags: {e}")
             raise DatabaseQueryError(f"Failed to get all tags: {str(e)}") from e
    
    def get_table_name(self) -> str:
        return 'tags'

    def get_or_create_tag(self, name: str, color: str = None) -> Tag:
        """获取或创建标签"""
        try:
            with self.get_session() as session:
                tag = session.query(Tag).filter(Tag.name == name).first()
                if not tag:
                    tag = Tag(name=name, color=color)
                    session.add(tag)
                    session.commit()
                    session.refresh(tag)
                return tag
        except SQLAlchemyError as e:
            self.logger.error(f"Error getting/creating tag {name}: {e}")
            raise DatabaseQueryError(f"Failed to get/create tag: {str(e)}") from e

    def add_tag_to_stock(self, symbol: str, market: str, tag_name: str) -> bool:
        """给股票添加标签"""
        try:
            with self.get_session() as session:
                # 1. Get Tag ID
                tag = session.query(Tag).filter(Tag.name == tag_name).first()
                if not tag:
                    # Auto create if not exists (or raise error depending on requirement)
                    tag = Tag(name=tag_name)
                    session.add(tag)
                    session.flush()
                
                # 2. Check if relation exists
                exists = session.query(StockTag).filter(
                    and_(
                        StockTag.stock_symbol == symbol,
                        StockTag.stock_market == market,
                        StockTag.tag_id == tag.id
                    )
                ).first()
                
                if not exists:
                    stock_tag = StockTag(
                        stock_symbol=symbol,
                        stock_market=market,
                        tag_id=tag.id
                    )
                    session.add(stock_tag)
                    session.commit()
                    return True
                return False
                
        except SQLAlchemyError as e:
            self.logger.error(f"Error adding tag {tag_name} to {symbol}: {e}")
            raise DatabaseQueryError(f"Failed to add tag: {str(e)}") from e

    def remove_tag_from_stock(self, symbol: str, market: str, tag_name: str) -> bool:
        """从股票移除标签"""
        try:
            with self.get_session() as session:
                tag = session.query(Tag).filter(Tag.name == tag_name).first()
                if not tag:
                    return False
                
                deleted = session.query(StockTag).filter(
                    and_(
                        StockTag.stock_symbol == symbol,
                        StockTag.stock_market == market,
                        StockTag.tag_id == tag.id
                    )
                ).delete()
                session.commit()
                return deleted > 0
        except SQLAlchemyError as e:
            self.logger.error(f"Error removing tag {tag_name} from {symbol}: {e}")
            raise DatabaseQueryError(f"Failed to remove tag: {str(e)}") from e

    def delete_tag(self, tag_id: int) -> bool:
        """删除标签及其关联"""
        try:
            with self.get_session() as session:
                tag = session.query(Tag).filter(Tag.id == tag_id).first()
                if not tag:
                    return False
                
                # 1. Delete associations
                session.query(StockTag).filter(StockTag.tag_id == tag_id).delete()
                
                # 2. Delete tag
                session.delete(tag)
                session.commit()
                return True
        except SQLAlchemyError as e:
            self.logger.error(f"Error deleting tag {tag_id}: {e}")
            raise DatabaseQueryError(f"Failed to delete tag: {str(e)}") from e

    def get_stock_tags(self, symbol: str, market: str) -> List[Tag]:
        """获取股票的所有标签"""
        try:
            with self.get_session() as session:
                tags = session.query(Tag).join(
                    StockTag, Tag.id == StockTag.tag_id
                ).filter(
                    and_(
                        StockTag.stock_symbol == symbol,
                        StockTag.stock_market == market
                    )
                ).all()
                return tags
        except SQLAlchemyError as e:
             self.logger.error(f"Error getting tags for {symbol}: {e}")
             raise DatabaseQueryError(f"Failed to get stock tags: {str(e)}") from e

    def get_stocks_by_tag(self, tag_name: str) -> List[Dict[str, str]]:
        """获取拥有指定标签的所有股票"""
        try:
            with self.get_session() as session:
                tag = session.query(Tag).filter(Tag.name == tag_name).first()
                if not tag:
                    return []
                
                # Return list of dicts or tuples
                results = session.query(StockTag.stock_symbol, StockTag.stock_market).filter(
                    StockTag.tag_id == tag.id
                ).all()
                
                return [{'symbol': r[0], 'market': r[1]} for r in results]
        except SQLAlchemyError as e:
            self.logger.error(f"Error getting stocks for tag {tag_name}: {e}")
            raise DatabaseQueryError(f"Failed to get stocks by tag: {str(e)}") from e

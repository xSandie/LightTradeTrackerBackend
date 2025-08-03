#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
自选股仓储类

实现自选股数据的具体数据访问逻辑，包括自选股的添加、删除、
查询和管理操作。
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
import logging

from sqlalchemy import and_, or_, desc, asc, func
from sqlalchemy.exc import SQLAlchemyError, IntegrityError

from repositories.base_repository import BaseRepository
from core.models import Watchlist, WatchlistItemDTO
from core.exceptions import (
    DatabaseError, DatabaseQueryError, DatabaseIntegrityError,
    DataNotFoundError, DataValidationError
)
from config.database import DatabaseManager

logger = logging.getLogger(__name__)


class WatchlistRepository(BaseRepository[Watchlist]):
    """自选股仓储类"""
    
    def __init__(self, db_manager: DatabaseManager):
        super().__init__(db_manager, Watchlist)
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    def get_table_name(self) -> str:
        """获取表名"""
        return 'watchlist'
    
    def add_to_watchlist(self, item: WatchlistItemDTO) -> Watchlist:
        """添加股票到自选股"""
        try:
            with self.get_session() as session:
                # 检查是否已存在
                existing = session.query(Watchlist).filter(
                    and_(
                        Watchlist.symbol == item.symbol,
                        Watchlist.market == item.market,
                        Watchlist.source == item.source
                    )
                ).first()
                
                if existing:
                    # 更新现有记录
                    existing.name = item.name
                    existing.category = item.category
                    existing.notes = item.notes
                    existing.is_active = item.is_active
                    existing.updated_at = datetime.now()
                    
                    session.commit()
                    session.refresh(existing)
                    
                    self.logger.info(f"Updated watchlist item: {item.symbol}:{item.market}")
                    return existing
                else:
                    # 创建新记录
                    watchlist_item = item.to_model()
                    session.add(watchlist_item)
                    session.commit()
                    session.refresh(watchlist_item)
                    
                    self.logger.info(f"Added to watchlist: {item.symbol}:{item.market}")
                    return watchlist_item
                    
        except IntegrityError as e:
            self.logger.error(f"Integrity error adding to watchlist: {e}")
            raise DatabaseIntegrityError(f"Watchlist integrity violation: {str(e)}") from e
        except SQLAlchemyError as e:
            self.logger.error(f"Database error adding to watchlist: {e}")
            raise DatabaseQueryError(f"Failed to add to watchlist: {str(e)}") from e
    
    def remove_from_watchlist(self, symbol: str, market: str, source: str) -> bool:
        """从自选股中移除股票"""
        try:
            with self.get_session() as session:
                deleted_count = session.query(Watchlist).filter(
                    and_(
                        Watchlist.symbol == symbol,
                        Watchlist.market == market,
                        Watchlist.source == source
                    )
                ).delete()
                
                session.commit()
                
                success = deleted_count > 0
                if success:
                    self.logger.info(f"Removed from watchlist: {symbol}:{market}")
                else:
                    self.logger.warning(f"Watchlist item not found: {symbol}:{market}")
                
                return success
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error removing from watchlist: {e}")
            raise DatabaseQueryError(f"Failed to remove from watchlist: {str(e)}") from e
    
    def get_watchlist(self, 
                     source: Optional[str] = None,
                     market: Optional[str] = None,
                     category: Optional[str] = None,
                     is_active: Optional[bool] = None) -> List[Watchlist]:
        """获取自选股列表"""
        try:
            with self.get_session() as session:
                query = session.query(Watchlist)
                
                # 应用过滤条件
                if source:
                    query = query.filter(Watchlist.source == source)
                if market:
                    query = query.filter(Watchlist.market == market)
                if category:
                    query = query.filter(Watchlist.category == category)
                if is_active is not None:
                    query = query.filter(Watchlist.is_active == is_active)
                
                # 按更新时间倒序排列
                query = query.order_by(desc(Watchlist.updated_at))
                
                watchlist = query.all()
                self.logger.debug(f"Retrieved {len(watchlist)} watchlist items")
                return watchlist
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error getting watchlist: {e}")
            raise DatabaseQueryError(f"Failed to get watchlist: {str(e)}") from e
    
    def get_watchlist_by_source(self, source: str) -> List[Watchlist]:
        """根据数据源获取自选股"""
        return self.get_watchlist(source=source, is_active=True)
    
    def get_watchlist_by_market(self, market: str) -> List[Watchlist]:
        """根据市场获取自选股"""
        return self.get_watchlist(market=market, is_active=True)
    
    def get_watchlist_by_category(self, category: str) -> List[Watchlist]:
        """根据分类获取自选股"""
        return self.get_watchlist(category=category, is_active=True)
    
    def is_in_watchlist(self, symbol: str, market: str, source: str) -> bool:
        """检查股票是否在自选股中"""
        try:
            with self.get_session() as session:
                exists = session.query(Watchlist).filter(
                    and_(
                        Watchlist.symbol == symbol,
                        Watchlist.market == market,
                        Watchlist.source == source,
                        Watchlist.is_active == True
                    )
                ).first() is not None
                
                self.logger.debug(f"Watchlist check for {symbol}:{market}: {exists}")
                return exists
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error checking watchlist: {e}")
            raise DatabaseQueryError(f"Failed to check watchlist: {str(e)}") from e
    
    def update_watchlist_item(self, 
                             symbol: str, 
                             market: str, 
                             source: str,
                             updates: Dict[str, Any]) -> Optional[Watchlist]:
        """更新自选股项目"""
        try:
            with self.get_session() as session:
                watchlist_item = session.query(Watchlist).filter(
                    and_(
                        Watchlist.symbol == symbol,
                        Watchlist.market == market,
                        Watchlist.source == source
                    )
                ).first()
                
                if not watchlist_item:
                    self.logger.warning(f"Watchlist item not found: {symbol}:{market}")
                    return None
                
                # 更新字段
                for field, value in updates.items():
                    if hasattr(watchlist_item, field):
                        setattr(watchlist_item, field, value)
                
                watchlist_item.updated_at = datetime.now()
                
                session.commit()
                session.refresh(watchlist_item)
                
                self.logger.info(f"Updated watchlist item: {symbol}:{market}")
                return watchlist_item
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error updating watchlist item: {e}")
            raise DatabaseQueryError(f"Failed to update watchlist item: {str(e)}") from e
    
    def get_sources(self) -> List[str]:
        """获取所有数据源"""
        try:
            with self.get_session() as session:
                sources = session.query(Watchlist.source).distinct().all()
                
                source_list = [source[0] for source in sources]
                self.logger.debug(f"Found sources: {source_list}")
                return source_list
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error getting sources: {e}")
            raise DatabaseQueryError(f"Failed to get sources: {str(e)}") from e
    
    def get_categories(self, source: Optional[str] = None) -> List[str]:
        """获取所有分类"""
        try:
            with self.get_session() as session:
                query = session.query(Watchlist.category).distinct()
                
                if source:
                    query = query.filter(Watchlist.source == source)
                
                categories = query.all()
                
                category_list = [category[0] for category in categories if category[0]]
                self.logger.debug(f"Found categories: {category_list}")
                return category_list
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error getting categories: {e}")
            raise DatabaseQueryError(f"Failed to get categories: {str(e)}") from e
    
    def get_watchlist_summary(self) -> Dict[str, Any]:
        """获取自选股摘要信息"""
        try:
            with self.get_session() as session:
                # 总体统计
                total_count = session.query(func.count(Watchlist.id)).scalar()
                active_count = session.query(func.count(Watchlist.id)).filter(
                    Watchlist.is_active == True
                ).scalar()
                
                # 按市场统计
                market_stats = session.query(
                    Watchlist.market,
                    func.count(Watchlist.id).label('count')
                ).filter(
                    Watchlist.is_active == True
                ).group_by(Watchlist.market).all()
                
                # 按数据源统计
                source_stats = session.query(
                    Watchlist.source,
                    func.count(Watchlist.id).label('count')
                ).filter(
                    Watchlist.is_active == True
                ).group_by(Watchlist.source).all()
                
                # 按分类统计
                category_stats = session.query(
                    Watchlist.category,
                    func.count(Watchlist.id).label('count')
                ).filter(
                    Watchlist.is_active == True
                ).group_by(Watchlist.category).all()
                
                summary = {
                    'total_count': total_count,
                    'active_count': active_count,
                    'inactive_count': total_count - active_count,
                    'by_market': {market: count for market, count in market_stats},
                    'by_source': {source: count for source, count in source_stats},
                    'by_category': {category or 'default': count for category, count in category_stats}
                }
                
                self.logger.debug("Generated watchlist summary")
                return summary
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error getting watchlist summary: {e}")
            raise DatabaseQueryError(f"Failed to get watchlist summary: {str(e)}") from e
    
    def bulk_add_to_watchlist(self, items: List[WatchlistItemDTO]) -> List[Watchlist]:
        """批量添加到自选股"""
        if not items:
            return []
        
        try:
            with self.get_session() as session:
                added_items = []
                
                for item in items:
                    # 检查是否已存在
                    existing = session.query(Watchlist).filter(
                        and_(
                            Watchlist.symbol == item.symbol,
                            Watchlist.market == item.market,
                            Watchlist.source == item.source
                        )
                    ).first()
                    
                    if existing:
                        # 更新现有记录
                        existing.name = item.name
                        existing.category = item.category
                        existing.notes = item.notes
                        existing.is_active = item.is_active
                        existing.updated_at = datetime.now()
                        added_items.append(existing)
                    else:
                        # 创建新记录
                        watchlist_item = item.to_model()
                        session.add(watchlist_item)
                        added_items.append(watchlist_item)
                
                session.commit()
                
                # 刷新所有项目
                for item in added_items:
                    session.refresh(item)
                
                self.logger.info(f"Bulk added {len(added_items)} items to watchlist")
                return added_items
                
        except IntegrityError as e:
            self.logger.error(f"Integrity error in bulk add to watchlist: {e}")
            raise DatabaseIntegrityError(f"Bulk watchlist integrity violation: {str(e)}") from e
        except SQLAlchemyError as e:
            self.logger.error(f"Database error in bulk add to watchlist: {e}")
            raise DatabaseQueryError(f"Failed to bulk add to watchlist: {str(e)}") from e
    
    def bulk_remove_from_watchlist(self, 
                                  symbols: List[str], 
                                  market: str, 
                                  source: str) -> int:
        """批量从自选股中移除"""
        if not symbols:
            return 0
        
        try:
            with self.get_session() as session:
                deleted_count = session.query(Watchlist).filter(
                    and_(
                        Watchlist.symbol.in_(symbols),
                        Watchlist.market == market,
                        Watchlist.source == source
                    )
                ).delete(synchronize_session=False)
                
                session.commit()
                
                self.logger.info(f"Bulk removed {deleted_count} items from watchlist")
                return deleted_count
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error in bulk remove from watchlist: {e}")
            raise DatabaseQueryError(f"Failed to bulk remove from watchlist: {str(e)}") from e
    
    def deactivate_watchlist_items(self, 
                                  symbols: List[str], 
                                  market: str, 
                                  source: str) -> int:
        """批量停用自选股项目"""
        if not symbols:
            return 0
        
        try:
            with self.get_session() as session:
                updated_count = session.query(Watchlist).filter(
                    and_(
                        Watchlist.symbol.in_(symbols),
                        Watchlist.market == market,
                        Watchlist.source == source
                    )
                ).update(
                    {'is_active': False, 'updated_at': datetime.now()},
                    synchronize_session=False
                )
                
                session.commit()
                
                self.logger.info(f"Deactivated {updated_count} watchlist items")
                return updated_count
                
        except SQLAlchemyError as e:
            self.logger.error(f"Database error deactivating watchlist items: {e}")
            raise DatabaseQueryError(f"Failed to deactivate watchlist items: {str(e)}") from e


if __name__ == '__main__':
    repo = WatchlistRepository(DatabaseManager())
    print(repo.get_watchlist())
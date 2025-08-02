#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
基础仓储类

提供通用的数据访问抽象层，封装常用的CRUD操作，
支持事务管理、批量操作和错误处理。
"""

from abc import ABC, abstractmethod
from typing import TypeVar, Generic, List, Optional, Dict, Any, Type, Union
from contextlib import contextmanager
import logging

from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from sqlalchemy import and_, or_, desc, asc, func

from core.exceptions import (
    DatabaseError, DatabaseConnectionError, DatabaseQueryError, 
    DatabaseIntegrityError, DataNotFoundError, RepositoryError
)
from core.models import Base
from config.database import DatabaseManager

# 泛型类型变量
T = TypeVar('T', bound=Base)

logger = logging.getLogger(__name__)


class BaseRepository(Generic[T], ABC):
    """基础仓储抽象类"""
    
    def __init__(self, db_manager: DatabaseManager, model_class: Type[T]):
        self.db_manager = db_manager
        self.model_class = model_class
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    @contextmanager
    def get_session(self):
        """获取数据库会话的上下文管理器"""
        session = None
        try:
            session = self.db_manager.get_session()
            yield session
        except SQLAlchemyError as e:
            if session:
                session.rollback()
            self.logger.error(f"Database session error: {e}")
            raise DatabaseError(f"Database session error: {str(e)}") from e
        except Exception as e:
            if session:
                session.rollback()
            self.logger.error(f"Unexpected error in database session: {e}")
            raise RepositoryError(f"Unexpected error: {str(e)}") from e
        finally:
            if session:
                session.close()
    
    def create(self, entity: T) -> T:
        """创建实体"""
        try:
            with self.get_session() as session:
                session.add(entity)
                session.commit()
                session.refresh(entity)
                self.logger.debug(f"Created entity: {entity}")
                return entity
        except IntegrityError as e:
            self.logger.error(f"Integrity error creating entity: {e}")
            raise DatabaseIntegrityError(f"Integrity constraint violation: {str(e)}") from e
        except SQLAlchemyError as e:
            self.logger.error(f"Database error creating entity: {e}")
            raise DatabaseQueryError(f"Failed to create entity: {str(e)}") from e
    
    def get_by_id(self, entity_id: Union[int, str]) -> Optional[T]:
        """根据ID获取实体"""
        try:
            with self.get_session() as session:
                entity = session.query(self.model_class).filter(
                    self.model_class.id == entity_id
                ).first()
                self.logger.debug(f"Retrieved entity by ID {entity_id}: {entity}")
                return entity
        except SQLAlchemyError as e:
            self.logger.error(f"Database error getting entity by ID {entity_id}: {e}")
            raise DatabaseQueryError(f"Failed to get entity by ID: {str(e)}") from e
    
    def get_all(self, limit: Optional[int] = None, offset: Optional[int] = None) -> List[T]:
        """获取所有实体"""
        try:
            with self.get_session() as session:
                query = session.query(self.model_class)
                
                if offset:
                    query = query.offset(offset)
                if limit:
                    query = query.limit(limit)
                
                entities = query.all()
                self.logger.debug(f"Retrieved {len(entities)} entities")
                return entities
        except SQLAlchemyError as e:
            self.logger.error(f"Database error getting all entities: {e}")
            raise DatabaseQueryError(f"Failed to get all entities: {str(e)}") from e
    
    def update(self, entity: T) -> T:
        """更新实体"""
        try:
            with self.get_session() as session:
                session.merge(entity)
                session.commit()
                session.refresh(entity)
                self.logger.debug(f"Updated entity: {entity}")
                return entity
        except IntegrityError as e:
            self.logger.error(f"Integrity error updating entity: {e}")
            raise DatabaseIntegrityError(f"Integrity constraint violation: {str(e)}") from e
        except SQLAlchemyError as e:
            self.logger.error(f"Database error updating entity: {e}")
            raise DatabaseQueryError(f"Failed to update entity: {str(e)}") from e
    
    def delete(self, entity_id: Union[int, str]) -> bool:
        """删除实体"""
        try:
            with self.get_session() as session:
                entity = session.query(self.model_class).filter(
                    self.model_class.id == entity_id
                ).first()
                
                if not entity:
                    self.logger.warning(f"Entity with ID {entity_id} not found for deletion")
                    return False
                
                session.delete(entity)
                session.commit()
                self.logger.debug(f"Deleted entity with ID: {entity_id}")
                return True
        except SQLAlchemyError as e:
            self.logger.error(f"Database error deleting entity with ID {entity_id}: {e}")
            raise DatabaseQueryError(f"Failed to delete entity: {str(e)}") from e
    
    def bulk_insert(self, entities: List[T]) -> List[T]:
        """批量插入实体"""
        if not entities:
            return []
        
        try:
            with self.get_session() as session:
                session.add_all(entities)
                session.commit()
                
                # 刷新所有实体以获取生成的ID
                for entity in entities:
                    session.refresh(entity)
                
                self.logger.debug(f"Bulk inserted {len(entities)} entities")
                return entities
        except IntegrityError as e:
            self.logger.error(f"Integrity error in bulk insert: {e}")
            raise DatabaseIntegrityError(f"Integrity constraint violation in bulk insert: {str(e)}") from e
        except SQLAlchemyError as e:
            self.logger.error(f"Database error in bulk insert: {e}")
            raise DatabaseQueryError(f"Failed to bulk insert entities: {str(e)}") from e
    
    def bulk_update(self, updates: List[Dict[str, Any]], id_field: str = 'id') -> int:
        """批量更新实体"""
        if not updates:
            return 0
        
        try:
            with self.get_session() as session:
                updated_count = 0
                
                for update_data in updates:
                    if id_field not in update_data:
                        continue
                    
                    entity_id = update_data.pop(id_field)
                    result = session.query(self.model_class).filter(
                        getattr(self.model_class, id_field) == entity_id
                    ).update(update_data)
                    
                    updated_count += result
                
                session.commit()
                self.logger.debug(f"Bulk updated {updated_count} entities")
                return updated_count
        except SQLAlchemyError as e:
            self.logger.error(f"Database error in bulk update: {e}")
            raise DatabaseQueryError(f"Failed to bulk update entities: {str(e)}") from e
    
    def count(self, filters: Optional[Dict[str, Any]] = None) -> int:
        """统计实体数量"""
        try:
            with self.get_session() as session:
                query = session.query(func.count(self.model_class.id))
                
                if filters:
                    query = self._apply_filters(query, filters)
                
                count = query.scalar()
                self.logger.debug(f"Counted {count} entities")
                return count
        except SQLAlchemyError as e:
            self.logger.error(f"Database error counting entities: {e}")
            raise DatabaseQueryError(f"Failed to count entities: {str(e)}") from e
    
    def exists(self, filters: Dict[str, Any]) -> bool:
        """检查实体是否存在"""
        try:
            with self.get_session() as session:
                query = session.query(self.model_class)
                query = self._apply_filters(query, filters)
                
                exists = session.query(query.exists()).scalar()
                self.logger.debug(f"Entity exists check: {exists}")
                return exists
        except SQLAlchemyError as e:
            self.logger.error(f"Database error checking entity existence: {e}")
            raise DatabaseQueryError(f"Failed to check entity existence: {str(e)}") from e
    
    def find_by(self, filters: Dict[str, Any], 
                limit: Optional[int] = None, 
                offset: Optional[int] = None,
                order_by: Optional[str] = None,
                order_desc: bool = False) -> List[T]:
        """根据条件查找实体"""
        try:
            with self.get_session() as session:
                query = session.query(self.model_class)
                query = self._apply_filters(query, filters)
                
                # 应用排序
                if order_by and hasattr(self.model_class, order_by):
                    order_field = getattr(self.model_class, order_by)
                    if order_desc:
                        query = query.order_by(desc(order_field))
                    else:
                        query = query.order_by(asc(order_field))
                
                # 应用分页
                if offset:
                    query = query.offset(offset)
                if limit:
                    query = query.limit(limit)
                
                entities = query.all()
                self.logger.debug(f"Found {len(entities)} entities with filters: {filters}")
                return entities
        except SQLAlchemyError as e:
            self.logger.error(f"Database error finding entities: {e}")
            raise DatabaseQueryError(f"Failed to find entities: {str(e)}") from e
    
    def find_one_by(self, filters: Dict[str, Any]) -> Optional[T]:
        """根据条件查找单个实体"""
        try:
            with self.get_session() as session:
                query = session.query(self.model_class)
                query = self._apply_filters(query, filters)
                
                entity = query.first()
                self.logger.debug(f"Found entity with filters {filters}: {entity}")
                return entity
        except SQLAlchemyError as e:
            self.logger.error(f"Database error finding entity: {e}")
            raise DatabaseQueryError(f"Failed to find entity: {str(e)}") from e
    
    def _apply_filters(self, query, filters: Dict[str, Any]):
        """应用查询过滤器"""
        for field, value in filters.items():
            if hasattr(self.model_class, field):
                if isinstance(value, list):
                    # 处理IN查询
                    query = query.filter(getattr(self.model_class, field).in_(value))
                elif isinstance(value, dict):
                    # 处理范围查询
                    if 'gte' in value:
                        query = query.filter(getattr(self.model_class, field) >= value['gte'])
                    if 'lte' in value:
                        query = query.filter(getattr(self.model_class, field) <= value['lte'])
                    if 'gt' in value:
                        query = query.filter(getattr(self.model_class, field) > value['gt'])
                    if 'lt' in value:
                        query = query.filter(getattr(self.model_class, field) < value['lt'])
                    if 'like' in value:
                        query = query.filter(getattr(self.model_class, field).like(value['like']))
                else:
                    # 处理等值查询
                    query = query.filter(getattr(self.model_class, field) == value)
        
        return query
    
    @abstractmethod
    def get_table_name(self) -> str:
        """获取表名"""
        pass
    
    def truncate_table(self) -> bool:
        """清空表数据"""
        try:
            with self.get_session() as session:
                session.query(self.model_class).delete()
                session.commit()
                self.logger.info(f"Truncated table: {self.get_table_name()}")
                return True
        except SQLAlchemyError as e:
            self.logger.error(f"Database error truncating table: {e}")
            raise DatabaseQueryError(f"Failed to truncate table: {str(e)}") from e
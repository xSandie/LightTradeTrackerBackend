#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库管理器

基于SQLAlchemy的数据库管理，专注于SQLite优化和性能调优。
提供数据库连接、会话管理、表创建等功能。
"""

import os
import sqlite3
from pathlib import Path
from typing import Optional, Dict, Any
from contextlib import contextmanager
import logging

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.pool import StaticPool

from config.settings import settings

# SQLAlchemy基类
Base = declarative_base()

# 导入所有模型以确保表能被创建
# 这个导入必须在Base定义之后，以避免循环导入
def _import_models():
    """导入所有模型类以注册到Base.metadata"""
    try:
        from core.models import DailyStockData, AStockMarket, USStockMarket, Tag, StockTag, StockNote, ScanResult
        return True
    except ImportError as e:
        logging.getLogger(__name__).warning(f"无法导入模型: {e}")
        return False


class DatabaseManager:
    """数据库管理器（基于SQLAlchemy）"""
    
    def __init__(self):
        self.logger = logging.getLogger(self.__class__.__name__)
        self.engine: Optional[Engine] = None
        self.session_factory: Optional[sessionmaker] = None
        self._initialize_engine()
    
    def _initialize_engine(self):
        """初始化数据库引擎"""
        db_path = settings.get_absolute_path(settings.database.path)
        
        # 确保数据库目录存在
        db_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 构建数据库URL
        database_url = f"sqlite:///{db_path}"
        
        # 创建引擎，配置SQLite优化参数
        self.engine = create_engine(
            database_url,
            poolclass=StaticPool,
            pool_pre_ping=True,
            pool_recycle=3600,
            connect_args={
                "check_same_thread": settings.database.check_same_thread,
                "timeout": settings.database.timeout
            },
            echo=False,  # 关闭SQL日志输出
        )
        
        # 注册SQLite优化事件
        self._register_sqlite_events()
        
        # 创建会话工厂
        self.session_factory = sessionmaker(
            bind=self.engine,
            autocommit=False,
            expire_on_commit=False,  # 只要在Session 关闭 / 对象被驱逐后还去访问未加载或已过期的属性，就会出现此错误。常见的修复思路是：要么让 Session 活得更久，要么在关闭前把数据一次性加载完，或者干脆禁用 expire_on_commit。expire_on_commit=False 让对象“记住”提交前的状态，读写方便，但如果 Session 和对象要活得久、要跨事务/线程/请求，就得自己负责刷新与一致性；否则默认为 True 更安全。
            autoflush=False
        )
        
        self.logger.info(f"数据库引擎初始化完成: {database_url}")
        
        # 确保关键表结构已升级（例如为 scan_results 表添加 result 列）
        self._ensure_scan_results_result_column()
    
    def _register_sqlite_events(self):
        """注册SQLite优化事件"""
        
        @event.listens_for(self.engine, "connect")
        def set_sqlite_pragma(dbapi_connection, connection_record):
            """设置SQLite优化参数"""
            if isinstance(dbapi_connection, sqlite3.Connection):
                cursor = dbapi_connection.cursor()
                
                # 设置WAL模式（Write-Ahead Logging）
                cursor.execute(f"PRAGMA journal_mode={settings.database.journal_mode}")
                
                # 设置同步模式
                cursor.execute(f"PRAGMA synchronous={settings.database.synchronous}")
                
                # 设置缓存大小（负数表示KB）
                cursor.execute(f"PRAGMA cache_size=-{settings.database.cache_size}")
                
                # 设置临时存储位置
                cursor.execute(f"PRAGMA temp_store={settings.database.temp_store}")
                
                # 设置内存映射大小
                cursor.execute(f"PRAGMA mmap_size={settings.database.mmap_size}")
                
                # 启用外键约束
                cursor.execute("PRAGMA foreign_keys=ON")
                
                # 设置页面大小（只在数据库创建时有效）
                cursor.execute("PRAGMA page_size=4096")
                
                # 设置自动清理
                cursor.execute("PRAGMA auto_vacuum=INCREMENTAL")
                
                cursor.close()
                
                self.logger.debug("SQLite优化参数设置完成")
    
    @contextmanager
    def get_session(self) -> Session:
        """获取数据库会话（上下文管理器）"""
        if not self.session_factory:
            raise RuntimeError("数据库未初始化")
        
        session = self.session_factory()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            self.logger.error(f"数据库操作失败: {e}")
            raise
        finally:
            session.close()
    
    def create_tables(self):
        """创建所有表"""
        try:
            # 先导入所有模型
            if not _import_models():
                self.logger.warning("部分模型导入失败，可能无法创建所有表")
            
            # 创建所有表
            Base.metadata.create_all(self.engine)
            
            # 检查创建的表
            with self.get_session() as session:
                result = session.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))
                tables = [row[0] for row in result.fetchall()]
                self.logger.info(f"数据库表创建完成，共创建 {len(tables)} 张表: {', '.join(tables)}")
                
        except Exception as e:
            self.logger.error(f"创建数据库表失败: {e}")
            raise

        # 表创建完成后再次确保 scan_results 表结构符合最新定义
        self._ensure_scan_results_result_column()

    def _ensure_scan_results_result_column(self):
        """确保 scan_results 表中存在 result 列（用于向后兼容旧库）"""
        if not self.engine:
            return
        try:
            with self.engine.begin() as connection:
                table_exists = connection.execute(
                    text("SELECT name FROM sqlite_master WHERE type='table' AND name='scan_results'")
                ).scalar()
                if not table_exists:
                    return
                
                columns_result = connection.execute(text("PRAGMA table_info('scan_results')"))
                column_names = [row[1] for row in columns_result]
                if "result" not in column_names:
                    connection.execute(text("ALTER TABLE scan_results ADD COLUMN result TEXT"))
                    self.logger.info("已为 scan_results 表添加缺失的 result 列")
        except Exception as e:
            self.logger.error(f"检查/升级 scan_results 表结构失败: {e}")
    
    def drop_tables(self):
        """删除所有表"""
        try:
            Base.metadata.drop_all(self.engine)
            self.logger.info("数据库表删除完成")
        except Exception as e:
            self.logger.error(f"删除数据库表失败: {e}")
            raise
    
    def vacuum_database(self):
        """清理数据库（VACUUM操作）"""
        try:
            with self.engine.connect() as connection:
                connection.execute(text("VACUUM"))
                connection.commit()
            self.logger.info("数据库清理完成")
        except Exception as e:
            self.logger.error(f"数据库清理失败: {e}")
            raise
    
    def analyze_database(self):
        """分析数据库（ANALYZE操作）"""
        try:
            with self.engine.connect() as connection:
                connection.execute(text("ANALYZE"))
                connection.commit()
            self.logger.info("数据库分析完成")
        except Exception as e:
            self.logger.error(f"数据库分析失败: {e}")
            raise
    
    def get_database_info(self) -> Dict[str, Any]:
        """获取数据库信息"""
        try:
            with self.engine.connect() as connection:
                # 获取数据库文件大小
                db_path = settings.get_absolute_path(settings.database.path)
                file_size = db_path.stat().st_size if db_path.exists() else 0
                
                # 获取表信息
                tables_result = connection.execute(text(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ))
                tables = [row[0] for row in tables_result]
                
                # 获取数据库配置
                pragma_queries = [
                    "PRAGMA journal_mode",
                    "PRAGMA synchronous",
                    "PRAGMA cache_size",
                    "PRAGMA temp_store",
                    "PRAGMA mmap_size",
                    "PRAGMA page_size",
                    "PRAGMA auto_vacuum"
                ]
                
                pragma_info = {}
                for query in pragma_queries:
                    result = connection.execute(text(query))
                    key = query.split()[-1]
                    pragma_info[key] = result.scalar()
                
                return {
                    "database_path": str(db_path),
                    "file_size_bytes": file_size,
                    "file_size_mb": round(file_size / 1024 / 1024, 2),
                    "tables": tables,
                    "table_count": len(tables),
                    "pragma_settings": pragma_info
                }
        except Exception as e:
            self.logger.error(f"获取数据库信息失败: {e}")
            return {}
    
    def backup_database(self, backup_path: str):
        """备份数据库"""
        try:
            db_path = settings.get_absolute_path(settings.database.path)
            backup_path_obj = Path(backup_path)
            
            # 确保备份目录存在
            backup_path_obj.parent.mkdir(parents=True, exist_ok=True)
            
            # 使用SQLite的备份API
            with sqlite3.connect(str(db_path)) as source:
                with sqlite3.connect(str(backup_path_obj)) as backup:
                    source.backup(backup)
            
            self.logger.info(f"数据库备份完成: {backup_path}")
        except Exception as e:
            self.logger.error(f"数据库备份失败: {e}")
            raise
    
    def close_all_sessions(self):
        """关闭所有数据库会话"""
        if self.engine:
            self.engine.dispose()
            self.logger.info("所有数据库会话已关闭")
    
    def close(self):
        """关闭数据库连接"""
        if self.engine:
            self.engine.dispose()
            self.logger.info("数据库连接已关闭")


class DatabaseConfig:
    """数据库配置类（向后兼容）"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
    
    def init_database(self):
        """初始化数据库表结构"""
        self.db_manager.create_tables()
    
    def get_connection(self):
        """获取数据库连接（向后兼容）"""
        return self.db_manager.engine.raw_connection()
    
    def get_session(self):
        """获取SQLAlchemy会话"""
        return self.db_manager.get_session()


# 创建数据库管理器实例
db_manager = DatabaseManager()

# 导出engine供其他模块使用
engine = db_manager.engine

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
投资分析系统主入口文件

提供系统初始化、配置加载和主要功能的统一入口。
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

import logging
from typing import Optional

from config.settings import settings
from config.database import DatabaseManager
from core.exceptions import InvestingError



class InvestingApp:
    """投资分析系统主应用类"""
    
    def __init__(self):
        self.db_manager: Optional[DatabaseManager] = None
        self._initialized = False
    
    def initialize(self, force_init: bool = False) -> bool:
        """初始化应用"""
        if self._initialized and not force_init:
            print("Application already initialized")
            return True
        
        try:
            print("Initializing Investing Analysis System...")
            
            # 初始化数据库和创建数据表
            print("Initializing database and creating tables...")
            self.db_manager = DatabaseManager()
            self.db_manager.create_tables()
            
            # 验证数据库连接
            print("Validating database connection...")
            self._validate_database()
            
            self._initialized = True
            print("Application initialized successfully")
            return True
            
        except Exception as e:
            print(f"Failed to initialize application: {e}")
            raise InvestingError(f"Application initialization failed: {str(e)}") from e
    
    def _validate_database(self):
        """验证数据库连接"""
        try:
            # 检查数据库管理器
            if not self.db_manager:
                raise InvestingError("Database manager not initialized")
            
            # 测试数据库连接
            from sqlalchemy import text
            with self.db_manager.get_session() as session:
                result = session.execute(text("SELECT COUNT(*) FROM sqlite_master WHERE type='table'")).scalar()
                print(f"Database connected successfully. Found {result} tables.")
            
        except Exception as e:
            print(f"Database validation failed: {e}")
            raise
    

    
    def get_system_info(self) -> dict:
        """获取系统信息"""
        try:
            info = {
                'application': {
                    'name': 'Investing Analysis System',
                    'version': '1.0.0',
                    'initialized': self._initialized
                },
                'environment': {
                    'python_version': sys.version,
                    'platform': sys.platform,
                    'working_directory': str(Path.cwd()),
                    'project_root': str(project_root)
                },
                'configuration': {
                    'environment': settings.environment.value,
                    'data_path': str(settings.get_data_path())
                }
            }
            
            if self.db_manager:
                info['database'] = self.db_manager.get_database_info()
            
            return info
            
        except Exception as e:
            print(f"Failed to get system info: {e}")
            return {'error': str(e)}
    
    def shutdown(self):
        """关闭应用"""
        try:
            print("Shutting down application...")
            
            # 关闭数据库连接
            if self.db_manager:
                self.db_manager.close_all_sessions()
                print("Database connections closed")
            
            self._initialized = False
            print("Application shutdown completed")
            
        except Exception as e:
            print(f"Error during application shutdown: {e}")
    
    def __enter__(self):
        """上下文管理器入口"""
        self.initialize()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.shutdown()


# 全局应用实例
app = InvestingApp()


def main():
    """主函数"""
    try:
        # 初始化应用
        app.initialize()
        
        # 显示基本信息
        print("=" * 60)
        print("投资分析系统 - 数据库初始化完成")
        print("=" * 60)
        print("✓ 数据库连接成功")
        print("✓ 数据表创建完成")
        print(f"✓ 数据路径: {settings.get_data_path()}")
        print("=" * 60)
        print("系统初始化完成！数据表已准备就绪。")
        print("=" * 60)
        
    except KeyboardInterrupt:
        print("\n用户中断操作")
    except Exception as e:
        print(f"错误: {e}")
        sys.exit(1)
    finally:
        app.shutdown()


if __name__ == "__main__":
    main()
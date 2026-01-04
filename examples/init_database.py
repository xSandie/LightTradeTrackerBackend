#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库初始化脚本

创建所有必要的数据库表
"""

import os
import sys
import logging

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, project_root)

from config.database import db_manager

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

def main():
    """初始化数据库，创建所有表"""
    logger.info("开始初始化数据库...")
    
    try:
        # 创建所有表
        db_manager.create_tables()
        logger.info("数据库初始化完成")
    except Exception as e:
        logger.error(f"数据库初始化失败: {e}")
        raise

if __name__ == "__main__":
    main()

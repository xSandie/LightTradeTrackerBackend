#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
更新北交所股票的交易所信息

这个脚本用于将数据库中8字头的股票代码对应的交易所更新为北交所（BSE）
"""

import sys
import os
import logging
from datetime import datetime

# 添加项目根目录到Python路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, project_root)

from config.database import db_manager
from repositories.a_stock_market_repository import AStockMarketRepository
from core.models import AStockMarket

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def update_bse_stocks():
    """
    更新北交所股票的交易所信息
    
    将所有8字头的股票代码对应的交易所更新为北交所（BSE）
    """
    logger.info("开始更新北交所股票的交易所信息...")
    
    try:
        # 创建仓储实例
        repo = AStockMarketRepository(db_manager)
        
        # 获取所有股票
        stocks = repo.get_all_stocks(is_active=True)
        
        # 筛选8字头的股票
        bse_stocks = [stock for stock in stocks if stock.symbol.startswith('8')]
        
        logger.info(f"找到 {len(bse_stocks)} 只8字头股票")
        
        # 更新交易所信息
        updated_count = 0
        for stock in bse_stocks:
            try:
                # 更新为北交所
                success = repo.update_stock(stock.symbol, exchange='北交所')
                if success:
                    updated_count += 1
                    logger.info(f"成功更新股票 {stock.symbol} ({stock.name}) 的交易所为北交所")
                else:
                    logger.warning(f"更新股票 {stock.symbol} 失败")
            except Exception as e:
                logger.error(f"更新股票 {stock.symbol} 时发生错误: {str(e)}")
        
        logger.info(f"更新完成，共更新 {updated_count}/{len(bse_stocks)} 只股票的交易所信息")
        return True
        
    except Exception as e:
        logger.error(f"更新北交所股票交易所信息时发生错误: {str(e)}")
        return False

if __name__ == "__main__":
    success = update_bse_stocks()
    if success:
        logger.info("北交所股票交易所信息更新成功")
        sys.exit(0)
    else:
        logger.error("北交所股票交易所信息更新失败")
        sys.exit(1)
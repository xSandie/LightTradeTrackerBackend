#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
美股市场Repository

提供美股市场数据的数据库访问功能
"""

import sys
import os
from datetime import datetime, date
from typing import List, Optional, Tuple, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, and_, or_

# 添加项目根目录到路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

from core.models import USStockMarket
from config.database import DatabaseManager


class USStockMarketRepository:
    """美股市场数据访问层"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
    
    def get_stock_count(self) -> int:
        """
        获取股票总数
        
        Returns:
            int: 股票总数
        """
        with self.db_manager.get_session() as session:
            return session.query(USStockMarket).count()
    
    def get_active_stock_count(self) -> int:
        """
        获取活跃股票数
        
        Returns:
            int: 活跃股票数
        """
        with self.db_manager.get_session() as session:
            return session.query(USStockMarket).filter_by(is_active=True).count()
    
    def get_exchanges(self) -> List[str]:
        """
        获取所有交易所列表
        
        Returns:
            List[str]: 交易所列表
        """
        with self.db_manager.get_session() as session:
            result = session.query(USStockMarket.exchange).distinct().filter(
                USStockMarket.exchange.isnot(None)
            ).all()
            return [exchange[0] for exchange in result if exchange[0]]
    
    def get_top_industries(self, limit: int = 10) -> List[Tuple[str, int]]:
        """
        获取主要行业分布
        
        Args:
            limit: 返回的行业数量限制
            
        Returns:
            List[Tuple[str, int]]: 行业名称和股票数量的元组列表
        """
        with self.db_manager.get_session() as session:
            result = session.query(
                USStockMarket.industry,
                func.count(USStockMarket.id).label('count')
            ).filter(
                USStockMarket.industry.isnot(None),
                USStockMarket.industry != ''
            ).group_by(
                USStockMarket.industry
            ).order_by(
                desc('count')
            ).limit(limit).all()
            
            return [(industry, count) for industry, count in result]
    
    def get_last_update_time(self) -> Optional[datetime]:
        """
        获取最后更新时间
        
        Returns:
            Optional[datetime]: 最后更新时间
        """
        with self.db_manager.get_session() as session:
            result = session.query(
                func.max(USStockMarket.last_refreshed_at)
            ).scalar()
            return result
    
    def search_stocks(self, keyword: str, limit: int = 20) -> List[USStockMarket]:
        """
        搜索股票
        
        Args:
            keyword: 搜索关键词（股票代码或名称）
            limit: 最大结果数
            
        Returns:
            List[USStockMarket]: 匹配的股票列表
        """
        with self.db_manager.get_session() as session:
            # 构建搜索条件
            search_pattern = f"%{keyword.upper()}%"
            
            query = session.query(USStockMarket).filter(
                or_(
                    USStockMarket.symbol.ilike(search_pattern),
                    USStockMarket.name.ilike(search_pattern)
                )
            ).filter_by(is_active=True)
            
            # 优先显示精确匹配的结果
            exact_matches = query.filter(
                or_(
                    USStockMarket.symbol == keyword.upper(),
                    USStockMarket.name.ilike(keyword)
                )
            ).all()
            
            if len(exact_matches) >= limit:
                return exact_matches[:limit]
            
            # 如果精确匹配不够，添加模糊匹配结果
            fuzzy_matches = query.filter(
                and_(
                    USStockMarket.symbol != keyword.upper(),
                    USStockMarket.name.notlike(keyword)
                )
            ).limit(limit - len(exact_matches)).all()
            
            return exact_matches + fuzzy_matches
    
    def get_stock_by_symbol(self, symbol: str) -> Optional[USStockMarket]:
        """
        根据股票代码获取股票信息
        
        Args:
            symbol: 股票代码
            
        Returns:
            Optional[USStockMarket]: 股票信息
        """
        with self.db_manager.get_session() as session:
            return session.query(USStockMarket).filter_by(symbol=symbol.upper()).first()
    
    def get_stocks_by_exchange(self, exchange: str) -> List[USStockMarket]:
        """
        根据交易所获取股票列表
        
        Args:
            exchange: 交易所名称
            
        Returns:
            List[USStockMarket]: 股票列表
        """
        with self.db_manager.get_session() as session:
            return session.query(USStockMarket).filter_by(
                exchange=exchange,
                is_active=True
            ).all()
    
    def get_stocks_by_industry(self, industry: str) -> List[USStockMarket]:
        """
        根据行业获取股票列表
        
        Args:
            industry: 行业名称
            
        Returns:
            List[USStockMarket]: 股票列表
        """
        with self.db_manager.get_session() as session:
            return session.query(USStockMarket).filter_by(
                industry=industry,
                is_active=True
            ).all()
    
    def get_recently_listed_stocks(self, days: int = 30) -> List[USStockMarket]:
        """
        获取最近上市的股票
        
        Args:
            days: 最近多少天内上市的股票
            
        Returns:
            List[USStockMarket]: 最近上市的股票列表
        """
        from datetime import timedelta
        
        cutoff_date = date.today() - timedelta(days=days)
        
        with self.db_manager.get_session() as session:
            return session.query(USStockMarket).filter(
                and_(
                    USStockMarket.listing_date >= cutoff_date,
                    USStockMarket.is_active == True
                )
            ).order_by(desc(USStockMarket.listing_date)).all()
    
    def get_stocks_by_market_cap_range(self, min_cap: Optional[float] = None, 
                                     max_cap: Optional[float] = None) -> List[USStockMarket]:
        """
        根据市值范围获取股票列表
        
        Args:
            min_cap: 最小市值
            max_cap: 最大市值
            
        Returns:
            List[USStockMarket]: 符合市值范围的股票列表
        """
        with self.db_manager.get_session() as session:
            query = session.query(USStockMarket).filter_by(is_active=True)
            
            if min_cap is not None:
                query = query.filter(USStockMarket.market_cap >= min_cap)
            
            if max_cap is not None:
                query = query.filter(USStockMarket.market_cap <= max_cap)
            
            return query.order_by(desc(USStockMarket.market_cap)).all()
    
    def update_stock_info(self, symbol: str, **kwargs) -> bool:
        """
        更新股票信息
        
        Args:
            symbol: 股票代码
            **kwargs: 要更新的字段
            
        Returns:
            bool: 是否更新成功
        """
        try:
            with self.db_manager.get_session() as session:
                stock = session.query(USStockMarket).filter_by(symbol=symbol.upper()).first()
                
                if not stock:
                    return False
                
                # 更新字段
                for key, value in kwargs.items():
                    if hasattr(stock, key):
                        setattr(stock, key, value)
                
                # 更新时间戳
                stock.updated_at = datetime.now()
                
                session.commit()
                return True
                
        except Exception:
            return False
    
    def deactivate_stock(self, symbol: str) -> bool:
        """
        停用股票
        
        Args:
            symbol: 股票代码
            
        Returns:
            bool: 是否成功
        """
        return self.update_stock_info(symbol, is_active=False)
    
    def activate_stock(self, symbol: str) -> bool:
        """
        激活股票
        
        Args:
            symbol: 股票代码
            
        Returns:
            bool: 是否成功
        """
        return self.update_stock_info(symbol, is_active=True)
    
    def get_all_stocks(self, is_active: bool = True) -> List[USStockMarket]:
        """
        获取所有美股股票列表
        
        Args:
            is_active: 是否只获取活跃股票，默认True
            
        Returns:
            List[USStockMarket]: 股票列表
        """
        with self.db_manager.get_session() as session:
            query = session.query(USStockMarket)
            
            if is_active:
                query = query.filter_by(is_active=True)
            
            return query.order_by(USStockMarket.symbol).all()
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取美股市场统计信息
        
        Returns:
            Dict[str, Any]: 统计信息字典
        """
        with self.db_manager.get_session() as session:
            # 基本统计
            total_count = session.query(USStockMarket).count()
            active_count = session.query(USStockMarket).filter_by(is_active=True).count()
            
            # 交易所分布
            exchange_stats = session.query(
                USStockMarket.exchange,
                func.count(USStockMarket.id).label('count')
            ).filter(
                USStockMarket.exchange.isnot(None)
            ).group_by(USStockMarket.exchange).all()
            
            # 行业分布（前10）
            industry_stats = session.query(
                USStockMarket.industry,
                func.count(USStockMarket.id).label('count')
            ).filter(
                USStockMarket.industry.isnot(None),
                USStockMarket.industry != ''
            ).group_by(
                USStockMarket.industry
            ).order_by(desc('count')).limit(10).all()
            
            # 市值统计
            market_cap_stats = session.query(
                func.min(USStockMarket.market_cap).label('min_cap'),
                func.max(USStockMarket.market_cap).label('max_cap'),
                func.avg(USStockMarket.market_cap).label('avg_cap')
            ).filter(
                USStockMarket.market_cap.isnot(None)
            ).first()
            
            # 最后更新时间
            last_update = session.query(
                func.max(USStockMarket.last_refreshed_at)
            ).scalar()
            
            return {
                'total_stocks': total_count,
                'active_stocks': active_count,
                'inactive_stocks': total_count - active_count,
                'exchanges': dict(exchange_stats),
                'top_industries': dict(industry_stats),
                'market_cap': {
                    'min': float(market_cap_stats.min_cap) if market_cap_stats.min_cap else None,
                    'max': float(market_cap_stats.max_cap) if market_cap_stats.max_cap else None,
                    'avg': float(market_cap_stats.avg_cap) if market_cap_stats.avg_cap else None
                },
                'last_update': last_update.isoformat() if last_update else None
            }
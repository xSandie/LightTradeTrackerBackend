#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
核心数据模型定义

使用SQLAlchemy ORM定义数据模型，包括股票数据、自选股、分析结果等。
同时提供数据传输对象（DTO）用于数据交换。
"""

from dataclasses import dataclass
from datetime import datetime, date
from typing import Optional, List, Dict, Any
from enum import Enum

from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, Date, BigInteger, Index, DECIMAL, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base

# 导入共享的Base
try:
    from config.database import Base
except ImportError:
    # 如果导入失败，创建本地Base（用于测试等场景）
    Base = declarative_base()


class MarketType(Enum):
    """市场类型"""
    CN = "cn"  # 中国A股
    US = "us"  # 美国股市
    HK = "hk"  # 香港股市


class AnalysisType(Enum):
    """分析类型"""
    LIFTING_ZONE = "lifting_zone"
    BIAS_MA = "bias_ma"
    TD9_COUNT = "td9_count"
    CUSTOM = "custom"


# SQLAlchemy模型定义
class DailyStockData(Base):
    """日线股票数据表（SQLAlchemy模型）"""
    __tablename__ = 'stock_data'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), nullable=False)
    market = Column(String(10), nullable=False)
    date = Column(Date, nullable=False)
    open = Column(DECIMAL(15, 6))
    high = Column(DECIMAL(15, 6))
    low = Column(DECIMAL(15, 6))
    close = Column(DECIMAL(15, 6), nullable=False)
    volume = Column(BigInteger)
    adj_close = Column(DECIMAL(15, 6))
    turnover = Column(DECIMAL(20, 2))  # 成交额
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 创建复合唯一索引
    __table_args__ = (
        Index('idx_stock_symbol_market_date', 'symbol', 'market', 'date', unique=True),
        Index('idx_stock_symbol_market', 'symbol', 'market'),
        Index('idx_stock_date', 'date'),
        Index('idx_stock_symbol_date', 'symbol', 'date'),
    )
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'id': self.id,
            'symbol': self.symbol,
            'market': self.market,
            'date': self.date.isoformat() if self.date else None,
            'open': float(self.open) if self.open else None,
            'high': float(self.high) if self.high else None,
            'low': float(self.low) if self.low else None,
            'close': float(self.close) if self.close else None,
            'volume': self.volume,
            'adj_close': float(self.adj_close) if self.adj_close else None,
            'turnover': float(self.turnover) if self.turnover else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f"<StockData(symbol='{self.symbol}', market='{self.market}', date='{self.date}', close={self.close})>"


class USStockMarket(Base):
    """美股市场股票信息表（SQLAlchemy 模型）"""
    __tablename__ = 'us_stock_market'

    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(32), nullable=False, unique=True)   # 股票代码（交易所标准写法，如 BRK.B）
    name = Column(String(200), nullable=False)                 # 股票名称
    industry = Column(String(120))                             # 行业（yfinance）
    listing_date = Column(Date)                                # 上市日期（以首个交易日近似）
    total_share = Column(BigInteger)                           # 总股本（sharesOutstanding）
    market_cap = Column(DECIMAL(20, 2))                        # 总市值（USD）
    exchange = Column(String(50))                              # 交易所
    is_active = Column(Boolean, default=True)                  # 是否活跃
    remark = Column(Text)                                      # 简短备注
    tags = Column(String(500))                                 # 标签名缓存
    last_refreshed_at = Column(DateTime)                       # 最后刷新时间
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # 创建索引
    __table_args__ = (
        UniqueConstraint('symbol', name='uq_us_stock_symbol'),
        Index('idx_us_stock_symbol', 'symbol', unique=True),
        Index('idx_us_stock_industry', 'industry'),
        Index('idx_us_stock_exchange', 'exchange'),
        Index('idx_us_stock_listing_date', 'listing_date'),
    )
    
    def get_yfinance_symbol(self) -> str:
        """获取yfinance格式的股票代码
        
        Returns:
            str: 美股股票代码，与交易所标准写法相同
        """
        return self.symbol
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'id': self.id,
            'symbol': self.symbol,
            'name': self.name,
            'industry': self.industry,
            'listing_date': self.listing_date.isoformat() if self.listing_date else None,
            'total_share': self.total_share,
            'market_cap': float(self.market_cap) if self.market_cap else None,
            'exchange': self.exchange,
            'is_active': self.is_active,
            'last_refreshed_at': self.last_refreshed_at.isoformat() if self.last_refreshed_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f"<USStockMarket(symbol='{self.symbol}', name='{self.name}', exchange='{self.exchange}')>"



class AStockMarket(Base):
    """A股市场股票信息表（SQLAlchemy模型）"""
    __tablename__ = 'a_stock_market'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), nullable=False, unique=True)  # 股票代码
    name = Column(String(100), nullable=False)  # 股票名称
    industry = Column(String(100))  # 所属行业
    listing_date = Column(Date)  # 上市日期
    total_share = Column(BigInteger)  # 总股本
    market_cap = Column(DECIMAL(20, 2))  # 总市值
    exchange = Column(String(20))  # 交易所（上交所/深交所）
    is_active = Column(Boolean, default=True)  # 是否活跃
    remark = Column(Text)  # 简短备注
    tags = Column(String(500))  # 标签名缓存
    last_refreshed_at = Column(DateTime)  # 最后刷新时间
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 创建索引
    __table_args__ = (
        Index('idx_a_stock_symbol', 'symbol', unique=True),
        Index('idx_a_stock_industry', 'industry'),
        Index('idx_a_stock_exchange', 'exchange'),
        Index('idx_a_stock_listing_date', 'listing_date'),
    )
    
    def get_yfinance_exchange_code(self) -> str:
        """获取yfinance格式的交易所代码
        
        Returns:
            str: 交易所代码 (SS/SZ/BJ)
        """
        if self.exchange == '上交所' or self.exchange == 'SSE':
            return 'SS'
        elif self.exchange == '深交所' or self.exchange == 'SZSE':
            return 'SZ'
        elif self.exchange == '北交所' or self.exchange == 'BSE':
            return 'BJ'
        else:
            # 默认根据股票代码判断
            if self.symbol.startswith(('60', '68', '90')):
                return 'SS'  # 上交所
            elif self.symbol.startswith(('00', '30', '20')):
                return 'SZ'  # 深交所
            elif self.symbol.startswith('8'):
                return 'BJ'  # 北交所
            else:
                return 'SS'  # 默认上交所
    
    def get_yfinance_symbol(self) -> str:
        """获取yfinance格式的股票代码
        
        Returns:
            str: 格式为 'XXXXXX.SS' 或 'XXXXXX.SZ' 的股票代码
        """
        exchange_code = self.get_yfinance_exchange_code()
        return f"{self.symbol}.{exchange_code}"
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'id': self.id,
            'symbol': self.symbol,
            'name': self.name,
            'industry': self.industry,
            'listing_date': self.listing_date.isoformat() if self.listing_date else None,
            'total_share': self.total_share,
            'market_cap': float(self.market_cap) if self.market_cap else None,
            'exchange': self.exchange,
            'is_active': self.is_active,
            'last_refreshed_at': self.last_refreshed_at.isoformat() if self.last_refreshed_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f"<AStockMarket(symbol='{self.symbol}', name='{self.name}', exchange='{self.exchange}')>"


class Watchlist(Base):
    """自选股表（SQLAlchemy模型）"""
    __tablename__ = 'watchlist'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), nullable=False)
    name = Column(String(100), nullable=False)
    market = Column(String(10), nullable=False)
    source = Column(String(50), nullable=False)  # 数据来源
    category = Column(String(50), default='default')  # 分类
    notes = Column(Text)  # 备注
    is_active = Column(Boolean, default=True)  # 是否激活
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 创建索引
    __table_args__ = (
        Index('idx_watchlist_symbol_market_source', 'symbol', 'market', 'source', unique=True),
        Index('idx_watchlist_symbol_market', 'symbol', 'market'),
        Index('idx_watchlist_source', 'source'),
        Index('idx_watchlist_category', 'category'),
    )
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'id': self.id,
            'symbol': self.symbol,
            'name': self.name,
            'market': self.market,
            'source': self.source,
            'category': self.category,
            'notes': self.notes,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f"<Watchlist(symbol='{self.symbol}', name='{self.name}', market='{self.market}')>"


class Tag(Base):
    """标签表"""
    __tablename__ = 'tags'

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), unique=True, nullable=False)
    color = Column(String(7))  # Hex color code
    created_at = Column(DateTime, default=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'name': self.name,
            'color': self.color,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class StockTag(Base):
    """股票-标签关联表"""
    __tablename__ = 'stock_tags'

    stock_symbol = Column(String(32), nullable=False)
    stock_market = Column(String(10), nullable=False)
    tag_id = Column(Integer, nullable=False)

    __table_args__ = (
        UniqueConstraint('stock_symbol', 'stock_market', 'tag_id', name='uq_stock_tag'),
        Index('idx_stock_tag_stock', 'stock_symbol', 'stock_market'),
        Index('idx_stock_tag_tag', 'tag_id'),
        {"sqlite_autoincrement": True}, # Though this is a link table, using composite PK usually.
    )
    
    # Using a composite primary key is standard for link tables, but here we can just use the columns
    # and rely on the UniqueConstraint. However, SQLAlchemy requires a PK.
    # So I will make them PKs.
    __mapper_args__ = {
        "primary_key": [stock_symbol, stock_market, tag_id]
    }


class StockNote(Base):
    """股票笔记表"""
    __tablename__ = 'stock_notes'

    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(32), nullable=False)
    market = Column(String(10), nullable=False)
    title = Column(String(200))
    content = Column(Text)
    rating = Column(Integer)  # 1-5
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    __table_args__ = (
        Index('idx_stock_note_stock', 'symbol', 'market'),
    )

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'symbol': self.symbol,
            'market': self.market,
            'title': self.title,
            'content': self.content,
            'rating': self.rating,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class ScanResult(Base):
    """扫描结果任务记录表"""
    __tablename__ = 'scan_results'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    strategy_name = Column(String(50), nullable=False)  # 策略名称 (e.g., 'near_ma', 'td9')
    start_time = Column(DateTime, default=datetime.now)  # 扫描开始时间
    task_id = Column(String(50), unique=True, nullable=False)  # Celery Task ID
    status = Column(String(20), default='PENDING')  # 扫描状态 (PENDING, STARTED, SUCCESS, FAILURE, REVOKED, etc.)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    __table_args__ = (
        Index('idx_scan_result_task_id', 'task_id', unique=True),
        Index('idx_scan_result_strategy', 'strategy_name'),
        Index('idx_scan_result_start_time', 'start_time'),
    )
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'strategy_name': self.strategy_name,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'task_id': self.task_id,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

# 数据传输对象（DTO）
@dataclass
class DailyStockDataDTO:
    """股票数据传输对象"""
    symbol: str
    market: str
    date: str
    open: float
    high: float
    low: float
    close: float
    volume: int
    adj_close: Optional[float] = None
    turnover: Optional[float] = None
    
    @classmethod
    def from_model(cls, model: DailyStockData) -> 'DailyStockDataDTO':
        """从SQLAlchemy模型创建DTO"""
        return cls(
            symbol=model.symbol,
            market=model.market,
            date=model.date.isoformat() if model.date else '',
            open=float(model.open) if model.open else 0.0,
            high=float(model.high) if model.high else 0.0,
            low=float(model.low) if model.low else 0.0,
            close=float(model.close) if model.close else 0.0,
            volume=model.volume or 0,
            adj_close=float(model.adj_close) if model.adj_close else None,
            turnover=float(model.turnover) if model.turnover else None
        )
    
    def to_model(self) -> DailyStockData:
        """转换为SQLAlchemy模型"""
        return DailyStockData(
            symbol=self.symbol,
            market=self.market,
            date=datetime.strptime(self.date, '%Y-%m-%d').date() if self.date else None,
            open=self.open,
            high=self.high,
            low=self.low,
            close=self.close,
            volume=self.volume,
            adj_close=self.adj_close,
            turnover=self.turnover
        )


@dataclass
class AStockMarketDTO:
    """A股市场股票传输对象"""
    symbol: str
    name: str
    industry: Optional[str] = None
    listing_date: Optional[str] = None
    total_share: Optional[int] = None
    market_cap: Optional[float] = None
    exchange: Optional[str] = None
    is_active: bool = True
    
    @classmethod
    def from_model(cls, model: 'AStockMarket') -> 'AStockMarketDTO':
        """从SQLAlchemy模型创建DTO"""
        return cls(
            symbol=model.symbol,
            name=model.name,
            industry=model.industry,
            listing_date=model.listing_date.isoformat() if model.listing_date else None,
            total_share=model.total_share,
            market_cap=float(model.market_cap) if model.market_cap else None,
            exchange=model.exchange,
            is_active=model.is_active
        )
    
    def to_model(self) -> 'AStockMarket':
        """转换为SQLAlchemy模型"""
        from datetime import datetime as dt
        return AStockMarket(
            symbol=self.symbol,
            name=self.name,
            industry=self.industry,
            listing_date=dt.fromisoformat(self.listing_date).date() if self.listing_date else None,
            total_share=self.total_share,
            market_cap=self.market_cap,
            exchange=self.exchange,
            is_active=self.is_active
        )


@dataclass
class WatchlistItemDTO:
    """自选股传输对象"""
    symbol: str
    name: str
    market: str
    source: str
    category: str = "default"
    notes: Optional[str] = None
    is_active: bool = True
    
    @classmethod
    def from_model(cls, model: Watchlist) -> 'WatchlistItemDTO':
        """从SQLAlchemy模型创建DTO"""
        return cls(
            symbol=model.symbol,
            name=model.name,
            market=model.market,
            source=model.source,
            category=model.category or "default",
            notes=model.notes,
            is_active=model.is_active
        )
    
    def to_model(self) -> Watchlist:
        """转换为SQLAlchemy模型"""
        return Watchlist(
            symbol=self.symbol,
            name=self.name,
            market=self.market,
            source=self.source,
            category=self.category,
            notes=self.notes,
            is_active=self.is_active
        )


@dataclass
class QueryParams:
    """查询参数"""
    symbol: Optional[str] = None
    market: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    limit: Optional[int] = None
    offset: Optional[int] = None
    order_by: str = 'date'
    order_desc: bool = False

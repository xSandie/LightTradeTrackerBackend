#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一配置管理

提供应用程序的所有配置项管理，包括数据库配置、API配置、缓存配置等。
支持环境变量覆盖和多环境配置。
"""

import os
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum


class Environment(Enum):
    """环境类型"""
    DEVELOPMENT = "development"
    TESTING = "testing"
    PRODUCTION = "production"


class MarketType(Enum):
    """市场类型"""
    CN = "cn"  # 中国A股
    US = "us"  # 美国股市
    HK = "hk"  # 香港股市


@dataclass
class DatabaseSettings:
    """数据库配置"""
    path: str
    journal_mode: str = "WAL"
    synchronous: str = "NORMAL"
    cache_size: int = 10000
    temp_store: str = "MEMORY"
    mmap_size: int = 268435456  # 256MB
    timeout: int = 30
    check_same_thread: bool = False


@dataclass
class CacheSettings:
    """缓存配置"""
    type: str = "file"  # file, redis, memory
    ttl: int = 3600  # 默认1小时
    max_size: int = 1000  # 最大缓存条目数
    directory: str = "data/cache"


@dataclass
class DataSourceSettings:
    """数据源配置
    
    用于配置股票数据获取的默认数据源和相关参数。
    支持的数据源包括：
    - yfinance: Yahoo Finance数据源，支持全球股票数据
    - akshare: AKShare数据源，主要支持中国A股数据
    """
    default_source: str = "yfinance"  # 默认数据源: yfinance, akshare
    fallback_source: str = "akshare"  # 备用数据源，当默认数据源失败时使用
    enable_fallback: bool = True  # 是否启用备用数据源
    

@dataclass
class APISettings:
    """API配置"""
    timeout: int = 30
    retry_times: int = 3
    retry_delay: float = 1.0
    user_agent: str = "StockAnalysis/1.0"
    rate_limit: int = 100  # 每分钟请求数


@dataclass
class LoggingSettings:
    """日志配置"""
    level: str = "INFO"
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    file_path: str = "data/logs/app.log"
    max_file_size: int = 10 * 1024 * 1024  # 10MB
    backup_count: int = 5
    console_output: bool = True
    # 错误日志配置
    error_log_dir: str = "data/logs"
    error_log_filename_format: str = "stock_refresh_errors_{timestamp}.csv"


@dataclass
class ExportSettings:
    """导出配置"""
    directory: str = "data/exports"
    json_format: bool = True
    csv_format: bool = True
    filename_timestamp_format: str = "%Y%m%d_%H%M%S"


@dataclass
class RedisSettings:
    """Redis配置"""
    host: str = "localhost"
    port: int = 6379
    db: int = 0
    password: Optional[str] = None

    @property
    def url(self) -> str:
        auth = f":{self.password}@" if self.password else ""
        return f"redis://{auth}{self.host}:{self.port}/{self.db}"


@dataclass
class CelerySettings:
    """Celery配置"""
    broker_url: str = "redis://localhost:6379/0"
    result_backend: str = "redis://localhost:6379/0"
    task_serializer: str = "json"
    result_serializer: str = "json"
    accept_content: list = None
    timezone: str = "Asia/Shanghai"
    result_expires: int = 60 * 60 * 24 * 7

    def __post_init__(self):
        if self.accept_content is None:
            self.accept_content = ["json"]


@dataclass
class ProxySettings:
    """代理配置"""
    http_proxy: Optional[str] = None
    https_proxy: Optional[str] = None
    
    @property
    def proxies(self) -> Dict[str, str]:
        """获取代理字典"""
        p = {}
        if self.http_proxy:
            p['http'] = self.http_proxy
        if self.https_proxy:
            p['https'] = self.https_proxy
        return p


class Settings:
    """应用程序配置管理"""
    
    def __init__(self):
        self.environment = self._get_environment()
        self.debug = self._get_bool_env("DEBUG", self.environment == Environment.DEVELOPMENT)
        
        # 项目根目录
        self.project_root = Path(__file__).parent.parent
        
        # 代理配置
        self.proxy = ProxySettings(
            http_proxy=self._get_env("HTTP_PROXY", "http://127.0.0.1:1087"),
            https_proxy=self._get_env("HTTPS_PROXY", "http://127.0.0.1:1087")
        )
        
        # 数据库配置
        self.database = DatabaseSettings(
            path=self._get_env("DB_PATH", "data/databases/stock_data.db"),
            journal_mode=self._get_env("SQLITE_JOURNAL_MODE", "WAL"),
            synchronous=self._get_env("SQLITE_SYNCHRONOUS", "NORMAL"),
            cache_size=self._get_int_env("SQLITE_CACHE_SIZE", 10000),
            temp_store=self._get_env("SQLITE_TEMP_STORE", "MEMORY"),
            mmap_size=self._get_int_env("SQLITE_MMAP_SIZE", 268435456),
            timeout=self._get_int_env("DB_TIMEOUT", 30),
            check_same_thread=self._get_bool_env("DB_CHECK_SAME_THREAD", False)
        )
        
        # # 缓存配置
        # self.cache = CacheSettings(
        #     type=self._get_env("CACHE_TYPE", "file"),
        #     ttl=self._get_int_env("CACHE_TTL", 3600),
        #     max_size=self._get_int_env("CACHE_MAX_SIZE", 1000),
        #     directory=self._get_env("CACHE_DIR", "data/cache")
        # )
        
        # 数据源配置
        self.data_source = DataSourceSettings(
            default_source=self._get_env("DATA_SOURCE_DEFAULT", "yfinance"),
            fallback_source=self._get_env("DATA_SOURCE_FALLBACK", "akshare"),
            enable_fallback=self._get_bool_env("DATA_SOURCE_ENABLE_FALLBACK", True)
        )
        
        # API配置
        self.api = APISettings(
            timeout=self._get_int_env("API_TIMEOUT", 30),
            retry_times=self._get_int_env("API_RETRY_TIMES", 3),
            retry_delay=self._get_float_env("API_RETRY_DELAY", 1.0),
            user_agent=self._get_env("API_USER_AGENT", "StockAnalysis/1.0"),
            rate_limit=self._get_int_env("API_RATE_LIMIT", 100)
        )
        
        # 日志配置
        self.logging = LoggingSettings(
            level=self._get_env("LOG_LEVEL", "INFO"),
            format=self._get_env("LOG_FORMAT", "%(asctime)s - %(name)s - %(levelname)s - %(message)s"),
            file_path=self._get_env("LOG_FILE_PATH", "data/logs/app.log"),
            max_file_size=self._get_int_env("LOG_MAX_FILE_SIZE", 10 * 1024 * 1024),
            backup_count=self._get_int_env("LOG_BACKUP_COUNT", 5),
            console_output=self._get_bool_env("LOG_CONSOLE_OUTPUT", True),
            error_log_dir=self._get_env("ERROR_LOG_DIR", "data/logs"),
            error_log_filename_format=self._get_env("ERROR_LOG_FILENAME_FORMAT", "stock_refresh_errors_{timestamp}.csv")
        )
        
        # 导出配置
        self.export = ExportSettings(
            directory=self._get_env("EXPORT_DIR", "data/exports"),
            json_format=self._get_bool_env("EXPORT_JSON_FORMAT", True),
            csv_format=self._get_bool_env("EXPORT_CSV_FORMAT", True),
            filename_timestamp_format=self._get_env("EXPORT_FILENAME_TIMESTAMP_FORMAT", "%Y%m%d_%H%M%S")
        )

        # Redis配置
        self.redis = RedisSettings(
            host=self._get_env("REDIS_HOST", "localhost"),
            port=self._get_int_env("REDIS_PORT", 6379),
            db=self._get_int_env("REDIS_DB", 0),
            password=self._get_env("REDIS_PASSWORD", None)
        )

        # Celery配置
        self.celery = CelerySettings(
            broker_url=self._get_env("CELERY_BROKER_URL", self.redis.url),
            result_backend=self._get_env("CELERY_RESULT_BACKEND", self.redis.url),
            timezone=self._get_env("CELERY_TIMEZONE", "Asia/Shanghai"),
            result_expires=self._get_int_env("CELERY_RESULT_EXPIRES", 60 * 60 * 24 * 7)
        )
    
    # 支持的市场配置
    SUPPORTED_MARKETS = ["cn", "us", "hk"]
    
    # 市场配置
    MARKET_CONFIGS = {
        "cn": {
            "name": "中国A股",
            "timezone": "Asia/Shanghai",
            "currency": "CNY",
            "trading_hours": {"start": "09:30", "end": "15:00"},
            "data_sources": ["yfinance", "akshare"]
        },
        "us": {
            "name": "美国股市",
            "timezone": "America/New_York",
            "currency": "USD",
            "trading_hours": {"start": "09:30", "end": "16:00"},
            "data_sources": ["yfinance"]
        },
        "hk": {
            "name": "香港股市",
            "timezone": "Asia/Hong_Kong",
            "currency": "HKD",
            "trading_hours": {"start": "09:30", "end": "16:00"},
            "data_sources": ["yfinance"]
        }
    }
    
    @classmethod
    def get_market_config(cls, market: str) -> Dict[str, Any]:
        """获取市场配置"""
        return cls.MARKET_CONFIGS.get(market, {})
    
    @classmethod
    def validate_market(cls, market: str) -> bool:
        """验证市场代码"""
        return market in cls.SUPPORTED_MARKETS
    
    def get_data_path(self, *paths) -> Path:
        """获取数据路径"""
        base_path = self.project_root / "data"
        return base_path.joinpath(*paths)
    
    def get_absolute_path(self, relative_path: str) -> Path:
        """获取绝对路径"""
        if os.path.isabs(relative_path):
            return Path(relative_path)
        return self.project_root / relative_path
    
    def get_error_log_path(self, timestamp: Optional[str] = None) -> str:
        """获取错误日志文件路径"""
        from datetime import datetime
        if timestamp is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        filename = self.logging.error_log_filename_format.format(timestamp=timestamp)
        log_dir = self.get_absolute_path(self.logging.error_log_dir)
        return str(log_dir / filename)
    
    def get_export_path(self, *paths) -> Path:
        """获取导出路径"""
        base_path = self.project_root / self.export.directory
        return base_path.joinpath(*paths)
    
    def _get_environment(self) -> Environment:
        """获取当前环境"""
        env_str = os.getenv("ENVIRONMENT", "development").lower()
        try:
            return Environment(env_str)
        except ValueError:
            return Environment.DEVELOPMENT
    
    def _get_env(self, key: str, default: str = "") -> str:
        """获取环境变量"""
        return os.getenv(key, default)
    
    def _get_int_env(self, key: str, default: int = 0) -> int:
        """获取整数环境变量"""
        try:
            return int(os.getenv(key, str(default)))
        except ValueError:
            return default
    
    def _get_float_env(self, key: str, default: float = 0.0) -> float:
        """获取浮点数环境变量"""
        try:
            return float(os.getenv(key, str(default)))
        except ValueError:
            return default
    
    def _get_bool_env(self, key: str, default: bool = False) -> bool:
        """获取布尔环境变量"""
        value = os.getenv(key, "").lower()
        if value in ("true", "1", "yes", "on"):
            return True
        elif value in ("false", "0", "no", "off"):
            return False
        return default
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "environment": self.environment.value,
            "debug": self.debug,
            "project_root": str(self.project_root),
            "database": {
                "path": self.database.path,
                "journal_mode": self.database.journal_mode,
                "synchronous": self.database.synchronous,
                "cache_size": self.database.cache_size,
                "temp_store": self.database.temp_store,
                "mmap_size": self.database.mmap_size,
                "timeout": self.database.timeout,
                "check_same_thread": self.database.check_same_thread
            },
            "cache": {
                "type": self.cache.type,
                "ttl": self.cache.ttl,
                "max_size": self.cache.max_size,
                "directory": self.cache.directory
            },
            "api": {
                "timeout": self.api.timeout,
                "retry_times": self.api.retry_times,
                "retry_delay": self.api.retry_delay,
                "user_agent": self.api.user_agent,
                "rate_limit": self.api.rate_limit
            },
            "logging": {
                "level": self.logging.level,
                "format": self.logging.format,
                "file_path": self.logging.file_path,
                "max_file_size": self.logging.max_file_size,
                "backup_count": self.logging.backup_count,
                "console_output": self.logging.console_output
            }
        }


# 全局配置实例
settings = Settings()

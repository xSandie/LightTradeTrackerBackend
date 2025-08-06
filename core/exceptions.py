#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
核心异常类定义

定义项目中使用的自定义异常类，提供更精确的错误处理和调试信息。
"""

from typing import Optional, Dict, Any


class InvestingError(Exception):
    """投资分析项目基础异常类"""
    
    def __init__(self, message: str, error_code: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.details = details or {}
    
    def __str__(self):
        if self.error_code:
            return f"[{self.error_code}] {self.message}"
        return self.message
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'error_type': self.__class__.__name__,
            'message': self.message,
            'error_code': self.error_code,
            'details': self.details
        }


class DatabaseError(InvestingError):
    """数据库相关异常"""
    pass


class DatabaseConnectionError(DatabaseError):
    """数据库连接异常"""
    pass


class DatabaseQueryError(DatabaseError):
    """数据库查询异常"""
    pass


class DatabaseIntegrityError(DatabaseError):
    """数据库完整性异常"""
    pass


class DataError(InvestingError):
    """数据相关异常"""
    pass


class DataNotFoundError(DataError):
    """数据未找到异常"""
    pass


class DataValidationError(DataError):
    """数据验证异常"""
    pass


class DataFormatError(DataError):
    """数据格式异常"""
    pass


class DataSourceError(DataError):
    """数据源异常"""
    pass


class APIError(InvestingError):
    """API相关异常"""
    pass


class APIConnectionError(APIError):
    """API连接异常"""
    pass


class APIRateLimitError(APIError):
    """API限流异常"""
    pass


class APIAuthenticationError(APIError):
    """API认证异常"""
    pass


class APIResponseError(APIError):
    """API响应异常"""
    pass


class AnalysisError(InvestingError):
    """分析相关异常"""
    pass


class AnalysisParameterError(AnalysisError):
    """分析参数异常"""
    pass


class AnalysisDataError(AnalysisError):
    """分析数据异常"""
    pass


class AnalysisComputationError(AnalysisError):
    """分析计算异常"""
    pass


class StockAnalysisException(AnalysisError):
    """股票分析异常"""
    pass


class ConfigurationError(InvestingError):
    """配置相关异常"""
    pass


class ConfigurationNotFoundError(ConfigurationError):
    """配置未找到异常"""
    pass


class ConfigurationValidationError(ConfigurationError):
    """配置验证异常"""
    pass


class FileError(InvestingError):
    """文件相关异常"""
    pass


class FileNotFoundError(FileError):
    """文件未找到异常"""
    pass


class FilePermissionError(FileError):
    """文件权限异常"""
    pass


class FileFormatError(FileError):
    """文件格式异常"""
    pass


class ValidationError(InvestingError):
    """验证异常"""
    pass


class ParameterValidationError(ValidationError):
    """参数验证异常"""
    pass


class BusinessLogicError(InvestingError):
    """业务逻辑异常"""
    pass


class ServiceError(InvestingError):
    """服务层异常"""
    pass


class ServiceUnavailableError(ServiceError):
    """服务不可用异常"""
    pass


class ServiceTimeoutError(ServiceError):
    """服务超时异常"""
    pass


class RepositoryError(InvestingError):
    """仓储层异常"""
    pass


class RepositoryConnectionError(RepositoryError):
    """仓储连接异常"""
    pass


class RepositoryOperationError(RepositoryError):
    """仓储操作异常"""
    pass


class CacheError(InvestingError):
    """缓存相关异常"""
    pass


class CacheConnectionError(CacheError):
    """缓存连接异常"""
    pass


class CacheOperationError(CacheError):
    """缓存操作异常"""
    pass


class NetworkError(InvestingError):
    """网络相关异常"""
    pass


class NetworkConnectionError(NetworkError):
    """网络连接异常"""
    pass


class NetworkTimeoutError(NetworkError):
    """网络超时异常"""
    pass


class SecurityError(InvestingError):
    """安全相关异常"""
    pass


class AuthenticationError(SecurityError):
    """认证异常"""
    pass


class AuthorizationError(SecurityError):
    """授权异常"""
    pass


class ResourceError(InvestingError):
    """资源相关异常"""
    pass


class ResourceNotFoundError(ResourceError):
    """资源未找到异常"""
    pass


class ResourceExhaustedError(ResourceError):
    """资源耗尽异常"""
    pass


class PerformanceError(InvestingError):
    """性能相关异常"""
    pass


class MemoryError(PerformanceError):
    """内存异常"""
    pass


class TimeoutError(PerformanceError):
    """超时异常"""
    pass


# 异常处理工具函数
def handle_exception(func):
    """异常处理装饰器"""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except InvestingError:
            # 重新抛出自定义异常
            raise
        except Exception as e:
            # 将标准异常包装为自定义异常
            raise InvestingError(
                message=f"Unexpected error in {func.__name__}: {str(e)}",
                error_code="UNEXPECTED_ERROR",
                details={'function': func.__name__, 'original_error': str(e)}
            ) from e
    return wrapper


def create_error_response(error: InvestingError) -> Dict[str, Any]:
    """创建错误响应"""
    return {
        'success': False,
        'error': error.to_dict(),
        'timestamp': None  # 可以在调用时添加时间戳
    }


def is_retryable_error(error: Exception) -> bool:
    """判断异常是否可重试"""
    retryable_errors = (
        NetworkTimeoutError,
        APIConnectionError,
        DatabaseConnectionError,
        ServiceTimeoutError,
        CacheConnectionError
    )
    return isinstance(error, retryable_errors)


def get_error_severity(error: Exception) -> str:
    """获取错误严重程度"""
    critical_errors = (
        DatabaseConnectionError,
        SecurityError,
        ResourceExhaustedError
    )
    
    warning_errors = (
        DataNotFoundError,
        APIRateLimitError,
        CacheError
    )
    
    if isinstance(error, critical_errors):
        return "critical"
    elif isinstance(error, warning_errors):
        return "warning"
    else:
        return "error"
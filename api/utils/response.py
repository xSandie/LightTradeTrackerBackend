from flask import jsonify
from typing import Any, Optional, Union

class APIResponse:
    """标准化API响应封装"""
    
    @staticmethod
    def success(data: Any = None, message: str = "success", code: int = 200):
        """
        成功响应
        :param data: 业务数据
        :param message: 消息提示
        :param code: 状态码，默认200
        """
        return jsonify({
            "code": code,
            "message": message,
            "data": data
        }), 200

    @staticmethod
    def error(message: str = "error", code: int = 400, data: Any = None, status_code: int = None):
        """
        错误响应
        :param message: 错误信息
        :param code: 业务错误码，默认400
        :param data: 附加数据
        :param status_code: HTTP状态码，默认与code相同（如果code是有效的HTTP状态码），否则400
        """
        if status_code is None:
            status_code = code if 100 <= code <= 599 else 400
            
        return jsonify({
            "code": code,
            "message": message,
            "data": data
        }), status_code

    @staticmethod
    def page(items: list, total: int, page: int, per_page: int, message: str = "success"):
        """
        分页响应
        """
        import math
        return jsonify({
            "code": 200,
            "message": message,
            "data": {
                "items": items,
                "total": total,
                "page": page,
                "per_page": per_page,
                "pages": math.ceil(total / per_page) if per_page > 0 else 0
            }
        }), 200

from flask import Flask, jsonify
from config.settings import settings

def create_app():
    """创建Flask应用"""
    app = Flask(__name__)
    
    # 配置
    app.config['SECRET_KEY'] = settings._get_env("SECRET_KEY", "dev")
    
    # 注册蓝图
    from api.endpoints import api_bp
    app.register_blueprint(api_bp, url_prefix='/api/v1')
    
    # 注册错误处理
    register_error_handlers(app)
    
    return app

def register_error_handlers(app):
    @app.errorhandler(404)
    def not_found(e):
        return jsonify({
            "code": 404,
            "message": "Not Found",
            "data": None
        }), 404

    @app.errorhandler(500)
    def server_error(e):
        return jsonify({
            "code": 500,
            "message": "Internal Server Error",
            "data": str(e) if settings.debug else None
        }), 500

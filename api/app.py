from flask import Flask
from config.settings import settings
from api.utils.response import APIResponse
from werkzeug.exceptions import HTTPException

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
        return APIResponse.error(message="Not Found", code=404, status_code=404)

    @app.errorhandler(500)
    def server_error(e):
        data = str(e) if settings.debug else None
        return APIResponse.error(message="Internal Server Error", code=500, data=data, status_code=500)
    
    @app.errorhandler(400)
    def bad_request(e):
        # Handle 400 Bad Request specifically (often from invalid JSON or request format)
        return APIResponse.error(message=e.description if hasattr(e, 'description') else "Bad Request", code=400, status_code=400)
        
    @app.errorhandler(422)
    def unprocessable_entity(e):
        # Handle webargs/marshmallow validation errors
        # webargs typically raises 422 with json payload in e.data['messages']
        messages = e.data.get("messages") if hasattr(e, "data") else str(e)
        return APIResponse.error(message="Validation Error", code=422, data=messages, status_code=422)

    @app.errorhandler(Exception)
    def handle_exception(e):
        if isinstance(e, HTTPException):
            return APIResponse.error(
                message=e.description, 
                code=e.code, 
                status_code=e.code
            )
        
        # Catch all other exceptions as 500
        data = str(e) if settings.debug else None
        return APIResponse.error(message="Unexpected Error", code=500, data=data, status_code=500)

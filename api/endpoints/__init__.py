from flask import Blueprint

api_bp = Blueprint('api_v1', __name__)

from api.endpoints.stocks import stocks_bp
from api.endpoints.tasks import tasks_bp
from api.endpoints.tags import tags_bp
from api.endpoints.scans import scans_bp
from api.endpoints.notes import notes_bp

api_bp.register_blueprint(stocks_bp, url_prefix='/stocks')
api_bp.register_blueprint(tasks_bp, url_prefix='/tasks')
api_bp.register_blueprint(tags_bp, url_prefix='/tags')
api_bp.register_blueprint(scans_bp, url_prefix='/scans')
api_bp.register_blueprint(notes_bp, url_prefix='/notes')

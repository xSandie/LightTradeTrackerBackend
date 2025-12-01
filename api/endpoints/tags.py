from flask import Blueprint
from webargs import fields, validate
from webargs.flaskparser import use_args
from api.utils.response import APIResponse
from repositories.tag_repository import TagRepository
from config.database import DatabaseManager

tags_bp = Blueprint('tags', __name__)

@tags_bp.route('', methods=['GET'])
def get_tags():
    """获取所有标签"""
    db_manager = DatabaseManager()
    repo = TagRepository(db_manager)
    
    with db_manager.get_session() as session:
        tags = repo.get_all()
        return APIResponse.success(data=[t.to_dict() for t in tags])

@tags_bp.route('/<tag_name>/stocks', methods=['GET'])
def get_stocks_by_tag(tag_name):
    """获取指定标签的股票"""
    db_manager = DatabaseManager()
    repo = TagRepository(db_manager)
    
    stocks = repo.get_stocks_by_tag(tag_name)
    return APIResponse.success(data=stocks)

@tags_bp.route('/stocks', methods=['POST'])
@use_args({
    "symbol": fields.Str(required=True),
    "market": fields.Str(required=True, validate=validate.OneOf(["cn", "us"])),
    "tag": fields.Str(required=True)
}, location="json")
def add_tag_to_stock(args):
    """给股票添加标签"""
    db_manager = DatabaseManager()
    repo = TagRepository(db_manager)
    
    success = repo.add_tag_to_stock(args['symbol'], args['market'], args['tag'])
    if success:
        return APIResponse.success(message=f"Tag '{args['tag']}' added to {args['symbol']}")
    else:
        return APIResponse.success(message=f"Tag '{args['tag']}' already exists on {args['symbol']}")

@tags_bp.route('/stocks', methods=['DELETE'])
@use_args({
    "symbol": fields.Str(required=True),
    "market": fields.Str(required=True, validate=validate.OneOf(["cn", "us"])),
    "tag": fields.Str(required=True)
}, location="json")
def remove_tag_from_stock(args):
    """从股票移除标签"""
    db_manager = DatabaseManager()
    repo = TagRepository(db_manager)
    
    success = repo.remove_tag_from_stock(args['symbol'], args['market'], args['tag'])
    if success:
        return APIResponse.success(message=f"Tag '{args['tag']}' removed from {args['symbol']}")
    else:
        return APIResponse.error(message="Tag or relationship not found", code=404)

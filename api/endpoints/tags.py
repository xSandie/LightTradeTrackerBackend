from flask import Blueprint
from webargs import fields, validate
from webargs.flaskparser import use_args
from api.utils.response import APIResponse
from api.schemas.tag_schemas import create_tag_args, update_tag_args
from core.models import Tag

from repositories.tag_repository import TagRepository
from config.database import DatabaseManager

tags_bp = Blueprint('tags', __name__)

@tags_bp.route('', methods=['GET'])
@use_args({"keyword": fields.Str(load_default=None)}, location="query")
def get_tags(args):
    """获取所有标签"""
    keyword = args.get('keyword')
    db_manager = DatabaseManager()
    repo = TagRepository(db_manager)
    
    with db_manager.get_session() as session:
        tags = repo.get_all(keyword=keyword)
        return APIResponse.success(data=[t.to_dict() for t in tags])

@tags_bp.route('', methods=['POST'])
@use_args(create_tag_args, location="json")
def create_tag(args):
    """创建新标签"""
    db_manager = DatabaseManager()
    repo = TagRepository(db_manager)
    
    # Check if exists
    with db_manager.get_session() as session:
        existing = session.query(Tag).filter(Tag.name == args['name']).first()
        if existing:
            return APIResponse.error(message=f"Tag '{args['name']}' already exists", code=400)
    
    try:
        tag = Tag(name=args['name'], color=args.get('color'))
        created_tag = repo.create(tag)
        return APIResponse.success(data=created_tag.to_dict(), message="Tag created successfully")
    except Exception as e:
        return APIResponse.error(message=f"Failed to create tag: {str(e)}")

@tags_bp.route('/<int:tag_id>', methods=['PUT'])
@use_args(update_tag_args, location="json")
def update_tag(args, tag_id):
    """更新标签"""
    db_manager = DatabaseManager()
    repo = TagRepository(db_manager)
    
    tag = repo.get_by_id(tag_id)
    if not tag:
        return APIResponse.error(message="Tag not found", code=404)
    
    # Update fields
    if args.get('name'):
        # Check duplicate name
        with db_manager.get_session() as session:
            existing = session.query(Tag).filter(Tag.name == args['name'], Tag.id != tag_id).first()
            if existing:
                return APIResponse.error(message=f"Tag name '{args['name']}' already taken", code=400)
        tag.name = args['name']
        
    if args.get('color') is not None:
        tag.color = args['color']
        
    try:
        updated_tag = repo.update(tag)
        return APIResponse.success(data=updated_tag.to_dict(), message="Tag updated successfully")
    except Exception as e:
        return APIResponse.error(message=f"Failed to update tag: {str(e)}")

@tags_bp.route('/<int:tag_id>', methods=['DELETE'])
def delete_tag(tag_id):
    """删除标签"""
    db_manager = DatabaseManager()
    repo = TagRepository(db_manager)
    
    success = repo.delete_tag(tag_id)
    if success:
        return APIResponse.success(message="Tag deleted successfully")
    else:
        return APIResponse.error(message="Tag not found", code=404)

@tags_bp.route('/stocks/<tag_name>', methods=['GET'])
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


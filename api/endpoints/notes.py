from flask import Blueprint
from webargs.flaskparser import use_args
from config.database import DatabaseManager
from core.models import StockNote
from api.schemas.note_schemas import create_note_args, update_note_args, get_notes_args
from api.utils.response import APIResponse
from sqlalchemy import desc

notes_bp = Blueprint('notes', __name__)

@notes_bp.route('', methods=['POST'])
@use_args(create_note_args, location="json")
def create_note(args):
    """
    Create a new stock note
    """
    db_manager = DatabaseManager()
    with db_manager.get_session() as session:
        new_note = StockNote(
            symbol=args['symbol'],
            market=args['market'].lower(),
            title=args.get('title'),
            content=args['content'],
            rating=args.get('rating')
        )
        session.add(new_note)
        session.commit()
        session.refresh(new_note)
        
        return APIResponse.success(
            message="Note created successfully",
            data={
                "id": new_note.id,
                "symbol": new_note.symbol,
                "market": new_note.market,
                "title": new_note.title,
                "content": new_note.content,
                "rating": new_note.rating,
                "created_at": new_note.created_at.isoformat(),
                "updated_at": new_note.updated_at.isoformat()
            }
        )

@notes_bp.route('', methods=['GET'])
@use_args(get_notes_args, location="query")
def get_notes(args):
    """
    Get notes list, optionally filtered by stock
    """
    page = args['page']
    per_page = args['per_page']
    symbol = args.get('symbol')
    market = args.get('market')

    db_manager = DatabaseManager()
    with db_manager.get_session() as session:
        query = session.query(StockNote)
        
        if symbol:
            query = query.filter(StockNote.symbol == symbol)
        if market:
            query = query.filter(StockNote.market == market.lower())
            
        query = query.order_by(desc(StockNote.created_at))
        
        total = query.count()
        items = query.offset((page - 1) * per_page).limit(per_page).all()
        
        result_list = []
        for item in items:
            result_list.append({
                "id": item.id,
                "symbol": item.symbol,
                "market": item.market,
                "title": item.title,
                "content": item.content,
                "rating": item.rating,
                "created_at": item.created_at.isoformat(),
                "updated_at": item.updated_at.isoformat()
            })
            
        return APIResponse.page(
            items=result_list,
            total=total,
            page=page,
            per_page=per_page
        )

@notes_bp.route('/<int:note_id>', methods=['PUT'])
@use_args(update_note_args, location="json")
def update_note(args, note_id):
    """
    Update an existing note
    """
    db_manager = DatabaseManager()
    with db_manager.get_session() as session:
        note = session.query(StockNote).filter(StockNote.id == note_id).first()
        
        if not note:
            return APIResponse.error(message="Note not found", code=404)
            
        if 'title' in args:
            note.title = args['title']
        if 'content' in args:
            note.content = args['content']
        if 'rating' in args:
            note.rating = args['rating']
            
        session.commit()
        session.refresh(note)
        
        return APIResponse.success(
            message="Note updated successfully",
            data={
                "id": note.id,
                "symbol": note.symbol,
                "market": note.market,
                "title": note.title,
                "content": note.content,
                "rating": note.rating,
                "created_at": note.created_at.isoformat(),
                "updated_at": note.updated_at.isoformat()
            }
        )

@notes_bp.route('/<int:note_id>', methods=['DELETE'])
def delete_note(note_id):
    """
    Delete a note
    """
    db_manager = DatabaseManager()
    with db_manager.get_session() as session:
        note = session.query(StockNote).filter(StockNote.id == note_id).first()
        
        if not note:
            return APIResponse.error(message="Note not found", code=404)
            
        session.delete(note)
        session.commit()
        
        return APIResponse.success(message="Note deleted successfully")

from sqlalchemy import or_
from core.models import StockNote, StockTag, Tag

def apply_keyword_search(query, model, market_code, keyword, session):
    """
    Apply keyword search to the stock query.
    
    Searches in:
    - Stock Symbol
    - Stock Name
    - Note Title (related StockNote)
    - Tag Name (related StockTag -> Tag)
    
    Args:
        query: The SQLAlchemy query object.
        model: The stock model class (AStockMarket or USStockMarket).
        market_code: The market code ('cn' or 'us').
        keyword: The keyword to search for.
        session: The database session.
        
    Returns:
        The modified query with search conditions applied.
    """
    if not keyword:
        return query
        
    keyword = keyword.strip()
    if not keyword:
        return query

    # Base conditions on the Model itself
    conditions = [
        model.symbol.ilike(f'%{keyword}%'),
        model.name.ilike(f'%{keyword}%')
    ]
    
    # Condition on StockNote title
    # Check if there exists a note for this stock with matching title
    stmt_note = session.query(StockNote).filter(
        StockNote.symbol == model.symbol,
        StockNote.market == market_code,
        StockNote.title.ilike(f'%{keyword}%')
    ).exists()
    conditions.append(stmt_note)
    
    # Condition on Tag name
    # Check if there exists a tag for this stock with matching name
    stmt_tag = session.query(StockTag).join(Tag, StockTag.tag_id == Tag.id).filter(
        StockTag.stock_symbol == model.symbol,
        StockTag.stock_market == market_code,
        Tag.name.ilike(f'%{keyword}%')
    ).exists()
    conditions.append(stmt_tag)
    
    return query.filter(or_(*conditions))

from flask import Blueprint
from api.tasks.stock_tasks import refresh_market_data_task, refresh_stock_data_task
from services.stock_refresh_service import StockRefreshService
from config.database import DatabaseManager
from core.models import AStockMarket, USStockMarket, DailyStockData, StockNote, StockTag, Tag
from sqlalchemy import desc, or_, asc
from webargs.flaskparser import use_args
from api.schemas.stock_schemas import refresh_batch_args, get_stocks_args, get_history_args, refresh_stock_args
from api.utils.response import APIResponse
from datetime import datetime, timedelta

stocks_bp = Blueprint('stocks', __name__)

@stocks_bp.route('/refresh-batch', methods=['POST'])
@use_args(refresh_batch_args, location="json")
def refresh_batch(args):
    """
    批量刷新数据 (触发Celery任务)
    """
    market = args['market'].lower()
    
    # Prepare params for task
    refresh_params = {
        'scope': args['scope'],
        'mode': args['mode'],
        'days_back': args['days_back'],
        'start_date': args['start_date'],
        'end_date': args['end_date'],
        'slow_refresh': args['slow_refresh']
    }

    # Trigger Celery task
    task = refresh_market_data_task.delay(market, **refresh_params)
    
    return APIResponse.success(
        message="Refresh task started",
        data={
            "task_id": task.id,
            "market": market,
            "params": refresh_params
        }
    )

@stocks_bp.route('/refresh', methods=['POST'])
@use_args(refresh_stock_args, location="json")
def refresh_stock(args):
    """
    刷新指定股票数据
    """
    symbol = args['symbol']
    market = args['market'].lower()
    full_refresh = args['full_refresh']
    
    mode = 'full' if full_refresh else 'incremental'
    
    # Trigger Celery task
    task = refresh_stock_data_task.delay(symbol, market, mode=mode)
    
    return APIResponse.success(
        message="Refresh task started",
        data={
            "task_id": task.id,
            "symbol": symbol,
            "market": market,
            "mode": mode
        }
    )

@stocks_bp.route('/<market>/<symbol>', methods=['DELETE'])
def delete_stock(market, symbol):
    """
    级联删除股票及其相关数据
    """
    market_code = market.lower()
    # Ensure symbol matches DB format (e.g. uppercase for US) if needed, 
    # but for now we trust the input or exact match. 
    # However, A-shares are numeric. US shares are usually uppercase.
    # To be safe for US market, we might want to uppercase symbol if market is US.
    if market_code == 'us':
        symbol = symbol.upper()
    
    db_manager = DatabaseManager()
    with db_manager.get_session() as session:
        try:
            # 1. Delete Daily Data
            session.query(DailyStockData).filter_by(symbol=symbol, market=market_code).delete()
            
            # 2. Delete Notes
            session.query(StockNote).filter_by(symbol=symbol, market=market_code).delete()
            
            # 3. Delete Tags
            session.query(StockTag).filter_by(stock_symbol=symbol, stock_market=market_code).delete()
            
            # 4. Delete Market Record
            deleted_count = 0
            if market_code == 'cn':
                deleted_count = session.query(AStockMarket).filter_by(symbol=symbol).delete()
            elif market_code == 'us':
                deleted_count = session.query(USStockMarket).filter_by(symbol=symbol).delete()
            
            if deleted_count == 0:
                 # If main record not found, we still committed the other deletes (cleanup), 
                 # but maybe we should warn or just return success as "gone".
                 pass

            session.commit()
            return APIResponse.success(message=f"Stock {symbol} ({market}) and related data deleted successfully")
            
        except Exception as e:
            session.rollback()
            return APIResponse.error(message=f"Failed to delete stock: {str(e)}")

@stocks_bp.route('', methods=['GET'])
@use_args(get_stocks_args, location="query")
def get_stocks(args):
    """
    获取股票列表
    """
    page = args['page']
    per_page = args['per_page']
    tag_filter = args['tag']
    market_filter = args['market']
    watchlist_filter = args['watchlist']
    # has_note = args['has_note']
    # rating_min = args['rating_min']

    db_manager = DatabaseManager()
    
    with db_manager.get_session() as session:
        target_market = market_filter.lower()
        
        if target_market == 'cn':
            Model = AStockMarket
            mkt_code = 'cn'
        else:
            Model = USStockMarket
            mkt_code = 'us'

        query = session.query(Model)
        
        # Filters
        if watchlist_filter:
            if tag_filter is None:
                tag_filter = []
            tag_filter.append('Watchlist')

        if tag_filter:
            conditions = [Model.tags.like(f'%{t}%') for t in tag_filter]
            if conditions:
                query = query.filter(or_(*conditions))
        
        # Sort by last_refreshed_at desc
        query = query.order_by(desc(Model.last_refreshed_at))
        
        # Pagination
        total = query.count()
        items = query.offset((page - 1) * per_page).limit(per_page).all()
        
        # Get watchlist symbols for isFavorite flag
        watchlist_symbols = set()
        watchlist_tag = session.query(Tag).filter(Tag.name == 'Watchlist').first()
        if watchlist_tag:
            watchlist_records = session.query(StockTag.stock_symbol).filter(
                StockTag.tag_id == watchlist_tag.id,
                StockTag.stock_market == mkt_code
            ).all()
            watchlist_symbols = {r[0] for r in watchlist_records}
        
        result_list = []
        for item in items:
            # Get latest price
            latest_price_data = session.query(DailyStockData)\
                .filter(DailyStockData.symbol == item.symbol)\
                .filter(DailyStockData.market == mkt_code)\
                .order_by(desc(DailyStockData.date))\
                .first()
                
            price = float(latest_price_data.close) if latest_price_data else 0.0
            change = 0.0
            change_percent = 0.0
            
            if latest_price_data:
                # Try to find previous day
                prev_price_data = session.query(DailyStockData)\
                    .filter(DailyStockData.symbol == item.symbol)\
                    .filter(DailyStockData.market == mkt_code)\
                    .filter(DailyStockData.date < latest_price_data.date)\
                    .order_by(desc(DailyStockData.date))\
                    .first()
                
                if prev_price_data and float(prev_price_data.close) > 0:
                    prev_close = float(prev_price_data.close)
                    change = price - prev_close
                    change_percent = (change / prev_close) * 100

            result_list.append({
                "id": str(item.id),
                "symbol": item.symbol,
                "name": item.name,
                "time": latest_price_data.updated_at.strftime('%Y-%m-%d %H:%M:%S') if latest_price_data else None,
                "price": round(price, 3),
                "change": round(change, 3),
                "changePercent": round(change_percent, 2),
                "market": mkt_code.upper(),
                "isFavorite": item.symbol in watchlist_symbols,
                "tags": item.tags.split(',') if item.tags else []
            })

        return APIResponse.page(
            items=result_list,
            total=total,
            page=page,
            per_page=per_page
        )

@stocks_bp.route('/history/<market>/<code>', methods=['GET'])
@use_args(get_history_args, location="query")
def get_stock_history(args, market, code):
    """
    获取K线历史数据
    """
    start_date_str = args['start_date']
    end_date_str = args['end_date']
    
    # Default date range: last 365 days
    if not end_date_str:
        end_date = datetime.now()
    else:
        try:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
        except ValueError:
            return APIResponse.error(message="Invalid end_date format. Use YYYY-MM-DD")

    if not start_date_str:
        start_date = end_date - timedelta(days=365)
    else:
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
        except ValueError:
            return APIResponse.error(message="Invalid start_date format. Use YYYY-MM-DD")

    market = market.lower()
    # code = code.upper() # Keep original case or handle based on market? Usually codes are case insensitive or specific.
    
    db_manager = DatabaseManager()
    with db_manager.get_session() as session:
        query = session.query(DailyStockData)\
            .filter(DailyStockData.market == market)\
            .filter(DailyStockData.symbol == code)\
            .filter(DailyStockData.date >= start_date.date())\
            .filter(DailyStockData.date <= end_date.date())\
            .order_by(asc(DailyStockData.date))
            
        items = query.all()
        
        result_list = []
        closes = []
        
        for item in items:
            current_close = float(item.close)
            closes.append(current_close)
            
            # ma5 = sum(closes[-5:]) / 5 if len(closes) >= 5 else None
            # ma10 = sum(closes[-10:]) / 10 if len(closes) >= 10 else None
            
            result_list.append({
                "date": item.date.isoformat(),
                "open": float(item.open) if item.open else 0.0,
                "close": current_close,
                "high": float(item.high) if item.high else 0.0,
                "low": float(item.low) if item.low else 0.0,
                "volume": item.volume,
                # "ma5": round(ma5, 3) if ma5 else None,
                # "ma10": round(ma10, 3) if ma10 else None
            })
            
        return APIResponse.success(data=result_list)

@stocks_bp.route('/notes/<market>/<code>', methods=['GET'])
def get_stock_notes(market, code):
    """
    获取某股票的所有笔记
    """
    market = market.lower()
    
    db_manager = DatabaseManager()
    with db_manager.get_session() as session:
        notes = session.query(StockNote)\
            .filter(StockNote.symbol == code)\
            .filter(StockNote.market == market)\
            .order_by(desc(StockNote.created_at))\
            .all()
            
        result_list = []
        for note in notes:
            result_list.append({
                "id": note.id,
                "symbol": note.symbol,
                "market": note.market,
                "title": note.title,
                "content": note.content,
                "rating": note.rating,
                "created_at": note.created_at.isoformat(),
                "updated_at": note.updated_at.isoformat()
            })
            
        return APIResponse.success(data=result_list)

 

from flask import Blueprint, jsonify
from celery.result import AsyncResult
from api.tasks.stock_tasks import refresh_market_data_task
from config.database import DatabaseManager
from core.models import AStockMarket, USStockMarket, DailyStockData
from sqlalchemy import desc
from webargs.flaskparser import use_args
from api.schemas.stock_schemas import refresh_batch_args, get_stocks_args
import math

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
        'mode': args['mode'],
        'days_back': args['days_back'],
        'start_date': args['start_date'],
        'end_date': args['end_date'],
        'slow_refresh': args['slow_refresh']
    }

    # Trigger Celery task
    task = refresh_market_data_task.delay(market, **refresh_params)
    
    return jsonify({
        "code": 200,
        "message": "Refresh task started",
        "data": {
            "task_id": task.id,
            "market": market,
            "params": refresh_params
        }
    })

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
    # watchlist_filter = args['watchlist'] 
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
        if tag_filter:
            query = query.filter(Model.tags.like(f'%{tag_filter}%'))
        
        # Sort by last_refreshed_at desc
        query = query.order_by(desc(Model.last_refreshed_at))
        
        # Pagination
        total = query.count()
        items = query.offset((page - 1) * per_page).limit(per_page).all()
        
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
                "code": item.symbol,
                "name": item.name,
                "time": item.last_refreshed_at.strftime('%Y-%m-%d %H:%M:%S') if item.last_refreshed_at else None,
                "price": round(price, 3),
                "change": round(change, 3),
                "changePercent": round(change_percent, 2),
                "market": mkt_code.upper(),
                "isFavorite": False, # TODO: Check Watchlist
                "tags": item.tags.split(',') if item.tags else []
            })

        return jsonify({
            "code": 200,
            "data": {
                "items": result_list,
                "total": total,
                "page": page,
                "per_page": per_page,
                "pages": math.ceil(total / per_page)
            }
        })

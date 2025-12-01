from api.celery_app import celery
from services.stock_refresh_service import StockRefreshService
from config.database import DatabaseManager
from core.models import AStockMarket, USStockMarket, StockTag, Tag

@celery.task(bind=True)
def refresh_market_data_task(self, market: str, scope: str = 'watchlist', mode: str = 'incremental', 
                           days_back: int = 30, start_date: str = None, 
                           end_date: str = None, slow_refresh: bool = False):
    """
    Celery Task to refresh market data
    """
    db_manager = DatabaseManager()
    refresh_service = StockRefreshService(db_manager)
    
    # 1. Get stocks for the market
    stocks_to_refresh = []
    
    try:
        with db_manager.get_session() as session:
            # Prepare subquery for watchlist scope
            # Get stocks associated with 'Watchlist' tag
            watchlist_stocks_subquery = None
            if scope == 'watchlist':
                watchlist_stocks_subquery = session.query(StockTag.stock_symbol).join(
                    Tag, StockTag.tag_id == Tag.id
                ).filter(
                    Tag.name == 'Watchlist'
                ).subquery()

            if market.lower() in ['cn', 'a']:
                # Refresh A stocks
                query = session.query(AStockMarket).filter(AStockMarket.is_active == True)
                
                if scope == 'watchlist':
                    if watchlist_stocks_subquery is not None:
                        query = query.filter(AStockMarket.symbol.in_(watchlist_stocks_subquery))
                    else:
                        # Fallback if something wrong with subquery construction
                        query = query.filter(AStockMarket.tags != None)
                
                stocks = query.all()
                stocks_to_refresh = [(s.symbol, 'cn') for s in stocks]
                
            elif market.lower() in ['us']:
                # Refresh US stocks
                query = session.query(USStockMarket).filter(USStockMarket.is_active == True)
                
                if scope == 'watchlist':
                    if watchlist_stocks_subquery is not None:
                        query = query.filter(USStockMarket.symbol.in_(watchlist_stocks_subquery))
                    else:
                        query = query.filter(USStockMarket.tags != None)
                    
                stocks = query.all()
                stocks_to_refresh = [(s.symbol, 'us') for s in stocks]
            
            else:
                return {
                    "status": "failed",
                    "message": f"Unsupported market: {market}"
                }

        total_stocks = len(stocks_to_refresh)
        if total_stocks == 0:
             return {
                "status": "success",
                "message": f"No active stocks found for market {market}",
                "data": {"total": 0, "success": 0, "failed": 0}
            }
            
        # 2. Batch refresh
        # Update state to STARTED
        self.update_state(state='STARTED', meta={'total': total_stocks, 'processed': 0})
        
        success_count = 0
        failed_count = 0
        results = []
        
        for index, (symbol, mkt) in enumerate(stocks_to_refresh):
            try:
                # Refresh single stock
                result = refresh_service.refresh_stock_data(
                    symbol=symbol, 
                    market=mkt, 
                    mode=mode,
                    days_back=days_back,
                    start_date=start_date,
                    end_date=end_date,
                    slow_refresh=slow_refresh
                )
                
                if result['success']:
                    success_count += 1
                else:
                    failed_count += 1
                
                results.append(result)
                
                # Update progress every 10 stocks or 5%
                if index % 10 == 0 or index == total_stocks - 1:
                    self.update_state(state='STARTED', meta={
                        'total': total_stocks, 
                        'processed': index + 1,
                        'success': success_count,
                        'failed': failed_count
                    })
                    
            except Exception as e:
                failed_count += 1
                results.append({'symbol': symbol, 'success': False, 'message': str(e)})
        
        return {
            "status": "success",
            "message": f"Market {market} refresh completed",
            "data": {
                "total": total_stocks,
                "success": success_count,
                "failed": failed_count,
                "details": results 
            }
        }

    except Exception as e:
        return {
            "status": "failed",
            "message": str(e)
        }

from api.celery_app import celery
from services.stock_refresh_service import StockRefreshService
from config.database import DatabaseManager
from core.models import AStockMarket, USStockMarket, StockTag, Tag
from cli.commands.scan.scan_near_ma import NearMAScanCommand
from cli.commands.scan.scan_td9 import TD9ScanCommand
from cli.commands.scan.scan_limit_up import LimitUpScanCommand
from cli.commands.scan.scan_two_day_gain import TwoDayGainScanCommand
from cli.commands.scan.scan_narrow_range import NarrowRangeScanCommand


def _should_refresh_data(kwargs: dict) -> bool:
    return not kwargs.get('no_refresh', True)


@celery.task(bind=True)
def scan_two_day_gain_task(self, **kwargs):
    try:
        self.update_state(state='STARTED', meta={'message': 'Scan started'})

        scanner = TwoDayGainScanCommand()

        refresh_data = _should_refresh_data(kwargs)
        force_refresh_days = kwargs.get('force_refresh')

        result = scanner.execute(
            source=kwargs.get('source'),
            market=kwargs.get('market'),
            refresh_data=refresh_data,
            force_refresh_days=force_refresh_days,
            output_file=None,
            scan_scope=kwargs.get('scan_scope', 'watchlist'),
            slow_refresh=kwargs.get('slow_refresh', False),
            output_csv=False,
            prev_day_limit_threshold=kwargs.get('prev_day_limit_threshold', 9.5),
            curr_day_limit_threshold=kwargs.get('curr_day_limit_threshold', 9.5)
        )

        return {
            "status": "success",
            "data": result.to_dict() if hasattr(result, 'to_dict') else str(result)
        }

    except Exception as e:
        return {
            "status": "failed",
            "message": str(e)
        }


@celery.task(bind=True)
def scan_narrow_range_task(self, **kwargs):
    try:
        self.update_state(state='STARTED', meta={'message': 'Scan started'})

        scanner = NarrowRangeScanCommand()

        refresh_data = _should_refresh_data(kwargs)
        force_refresh_days = kwargs.get('force_refresh')

        result = scanner.execute(
            market=kwargs.get('market'),
            refresh_data=refresh_data,
            force_refresh_days=force_refresh_days,
            output_file=None,
            scan_scope=kwargs.get('scan_scope', 'watchlist'),
            slow_refresh=kwargs.get('slow_refresh', False),
            output_csv=False,
            lookback_days=kwargs.get('lookback_days', 90),
            max_range_pct=kwargs.get('max_range_pct', 10.0),
            min_trading_days=kwargs.get('min_trading_days', 60),
            price_type=kwargs.get('price_type', 'close'),
        )

        return {
            "status": "success",
            "data": result.to_dict() if hasattr(result, 'to_dict') else str(result)
        }

    except Exception as e:
        return {
            "status": "failed",
            "message": str(e)
        }


@celery.task(bind=True)
def scan_td9_task(self, **kwargs):
    """
    Celery Task to scan stocks for TD9 signals
    """
    try:
        # Update state to STARTED
        self.update_state(state='STARTED', meta={'message': 'Scan started'})
        
        # Instantiate command
        scanner = TD9ScanCommand()
        
        # Extract base arguments
        refresh_data = _should_refresh_data(kwargs)
        force_refresh_days = kwargs.get('force_refresh')
        
        result = scanner.execute(
            source=kwargs.get('source'),
            market=kwargs.get('market'),
            refresh_data=refresh_data,
            force_refresh_days=force_refresh_days,
            output_file=None,
            scan_scope=kwargs.get('scan_scope', 'watchlist'),
            output_csv=False,
            # Kwargs for TD9
            timeframes=kwargs.get('timeframes', ['daily', 'weekly', 'monthly']),
            signal_types=kwargs.get('signal_types', ['buy', 'sell']),
            days_back=kwargs.get('days_back', 30)
        )
        
        return {
            "status": "success",
            "data": result.to_dict() if hasattr(result, 'to_dict') else str(result)
        }

    except Exception as e:
        return {
            "status": "failed",
            "message": str(e)
        }

@celery.task(bind=True)
def scan_near_ma_task(self, **kwargs):
    try:
        self.update_state(state='STARTED', meta={'message': 'Scan started'})

        scanner = NearMAScanCommand()

        refresh_data = _should_refresh_data(kwargs)
        force_refresh_days = kwargs.get('force_refresh')

        result = scanner.execute(
            source=kwargs.get('source'),
            market=kwargs.get('market'),
            refresh_data=refresh_data,
            force_refresh_days=force_refresh_days,
            output_file=None,
            scan_scope=kwargs.get('scan_scope', 'watchlist'),
            slow_refresh=kwargs.get('slow_refresh', False),
            output_csv=False,
            ma_period=kwargs.get('ma_period', 20),
            ma_type=kwargs.get('ma_type', 'SMA'),
            timeframe=kwargs.get('timeframe', 'D'),
            price_type=kwargs.get('price_type', 'close'),
            tolerance_pct=kwargs.get('tolerance_pct', 3.0),
            target_date=kwargs.get('target_date'),
            direction=kwargs.get('direction', 'both')
        )

        return {
            "status": "success",
            "data": result.to_dict() if hasattr(result, 'to_dict') else str(result)
        }

    except Exception as e:
        return {
            "status": "failed",
            "message": str(e)
        }


@celery.task(bind=True)
def scan_limit_up_task(self, **kwargs):
    try:
        self.update_state(state='STARTED', meta={'message': 'Scan started'})

        scanner = LimitUpScanCommand()

        refresh_data = _should_refresh_data(kwargs)
        force_refresh_days = kwargs.get('force_refresh')

        result = scanner.execute(
            source=kwargs.get('source'),
            market=kwargs.get('market'),
            refresh_data=refresh_data,
            force_refresh_days=force_refresh_days,
            output_file=None,
            scan_scope=kwargs.get('scan_scope', 'watchlist'),
            slow_refresh=kwargs.get('slow_refresh', False),
            output_csv=False,
            min_gain_pct=kwargs.get('min_gain_pct', 9.5),
            max_gain_pct=kwargs.get('max_gain_pct', 11.0),
            min_price=kwargs.get('min_price', 0.5),
            max_price=kwargs.get('max_price', 1000.0),
            exclude_st=kwargs.get('exclude_st', True),
            target_gain_pct=kwargs.get('target_gain_pct', 10.0)
        )

        return {
            "status": "success",
            "data": result.to_dict() if hasattr(result, 'to_dict') else str(result)
        }

    except Exception as e:
        return {
            "status": "failed",
            "message": str(e)
        }

@celery.task(bind=True)
def refresh_stock_data_task(self, symbol: str, market: str, mode: str = 'incremental',
                            start_date: str = None, end_date: str = None):
    """
    Celery Task to refresh single stock data
    """
    try:
        self.update_state(state='STARTED', meta={'message': f'Start refreshing {symbol}'})
        
        db_manager = DatabaseManager()
        refresh_service = StockRefreshService(db_manager)
        
        result = refresh_service.refresh_stock_data(
            symbol=symbol, 
            market=market, 
            mode=mode,
            start_date=start_date,
            end_date=end_date
        )
        
        return {
            "status": "success" if result['success'] else "failed",
            "message": result['message'],
            "data": result
        }
        
    except Exception as e:
        return {
            "status": "failed",
            "message": str(e)
        }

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

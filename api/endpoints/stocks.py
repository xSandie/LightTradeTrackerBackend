from flask import Blueprint
from api.tasks.stock_tasks import refresh_market_data_task, refresh_stock_data_task
from services.stock_refresh_service import StockRefreshService
from config.database import DatabaseManager
from core.models import AStockMarket, USStockMarket, DailyStockData, StockNote, StockTag, Tag
from sqlalchemy import desc, or_, asc, literal, func, text, tuple_
from webargs.flaskparser import use_args
from api.schemas.stock_schemas import (
    refresh_batch_args,
    get_stocks_args,
    get_history_args,
    refresh_stock_args,
    update_stock_args,
    batch_stock_details_args,
)
from api.utils.response import APIResponse
from api.utils.search_utils import apply_keyword_search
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
    mode = args.get('mode')
    start_date = args.get('start_date')
    end_date = args.get('end_date')
    
    if mode == 'range':
        if not start_date and not end_date:
            return APIResponse.error(message="range 模式至少需要提供 start_date 或 end_date")
        if start_date and not end_date:
            end_date = datetime.now().strftime('%Y-%m-%d')
    else:
        if mode not in ('full', 'incremental', None):
            return APIResponse.error(message=f"不支持的刷新模式: {mode}")
        if mode is None:
            mode = 'incremental'
        start_date = None
        end_date = None
    
    task = refresh_stock_data_task.delay(
        symbol,
        market,
        mode=mode,
        start_date=start_date,
        end_date=end_date
    )
    
    return APIResponse.success(
        message="Refresh task started",
        data={
            "task_id": task.id,
            "symbol": symbol,
            "market": market,
            "mode": mode,
            "start_date": start_date,
            "end_date": end_date
        }
    )

@stocks_bp.route('/<market>/<symbol>', methods=['GET'])
def get_stock_detail(market, symbol):
    """
    获取股票详情
    """
    market_code = market.lower()
    
    if market_code == 'us':
        symbol = symbol.upper()
        Model = USStockMarket
    elif market_code == 'cn':
        Model = AStockMarket
    else:
        return APIResponse.error(message=f"Invalid market: {market}")

    db_manager = DatabaseManager()
    with db_manager.get_session() as session:
        stock = session.query(Model).filter(Model.symbol == symbol).first()
        if not stock:
            return APIResponse.error(message=f"Stock {symbol} not found in {market}", code=404)
        
        # Get tags info
        tags = session.query(Tag).join(
            StockTag, Tag.id == StockTag.tag_id
        ).filter(
            StockTag.stock_symbol == symbol,
            StockTag.stock_market == market_code
        ).all()
        
        stock_dict = stock.to_dict()
        stock_dict['tags'] = [t.to_dict() for t in tags]
        
        return APIResponse.success(data=stock_dict)


@stocks_bp.route('/batch-details', methods=['POST'])
@use_args(batch_stock_details_args, location="json")
def get_batch_stock_details(args):
    items = args["items"]
    db_manager = DatabaseManager()
    results = []
    
    with db_manager.get_session() as session:
        normalized_items = []
        for item in items:
            market = item["market"].lower()
            symbol = item["symbol"]
            
            if market == "us":
                symbol = symbol.upper()
            elif market == "cn":
                symbol = symbol
            else:
                continue
            normalized_items.append((symbol, market))
        
        if not normalized_items:
            return APIResponse.success(data=[])
        
        watchlist_set = set()
        watchlist_tag = session.query(Tag).filter(Tag.name == "Watchlist").first()
        if watchlist_tag:
            watchlist_records = session.query(StockTag.stock_symbol, StockTag.stock_market).filter(
                StockTag.tag_id == watchlist_tag.id
            ).all()
            watchlist_set = {(r.stock_symbol, r.stock_market) for r in watchlist_records}
        
        tags_map = {}
        symbol_market_pairs = list(set(normalized_items))
        tag_rows = session.query(
            StockTag.stock_symbol,
            StockTag.stock_market,
            Tag.name,
        ).join(
            Tag, Tag.id == StockTag.tag_id
        ).filter(
            tuple_(StockTag.stock_symbol, StockTag.stock_market).in_(symbol_market_pairs)
        ).all()
        
        for symbol, market_code, tag_name in tag_rows:
            if tag_name == "Watchlist":
                continue
            key = (symbol, market_code)
            tags_map.setdefault(key, []).append(tag_name)
        
        for symbol, market in normalized_items:
            if market == "us":
                Model = USStockMarket
            elif market == "cn":
                Model = AStockMarket
            else:
                continue
            
            stock = session.query(Model).filter(Model.symbol == symbol).first()
            if not stock:
                continue
            
            latest_price_data = (
                session.query(DailyStockData)
                .filter(DailyStockData.symbol == symbol)
                .filter(DailyStockData.market == market)
                .order_by(desc(DailyStockData.date))
                .first()
            )
            
            price = float(latest_price_data.close) if latest_price_data else 0.0
            change = 0.0
            change_percent = 0.0
            
            if latest_price_data:
                prev_price_data = (
                    session.query(DailyStockData)
                    .filter(DailyStockData.symbol == symbol)
                    .filter(DailyStockData.market == market)
                    .filter(DailyStockData.date < latest_price_data.date)
                    .order_by(desc(DailyStockData.date))
                    .first()
                )
                
                if prev_price_data and float(prev_price_data.close) > 0:
                    prev_close = float(prev_price_data.close)
                    change = price - prev_close
                    change_percent = (change / prev_close) * 100
            
            key = (stock.symbol, market)
            results.append(
                {
                    "id": str(stock.id),
                    "symbol": stock.symbol,
                    "name": stock.name,
                    "time": latest_price_data.updated_at.strftime("%Y-%m-%d %H:%M:%S")
                    if latest_price_data
                    else None,
                    "price": round(price, 3),
                    "change": round(change, 3),
                    "changePercent": round(change_percent, 2),
                    "market": market.upper(),
                    "isFavorite": key in watchlist_set,
                    "tags": tags_map.get(key, []),
                }
            )
    
    return APIResponse.success(data=results)

@stocks_bp.route('/<market>/<symbol>', methods=['PUT'])
@use_args(update_stock_args, location="json")
def update_stock(args, market, symbol):
    """
    更新股票基本信息
    """
    market_code = market.lower()
    
    # 根据市场选择对应的模型，并处理 symbol 格式
    if market_code == 'us':
        symbol = symbol.upper()  # 后期可能会有小写的？
        Model = USStockMarket
    elif market_code == 'cn':
        Model = AStockMarket
    else:
        return APIResponse.error(message=f"Invalid market: {market}")

    db_manager = DatabaseManager()
    with db_manager.get_session() as session:
        # 1. 查询目标股票是否存在
        stock = session.query(Model).filter(Model.symbol == symbol).first()
        if not stock:
            return APIResponse.error(message=f"Stock {symbol} not found in {market}", code=404)
        
        # 2. 更新基础字段 (仅当参数存在时更新)
        if args.get('name') is not None:
            stock.name = args['name']
        if args.get('industry') is not None:
            stock.industry = args['industry']
        if args.get('remark') is not None:
            stock.remark = args['remark']
        # if args.get('is_active') is not None:
        #     stock.is_active = args['is_active']
            
        # 3. 更新标签关联 (如果提供了 tags 参数)
        new_tag_ids_input = args.get('tags')
        if new_tag_ids_input is not None:
            # 获取当前数据库中已存在的标签关联
            current_stock_tags = session.query(StockTag).filter(
                StockTag.stock_symbol == symbol,
                StockTag.stock_market == market_code
            ).all()
            
            # 提取当前关联的 Tag ID 集合
            current_tag_ids = {st.tag_id for st in current_stock_tags}
            new_tag_ids = set(new_tag_ids_input)
            
            # 校验传入的 Tag ID 是否真实存在于 Tags 表中
            existing_tags = session.query(Tag).filter(Tag.id.in_(new_tag_ids)).all()
            found_tag_ids = {t.id for t in existing_tags}
            
            # 如果传入了不存在的 ID，仅保留有效的 ID (或者可以选择抛出错误)
            if len(found_tag_ids) != len(new_tag_ids):
                # Optionally warn or fail, here we just filter to valid ones
                new_tag_ids = found_tag_ids
            
            # Determine additions and removals
            tags_to_add = new_tag_ids - current_tag_ids
            tags_to_remove = current_tag_ids - new_tag_ids
            
            # 执行添加操作：在 StockTag 表中插入新记录
            for tag_id in tags_to_add:
                session.add(StockTag(
                    stock_symbol=symbol,
                    stock_market=market_code,
                    tag_id=tag_id
                ))
            
            # 执行删除操作：从 StockTag 表中删除不再关联的记录
            if tags_to_remove:
                session.query(StockTag).filter(
                    StockTag.stock_symbol == symbol,
                    StockTag.stock_market == market_code,
                    StockTag.tag_id.in_(tags_to_remove)
                ).delete(synchronize_session=False)

            # 4. 更新股票表中的 tags 缓存字段 (逗号分隔的字符串)
            # 注意：因为上面刚进行了 add/delete 操作，尚未 commit，
            # 为了确保查询到最新的关联关系，先执行 flush 将变更同步到事务中
            session.flush()
            
            # 重新查询该股票所有关联的标签名称
            all_tags = session.query(Tag.name).join(
                StockTag, Tag.id == StockTag.tag_id
            ).filter(
                StockTag.stock_symbol == symbol,
                StockTag.stock_market == market_code
            ).all()
            
            # 更新缓存字段
            stock.tags = ",".join([t[0] for t in all_tags])

        try:
            # 提交所有更改
            session.commit()
            return APIResponse.success(message=f"Stock {symbol} updated successfully")
        except Exception as e:
            session.rollback()
            return APIResponse.error(message=f"Failed to update stock: {str(e)}")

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
    # 分页参数：当前页码和每页数量
    page = args['page']
    per_page = args['per_page']
    # 标签过滤参数（这里目前是字符串列表，后续可以改为ID列表）
    tag_filter = args['tag']
    # 市场过滤：只看 A 股 / 美股 / 或全部
    market_filter = args['market']
    # 自选股过滤：是否只看自选（Watchlist）标记的股票
    watchlist_filter = args['watchlist']
    # 关键字搜索：代码 / 名称 / 拼音等
    keyword = args.get('keyword')
    # has_note = args['has_note']
    # rating_min = args['rating_min']

    db_manager = DatabaseManager()
    
    with db_manager.get_session() as session:
        # 先构造一个“有效标签过滤列表”
        # 如果调用方传了 tag_filter，就复制一份；否则为空列表
        effective_tag_filter = list(tag_filter) if tag_filter else []
        # 如果 watchlist_filter 为 True，强制把 'Watchlist' 标签加入到过滤条件中
        # 这样前端只勾选“自选股”也能复用同一套标签过滤逻辑
        if watchlist_filter:
            if 'Watchlist' not in effective_tag_filter:
                effective_tag_filter.append('Watchlist')

        # 根据 market_filter 决定要查询哪些市场
        # 最终生成的列表形如：[('cn', AStockMarket), ('us', USStockMarket)]
        markets_to_query = []
        if market_filter:
            mkt = market_filter.lower()
            if mkt == 'cn':
                markets_to_query.append(('cn', AStockMarket))
            elif mkt == 'us':
                markets_to_query.append(('us', USStockMarket))
        else:
            # 没有指定市场时，默认同时查 A 股 和 美股
            markets_to_query.append(('cn', AStockMarket))
            markets_to_query.append(('us', USStockMarket))

        # 针对需要查询的每个市场构造各自的查询，然后再做 union
        queries = []
        for mkt_code, Model in markets_to_query:
            # 这里统一把需要返回的字段都映射成通用名字
            # 注意 literal(mkt_code) 固定一个“市场标识”，后面用来区分是 cn 还是 us
            q = session.query(
                Model.id.label('id'),
                Model.symbol.label('symbol'),
                Model.name.label('name'),
                Model.tags.label('tags'),
                Model.last_refreshed_at.label('last_refreshed_at'),
                literal(mkt_code).label('market_code')
            )
            
            # 关键字搜索，根据不同市场对代码 / 名称 等做模糊匹配
            q = apply_keyword_search(q, Model, mkt_code, keyword, session)
            
            # 标签过滤：改为通过关联表 StockTag + Tag 来过滤，避免依赖缓存字段 Model.tags
            # 如果 effective_tag_filter 不为空，则要求股票在关联表中至少命中其中一个标签
            if effective_tag_filter:
                tag_query = session.query(StockTag.stock_symbol).join(
                    Tag, Tag.id == StockTag.tag_id
                ).filter(
                    StockTag.stock_market == mkt_code,
                    Tag.name.in_(effective_tag_filter)
                )
                q = q.filter(Model.symbol.in_(tag_query))
            
            # 把当前市场的查询对象加入列表，后续做 union_all
            queries.append(q)

        # 如果最终没有任何查询（理论上不会发生），直接返回空列表
        if not queries:
            return APIResponse.success(data={'items': [], 'total': 0, 'page': page, 'per_page': per_page})

        # 把所有市场的查询结果用 UNION ALL 拼接在一起
        final_query = queries[0]
        for q in queries[1:]:
            final_query = final_query.union_all(q)
        
        # 按 last_refreshed_at 倒序排序，越新刷新的排在越前面
        # 这里使用 text('last_refreshed_at') 是因为 UNION 后的列是“匿名列”
        final_query = final_query.order_by(desc(text('last_refreshed_at')))
        
        # 为了能在 UNION 结果上安全地做分页，这里先生成一个子查询
        subq = final_query.subquery()
        
        # 先在子查询上统计总数，然后再做 offset / limit 分页
        total = session.query(func.count()).select_from(subq).scalar()
        items = session.query(subq).offset((page - 1) * per_page).limit(per_page).all()
        
        # 预先把所有“自选股”查出来，放到一个 set 里
        # 这样在下面遍历每一条记录时可以 O(1) 判断“是否在自选”
        watchlist_set = set()
        watchlist_tag = session.query(Tag).filter(Tag.name == 'Watchlist').first()
        if watchlist_tag:
            watchlist_records = session.query(StockTag.stock_symbol, StockTag.stock_market).filter(
                StockTag.tag_id == watchlist_tag.id
            ).all()
            # 这里用 (symbol, market) 的二元组来标识一支股票
            watchlist_set = {(r.stock_symbol, r.stock_market) for r in watchlist_records}
        
        # 批量获取当前页所有股票的标签，避免依赖 Model.tags 缓存字段
        tags_map = {}
        if items:
            symbol_market_pairs = [(item.symbol, item.market_code) for item in items]
            tag_rows = session.query(
                StockTag.stock_symbol,
                StockTag.stock_market,
                Tag.name
            ).join(
                Tag, Tag.id == StockTag.tag_id
            ).filter(
                tuple_(StockTag.stock_symbol, StockTag.stock_market).in_(symbol_market_pairs)
            ).all()
            
            for symbol, market_code, tag_name in tag_rows:
                if tag_name == 'Watchlist':
                    continue
                key = (symbol, market_code)
                tags_map.setdefault(key, []).append(tag_name)
        
        result_list = []
        for item in items:
            # item 是一个 Row 对象，包含我们在上面 select 的那几列
            # market_code 是我们通过 literal(mkt_code) 人为添加的字段，用于区分市场
            current_market = item.market_code
            
            # 查询这只股票在对应市场上的最新一条日线数据，用于计算当前价格和涨跌幅
            latest_price_data = session.query(DailyStockData)\
                .filter(DailyStockData.symbol == item.symbol)\
                .filter(DailyStockData.market == current_market)\
                .order_by(desc(DailyStockData.date))\
                .first()
                
            # 默认价格和涨跌幅为 0，避免没有数据时报错
            price = float(latest_price_data.close) if latest_price_data else 0.0
            change = 0.0
            change_percent = 0.0
            
            if latest_price_data:
                # 为了计算涨跌幅，需要再往前查一条“前一交易日”的数据
                prev_price_data = session.query(DailyStockData)\
                    .filter(DailyStockData.symbol == item.symbol)\
                    .filter(DailyStockData.market == current_market)\
                    .filter(DailyStockData.date < latest_price_data.date)\
                    .order_by(desc(DailyStockData.date))\
                    .first()
                
                # 只有在前一日存在且收盘价大于 0 时才计算涨跌幅，避免除以 0
                if prev_price_data and float(prev_price_data.close) > 0:
                    prev_close = float(prev_price_data.close)
                    change = price - prev_close
                    change_percent = (change / prev_close) * 100

            # 最终返回给前端的结构体
            result_list.append({
                "id": str(item.id),
                "symbol": item.symbol,
                "name": item.name,
                # 如果没有日线数据，时间字段为 None，避免访问空对象属性
                "time": latest_price_data.updated_at.strftime('%Y-%m-%d %H:%M:%S') if latest_price_data else None,
                "price": round(price, 3),
                "change": round(change, 3),
                "changePercent": round(change_percent, 2),
                "market": current_market.upper(),
                # isFavorite 通过是否在 watchlist_set 中判断
                "isFavorite": (item.symbol, current_market) in watchlist_set,
                # tags 从标签关联表实时查询，并过滤掉 Watchlist
                "tags": tags_map.get((item.symbol, current_market), [])
            })
            
        return APIResponse.success(data={
            'items': result_list,
            'total': total,
            'page': page,
            'per_page': per_page
        })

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

 

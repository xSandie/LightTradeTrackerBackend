from webargs import fields, validate

# 批量刷新参数校验
refresh_batch_args = {
    "market": fields.Str(required=True, validate=validate.OneOf(["cn", "us", "CN", "US"])),
    "scope": fields.Str(load_default="watchlist", validate=validate.OneOf(["all", "watchlist"])),
    "mode": fields.Str(load_default="incremental", validate=validate.OneOf(["incremental", "full", "range"])),
    "days_back": fields.Int(load_default=30),
    "start_date": fields.Str(load_default=None),
    "end_date": fields.Str(load_default=None),
    "slow_refresh": fields.Bool(load_default=False)
}

# 单个股票刷新参数校验
refresh_stock_args = {
    "symbol": fields.Str(required=True),
    "market": fields.Str(required=True, validate=validate.OneOf(["cn", "us", "CN", "US"])),
    "mode": fields.Str(load_default="incremental", validate=validate.OneOf(["incremental", "full", "range"])),
    "start_date": fields.Str(load_default=None),
    "end_date": fields.Str(load_default=None)
}

# 获取股票列表参数校验
get_stocks_args = {
    "page": fields.Int(load_default=1, validate=validate.Range(min=1)),
    "per_page": fields.Int(load_default=20, validate=validate.Range(min=1, max=100)),
    "tag": fields.List(fields.Str(), load_default=None),
    "market": fields.Str(load_default=None, validate=validate.OneOf(["cn", "us", "CN", "US", None])),
    "watchlist": fields.Bool(load_default=False),
    "keyword": fields.Str(load_default=None),
    "has_note": fields.Bool(load_default=False),
    "rating_min": fields.Int(load_default=None, validate=validate.Range(min=1, max=5))
}

# 获取K线历史数据参数校验
get_history_args = {
    "start_date": fields.Str(load_default=None),
    "end_date": fields.Str(load_default=None)
}

batch_stock_details_args = {
    "items": fields.List(
        fields.Nested({
            "market": fields.Str(required=True, validate=validate.OneOf(["cn", "us", "CN", "US"])),
            "symbol": fields.Str(required=True),
        }),
        required=True
    )
}

# Near MA Scan Arguments
# scan_near_ma_args moved to api/schemas/scans/near_ma_schema.py

# 更新股票基本信息参数校验
update_stock_args = {
    "name": fields.Str(load_default=None),
    "industry": fields.Str(load_default=None),
    "remark": fields.Str(load_default=None),
    "tags": fields.List(fields.Int(), load_default=None)
}

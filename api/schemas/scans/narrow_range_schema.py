from webargs import fields, validate

scan_narrow_range_args = {
    "market": fields.Str(load_default=None),
    "no_refresh": fields.Bool(load_default=True),
    "force_refresh": fields.Int(load_default=None),
    "scan_scope": fields.Str(load_default="watchlist", validate=validate.OneOf(["all", "watchlist"])),
    "slow_refresh": fields.Bool(load_default=False),
    "lookback_days": fields.Int(load_default=90, validate=validate.Range(min=1)),
    "max_range_pct": fields.Float(load_default=10.0, validate=validate.Range(min=0)),
    "min_trading_days": fields.Int(load_default=60, validate=validate.Range(min=1)),
    "price_type": fields.Str(load_default="close", validate=validate.OneOf(["close", "high", "low", "open"])),
}


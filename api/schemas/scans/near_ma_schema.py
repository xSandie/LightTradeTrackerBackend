from webargs import fields, validate

scan_near_ma_args = {
    "source": fields.Str(load_default=None),
    "market": fields.Str(load_default=None),
    "no_refresh": fields.Bool(load_default=True),
    "force_refresh": fields.Int(load_default=None),
    "scan_scope": fields.Str(load_default="watchlist", validate=validate.OneOf(["all", "watchlist"])),
    "slow_refresh": fields.Bool(load_default=False),
    "ma_period": fields.Int(load_default=20),
    "ma_type": fields.Str(load_default="SMA", validate=validate.OneOf(["SMA", "EMA"])),
    "timeframe": fields.Str(load_default="D", validate=validate.OneOf(["D", "W", "M"])),
    "price_type": fields.Str(load_default="close", validate=validate.OneOf(["close", "high", "low", "open"])),
    "tolerance_pct": fields.Float(load_default=3.0),
    "target_date": fields.Str(load_default=None),
    "direction": fields.Str(load_default="both", validate=validate.OneOf(["both", "above", "below"]))
}

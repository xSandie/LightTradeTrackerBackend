from webargs import fields, validate

scan_td9_args = {
    "source": fields.Str(load_default=None),
    "market": fields.Str(load_default=None),
    "no_refresh": fields.Bool(load_default=True),
    "force_refresh": fields.Int(load_default=None),
    "scan_scope": fields.Str(load_default="watchlist", validate=validate.OneOf(["all", "watchlist"])),
    "slow_refresh": fields.Bool(load_default=False),
    "timeframes": fields.List(fields.Str(), load_default=["daily", "weekly", "monthly"]),
    "signal_types": fields.List(fields.Str(), load_default=["buy", "sell"]),
    "days_back": fields.Int(load_default=30)
}

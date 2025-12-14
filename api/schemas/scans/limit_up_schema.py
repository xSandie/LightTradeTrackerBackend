from webargs import fields, validate

scan_limit_up_args = {
    "source": fields.Str(load_default=None),
    "market": fields.Str(load_default=None),
    "no_refresh": fields.Bool(load_default=True),
    "force_refresh": fields.Int(load_default=None),
    "scan_scope": fields.Str(load_default="watchlist", validate=validate.OneOf(["all", "watchlist"])),
    "slow_refresh": fields.Bool(load_default=False),
    "min_gain_pct": fields.Float(load_default=9.5),
    "max_gain_pct": fields.Float(load_default=11.0),
    "min_price": fields.Float(load_default=0.5),
    "max_price": fields.Float(load_default=1000.0),
    "exclude_st": fields.Bool(load_default=True),
    "target_gain_pct": fields.Float(load_default=10.0)
}


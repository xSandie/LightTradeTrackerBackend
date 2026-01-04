from webargs import fields, validate

scan_two_day_gain_args = {
    "source": fields.Str(load_default=None),
    "market": fields.Str(load_default=None),
    "no_refresh": fields.Bool(load_default=True),
    "force_refresh": fields.Int(load_default=None),
    "scan_scope": fields.Str(load_default="watchlist", validate=validate.OneOf(["all", "watchlist"])),
    "slow_refresh": fields.Bool(load_default=False),
    "prev_day_limit_threshold": fields.Float(load_default=9.5),
    "curr_day_limit_threshold": fields.Float(load_default=9.5)
}

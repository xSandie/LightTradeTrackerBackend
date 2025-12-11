from webargs import fields, validate

# Create Note
create_note_args = {
    "symbol": fields.Str(required=True),
    "market": fields.Str(required=True, validate=validate.OneOf(["cn", "us", "hk", "CN", "US", "HK"])),
    "title": fields.Str(load_default=None),
    "content": fields.Str(required=True),
    "rating": fields.Int(load_default=None, validate=validate.Range(min=1, max=5))
}

# Update Note
update_note_args = {
    "title": fields.Str(load_default=None),
    "content": fields.Str(load_default=None),
    "rating": fields.Int(load_default=None, validate=validate.Range(min=1, max=5))
}

# Get Notes List
get_notes_args = {
    "symbol": fields.Str(load_default=None),
    "market": fields.Str(load_default=None, validate=validate.OneOf(["cn", "us", "hk", "CN", "US", "HK"])),
    "page": fields.Int(load_default=1, validate=validate.Range(min=1)),
    "per_page": fields.Int(load_default=20, validate=validate.Range(min=1, max=100))
}

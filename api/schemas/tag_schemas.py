from webargs import fields, validate

# 创建标签参数
create_tag_args = {
    "name": fields.Str(required=True, validate=validate.Length(min=1, max=50)),
    "color": fields.Str(load_default=None, validate=validate.Length(max=7))
}

# 更新标签参数
update_tag_args = {
    "name": fields.Str(load_default=None, validate=validate.Length(min=1, max=50)),
    "color": fields.Str(load_default=None, validate=validate.Length(max=7))
}

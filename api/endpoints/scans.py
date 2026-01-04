import os
import json
import copy
from datetime import datetime
from flask import Blueprint, current_app, request
from marshmallow import Schema, ValidationError, EXCLUDE
from webargs import fields, validate
from webargs.flaskparser import use_args
from api.schemas.scans.near_ma_schema import scan_near_ma_args
from api.schemas.scans.td9_schema import scan_td9_args
from api.schemas.scans.limit_up_schema import scan_limit_up_args
from api.schemas.scans.two_day_gain_schema import scan_two_day_gain_args
from api.schemas.scans.narrow_range_schema import scan_narrow_range_args
from api.tasks.stock_tasks import scan_near_ma_task, scan_td9_task, scan_limit_up_task, scan_two_day_gain_task, scan_narrow_range_task
from api.utils.response import APIResponse
from config.database import db_manager
from core.models import ScanResult

scans_bp = Blueprint('scans', __name__)

list_scan_results_args = {
    "page": fields.Int(load_default=1, validate=validate.Range(min=1)),
    "per_page": fields.Int(load_default=20, validate=validate.Range(min=1, max=100)),
    "strategy_name": fields.Str(load_default=None),
    "status": fields.Str(load_default=None),
    "task_id": fields.Str(load_default=None),
}

SCAN_TYPE_CONFIG = {
    "near_ma": {
        "task": scan_near_ma_task,
        "argmap": scan_near_ma_args,
        "strategy_name": "near_ma",
        "message": "Near MA scan task started",
        "config_name": "near_ma",
    },
    "td9": {
        "task": scan_td9_task,
        "argmap": scan_td9_args,
        "strategy_name": "td9",
        "message": "TD9 scan task started",
        "config_name": "td9",
    },
    "limit_up": {
        "task": scan_limit_up_task,
        "argmap": scan_limit_up_args,
        "strategy_name": "limit_up",
        "message": "Limit up scan task started",
        "config_name": "limit_up",
    },
    "two_day_gain": {
        "task": scan_two_day_gain_task,
        "argmap": scan_two_day_gain_args,
        "strategy_name": "two_day_gain",
        "message": "Two day gain scan task started",
        "config_name": "two_day_gain",
    },
    "narrow_range": {
        "task": scan_narrow_range_task,
        "argmap": scan_narrow_range_args,
        "strategy_name": "narrow_range",
        "message": "Narrow range scan task started",
        "config_name": "narrow_range",
    },
}


def _get_config_file_path(scan_type: str) -> str:
    config_dir = os.path.join(os.path.dirname(__file__), "scan_config")
    return os.path.join(config_dir, f"{scan_type}_config.json")


def _start_scan(scan_type: str, config_params: dict | None = None):
    config = SCAN_TYPE_CONFIG.get(scan_type)
    if config is None:
        return APIResponse.error(message=f"Unsupported scan type '{scan_type}'", code=400)

    config_file = _get_config_file_path(config.get("config_name", scan_type))
    if not os.path.exists(config_file):
        return APIResponse.error(
            message=f"Configuration for scan type '{scan_type}' not found", code=404
        )

    schema_cls = type("ConfigSchema", (Schema,), copy.deepcopy(config["argmap"]))
    schema = schema_cls(unknown=EXCLUDE)

    request_payload = request.get_json(silent=True) or {}

    raw_params = request_payload
    if config_params is not None:
        raw_params = config_params
        if isinstance(raw_params, str):
            try:
                raw_params = json.loads(raw_params)
            except Exception:
                raw_params = {}
    elif isinstance(request_payload, dict):
        nested_config = request_payload.get("config")
        if isinstance(nested_config, str):
            try:
                nested_config = json.loads(nested_config)
            except Exception:
                nested_config = None
        if isinstance(nested_config, dict):
            raw_params = nested_config

    try:
        user_args = schema.load(raw_params)
        default_args = schema.load({})
    except ValidationError as e:
        return APIResponse.error(message=str(e), code=400)

    args = {**default_args, **user_args}

    task = config["task"].delay(**args)

    try:
        with db_manager.get_session() as session:
            scan_record = ScanResult(
                strategy_name=config["strategy_name"],
                task_id=task.id,
                status="PENDING",
                start_time=datetime.now(),
            )
            session.add(scan_record)
    except Exception as e:
        current_app.logger.error(f"Failed to record scan task: {e}")

    return APIResponse.success(
        message=config["message"],
        data={
            "task_id": task.id,
            "params": args,
            "echo": {
                "scan_type": scan_type,
                "raw_params": raw_params,
                "parsed_params": args,
            },
            "scan_type": scan_type,
        },
    )


@scans_bp.route("/config/<scan_type>", methods=["GET"])
def get_scan_config(scan_type):
    scan_type = scan_type.split(".")[-1]  # 前端传递的是scan.near_ma等，需要提取near_ma
    config_file = _get_config_file_path(scan_type)

    if not os.path.exists(config_file):
        return APIResponse.error(
            message=f"Configuration for scan type '{scan_type}' not found", code=404
        )

    try:
        with open(config_file, "r", encoding="utf-8") as f:
            config = json.load(f)
        return APIResponse.success(data=config)
    except Exception as e:
        return APIResponse.error(message=f"Failed to load configuration: {str(e)}")


@scans_bp.route("/run", methods=["POST"])
def run_scan():
    data = request.get_json() or {}
    raw_scan_type = data.get("scan_type")
    if not raw_scan_type:
        return APIResponse.error(message="scan_type is required", code=400)
    scan_type = str(raw_scan_type).split(".")[-1]
    config_params = data.get("config") or {}
    return _start_scan(scan_type, config_params)


@scans_bp.route("/near-ma", methods=["POST"])
def near_ma_scan():
    return _start_scan("near_ma")


@scans_bp.route("/td9", methods=["POST"])
def td9_scan():
    return _start_scan("td9")


@scans_bp.route("/limit-up", methods=["POST"])
def limit_up_scan():
    return _start_scan("limit_up")


@scans_bp.route("/two-day-gain", methods=["POST"])
def two_day_gain_scan():
    return _start_scan("two_day_gain")


@scans_bp.route("/narrow-range", methods=["POST"])
def narrow_range_scan():
    return _start_scan("narrow_range")


@scans_bp.route('/results', methods=['GET'])
@use_args(list_scan_results_args, location="query")
def list_scan_results(args):
    page = args['page']
    per_page = args['per_page']
    with db_manager.get_session() as session:
        query = session.query(ScanResult)
        if args.get('strategy_name'):
            query = query.filter(ScanResult.strategy_name == args['strategy_name'])
        if args.get('status'):
            query = query.filter(ScanResult.status == args['status'])
        if args.get('task_id'):
            query = query.filter(ScanResult.task_id == args['task_id'])
        query = query.order_by(ScanResult.start_time.desc())
        total = query.count()
        items = query.offset((page - 1) * per_page).limit(per_page).all()
        data_items = [item.to_dict() for item in items]
        return APIResponse.success(data={"items": data_items, "total": total, "page": page, "per_page": per_page})



@scans_bp.route('/results/<int:scan_id>', methods=['GET'])
def get_scan_result(scan_id):
    with db_manager.get_session() as session:
        scan = session.query(ScanResult).filter(ScanResult.id == scan_id).first()
        if not scan:
            return APIResponse.error(message="ScanResult not found", code=404)
        return APIResponse.success(data=scan.to_dict())


@scans_bp.route('/results/<int:scan_id>', methods=['DELETE'])
def delete_scan_result(scan_id):
    with db_manager.get_session() as session:
        scan = session.query(ScanResult).filter(ScanResult.id == scan_id).first()
        if not scan:
            return APIResponse.error(message="ScanResult not found", code=404)
        session.delete(scan)
        return APIResponse.success(message="ScanResult deleted successfully")

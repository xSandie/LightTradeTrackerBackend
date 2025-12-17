import os
import json
from datetime import datetime
from flask import Blueprint, current_app
from webargs import fields, validate
from webargs.flaskparser import use_args
from api.schemas.scans.near_ma_schema import scan_near_ma_args
from api.schemas.scans.td9_schema import scan_td9_args
from api.schemas.scans.limit_up_schema import scan_limit_up_args
from api.tasks.stock_tasks import scan_near_ma_task, scan_td9_task, scan_limit_up_task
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

@scans_bp.route('/config/<scan_type>', methods=['GET'])
def get_scan_config(scan_type):
    """
    Get scan configuration schema for frontend form generation
    """
    config_dir = os.path.join(os.path.dirname(__file__), 'scan_config')
    config_file = os.path.join(config_dir, f'{scan_type}_config.json')
    
    if not os.path.exists(config_file):
        return APIResponse.error(message=f"Configuration for scan type '{scan_type}' not found", code=404)
        
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        return APIResponse.success(data=config)
    except Exception as e:
        return APIResponse.error(message=f"Failed to load configuration: {str(e)}")

@scans_bp.route('/near-ma', methods=['POST'])
@use_args(scan_near_ma_args, location="json")
def near_ma_scan(args):
    task = scan_near_ma_task.delay(**args)
    
    # Record scan task
    try:
        with db_manager.get_session() as session:
            scan_record = ScanResult(
                strategy_name='near_ma',
                task_id=task.id,
                status='PENDING',
                start_time=datetime.now()
            )
            session.add(scan_record)
    except Exception as e:
        current_app.logger.error(f"Failed to record scan task: {e}")
        
    return APIResponse.success(
        message="Scan task started",
        data={
            "task_id": task.id,
            "params": args
        }
    )

@scans_bp.route('/td9', methods=['POST'])
@use_args(scan_td9_args, location="json")
def td9_scan(args):
    task = scan_td9_task.delay(**args)
    
    # Record scan task
    try:
        with db_manager.get_session() as session:
            scan_record = ScanResult(
                strategy_name='td9',
                task_id=task.id,
                status='PENDING',
                start_time=datetime.now()
            )
            session.add(scan_record)
    except Exception as e:
        current_app.logger.error(f"Failed to record scan task: {e}")

    return APIResponse.success(
        message="TD9 Scan task started",
        data={
            "task_id": task.id,
            "params": args
        }
    )


@scans_bp.route('/limit-up', methods=['POST'])
@use_args(scan_limit_up_args, location="json")
def limit_up_scan(args):
    task = scan_limit_up_task.delay(**args)

    try:
        with db_manager.get_session() as session:
            scan_record = ScanResult(
                strategy_name='limit_up',
                task_id=task.id,
                status='PENDING',
                start_time=datetime.now()
            )
            session.add(scan_record)
    except Exception as e:
        current_app.logger.error(f"Failed to record scan task: {e}")

    return APIResponse.success(
        message="Limit up scan task started",
        data={
            "task_id": task.id,
            "params": args
        }
    )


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

import os
import json
from datetime import datetime
from flask import Blueprint, current_app
from webargs.flaskparser import use_args
from api.schemas.scans.near_ma_schema import scan_near_ma_args
from api.schemas.scans.td9_schema import scan_td9_args
from api.schemas.scans.limit_up_schema import scan_limit_up_args
from api.tasks.stock_tasks import scan_near_ma_task, scan_td9_task, scan_limit_up_task
from api.utils.response import APIResponse
from config.database import db_manager
from core.models import ScanResult

scans_bp = Blueprint('scans', __name__)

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

from flask import Blueprint, current_app
from api.celery_app import celery
from api.utils.response import APIResponse
from config.database import db_manager
from core.models import ScanResult

tasks_bp = Blueprint('tasks', __name__)

@tasks_bp.route('/<task_id>', methods=['GET'])
def get_task_status(task_id):
    """
    获取任务状态
    """
    # Use celery.AsyncResult instead of creating a standalone AsyncResult
    # This ensures it's bound to the configured app backend
    task_result = celery.AsyncResult(task_id)
    
    # Update scan record status if exists
    try:
        with db_manager.get_session() as session:
            scan_record = session.query(ScanResult).filter_by(task_id=task_id).first()
            if scan_record:
                # Update status if changed
                if scan_record.status != task_result.status:
                    scan_record.status = task_result.status
    except Exception as e:
        current_app.logger.error(f"Failed to update scan record status: {e}")
    
    data = {
        "task_id": task_id,
        "status": task_result.status,
        "result": task_result.result if task_result.ready() else None
    }
    
    if task_result.state == 'STARTED':
        data['progress'] = task_result.info
        
    return APIResponse.success(data=data)

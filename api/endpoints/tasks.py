from flask import Blueprint
from api.celery_app import celery
from api.utils.response import APIResponse

tasks_bp = Blueprint('tasks', __name__)

@tasks_bp.route('/<task_id>', methods=['GET'])
def get_task_status(task_id):
    """
    获取任务状态
    """
    # Use celery.AsyncResult instead of creating a standalone AsyncResult
    # This ensures it's bound to the configured app backend
    task_result = celery.AsyncResult(task_id)
    
    data = {
        "task_id": task_id,
        "status": task_result.status,
        "result": task_result.result if task_result.ready() else None
    }
    
    if task_result.state == 'STARTED':
        data['progress'] = task_result.info
        
    return APIResponse.success(data=data)

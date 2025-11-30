from flask import Blueprint, jsonify
from celery.result import AsyncResult

tasks_bp = Blueprint('tasks', __name__)

@tasks_bp.route('/<task_id>', methods=['GET'])
def get_task_status(task_id):
    """
    获取任务状态
    """
    task_result = AsyncResult(task_id)
    
    response = {
        "code": 200,
        "data": {
            "task_id": task_id,
            "status": task_result.status,
            "result": task_result.result if task_result.ready() else None
        }
    }
    
    if task_result.state == 'STARTED':
        response['data']['progress'] = task_result.info
        
    return jsonify(response)

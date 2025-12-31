from flask import Blueprint, current_app
from webargs import fields, validate
from webargs.flaskparser import use_args
from api.celery_app import celery
from api.utils.response import APIResponse
from config.database import db_manager
from core.models import ScanResult

tasks_bp = Blueprint('tasks', __name__)

list_tasks_args = {
    "page": fields.Int(load_default=1, validate=validate.Range(min=1)),
    "per_page": fields.Int(load_default=20, validate=validate.Range(min=1, max=100)),
    "task_type": fields.Str(load_default=None),
}


@tasks_bp.route('', methods=['GET'])
@use_args(list_tasks_args, location="query")
def list_tasks(args):
    page = args["page"]
    per_page = args["per_page"]
    task_type = args.get("task_type")
    task_type = task_type.split('.')[-1]
    with db_manager.get_session() as session:
        query = session.query(ScanResult)
        if task_type:
            query = query.filter(ScanResult.strategy_name == task_type)
        query = query.order_by(ScanResult.start_time.desc())
        total = query.count()
        items = query.offset((page - 1) * per_page).limit(per_page).all()
        data_items = [item.to_dict() for item in items]
        return APIResponse.page(
            items=data_items,
            total=total,
            page=page,
            per_page=per_page,
        )

@tasks_bp.route('/<task_id>', methods=['GET'])
def get_task_status(task_id):
    """
    获取任务状态
    """
    task_result = celery.AsyncResult(task_id)
    
    scan_result_data = None
    try:
        with db_manager.get_session() as session:
            scan_record = session.query(ScanResult).filter_by(task_id=task_id).first()
            if scan_record:
                # Update status if changed
                if scan_record.status != task_result.status:
                    scan_record.status = task_result.status
                if scan_record.result:
                    scan_result_data = scan_record.result
    except Exception as e:
        current_app.logger.error(f"Failed to update scan record status: {e}")

    result_value = None
    if task_result.ready() and task_result.result is not None:
        result_value = task_result.result
        try:
            import json
            json.dumps(result_value)
        except TypeError:
            result_value = str(result_value)
    elif scan_result_data is not None:
        try:
            import json
            result_value = json.loads(scan_result_data)
        except Exception:
            result_value = scan_result_data

    data = {
        "task_id": task_id,
        "status": task_result.status,
        "result": result_value
    }
    
    if task_result.state == 'STARTED':
        data['progress'] = task_result.info
        
    return APIResponse.success(data=data)


@tasks_bp.route('/persist/<task_id>', methods=['POST'])
def persist_task_result(task_id):
    task_result = celery.AsyncResult(task_id)
    if not task_result.ready():
        return APIResponse.error(
            message="任务尚未完成，无法持久化结果",
            code=400,
            data={"task_id": task_id, "status": task_result.state},
            status_code=400,
        )
    try:
        with db_manager.get_session() as session:
            scan_record = session.query(ScanResult).filter_by(task_id=task_id).first()
            if not scan_record:
                return APIResponse.error(
                    message="未找到对应的扫描记录",
                    code=404,
                    data={"task_id": task_id},
                    status_code=404,
                )
            scan_record.status = task_result.state
            try:
                import json
                serialized_result = json.dumps(task_result.result)
            except TypeError:
                serialized_result = str(task_result.result)
            scan_record.result = serialized_result
    except Exception as e:
        current_app.logger.error(f"Failed to persist task result for {task_id}: {e}")
        return APIResponse.error(
            message="任务结果持久化失败",
            code=500,
            data={"task_id": task_id},
            status_code=500,
        )
    return APIResponse.success(
        data={"task_id": task_id, "status": task_result.state},
        message="任务结果已保存到数据库"
    )


@tasks_bp.route('/cancel/<task_id>', methods=['POST'])
def cancel_task(task_id):
    task_result = celery.AsyncResult(task_id)
    current_state = task_result.state
    if current_state in ['SUCCESS', 'FAILURE', 'REVOKED']:
        data = {
            "task_id": task_id,
            "status": current_state,
            "message": "任务已结束，无法取消"
        }
        return APIResponse.error(
            message="任务已结束，无法取消",
            code=400,
            data=data,
            status_code=400,
        )
    try:
        task_result.revoke(terminate=True, signal='SIGTERM')
    except Exception as e:
        current_app.logger.error(f"Failed to revoke task {task_id}: {e}")
        return APIResponse.error(
            message="任务取消失败",
            code=500,
            data={"task_id": task_id},
            status_code=500,
        )
    try:
        with db_manager.get_session() as session:
            scan_record = session.query(ScanResult).filter_by(task_id=task_id).first()
            if scan_record:
                scan_record.status = 'REVOKED'
    except Exception as e:
        current_app.logger.error(f"Failed to update scan record status on cancel: {e}")
    data = {
        "task_id": task_id,
        "status": "REVOKED",
    }
    return APIResponse.success(data=data, message="任务取消请求已发送")


    

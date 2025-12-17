from celery import Celery
from config.settings import settings

def make_celery(app_name=__name__):
    """创建Celery实例"""
    redis_url = settings.celery.broker_url
    celery_app = Celery(app_name, backend=redis_url, broker=redis_url)
    
    celery_app.conf.update(
        broker_url=settings.celery.broker_url,
        result_backend=settings.celery.result_backend,
        result_expires=settings.celery.result_expires,
        task_serializer=settings.celery.task_serializer,
        result_serializer=settings.celery.result_serializer,
        accept_content=settings.celery.accept_content,
        timezone=settings.celery.timezone,
        enable_utc=True,
        include=['api.tasks.stock_tasks']  # Explicitly register tasks module
    )
    
    class ContextTask(celery_app.Task):
        def __call__(self, *args, **kwargs):
            # Lazy import to avoid circular dependency
            from api.app import create_app
            with create_app().app_context():
                return self.run(*args, **kwargs)

    celery_app.Task = ContextTask
    return celery_app

celery = make_celery("investing")

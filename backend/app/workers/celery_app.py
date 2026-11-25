from celery import Celery

from app.core.config import settings

celery_app = Celery("cv_ranker", broker=settings.redis_url, backend=settings.redis_url)
celery_app.conf.task_acks_late = True  # worker çökerse görev kaybolmaz


@celery_app.task
def ping() -> str:
    return "pong"

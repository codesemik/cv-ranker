from celery import Celery

from app.core.config import settings

celery_app = Celery("cv_ranker", broker=settings.redis_url, backend=settings.redis_url)
celery_app.conf.task_acks_late = True
celery_app.conf.task_reject_on_worker_lost = True  # worker ölürse görev kuyruğa geri döner
celery_app.conf.worker_prefetch_multiplier = 1  # uzun LLM görevlerini tek worker'a yığma
celery_app.conf.task_track_started = True
celery_app.autodiscover_tasks(["app.workers"])


@celery_app.task
def ping() -> str:
    return "pong"

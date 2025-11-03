import os
from celery import Celery

from core.config import get_settings

settings = get_settings()

CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", getattr(settings, "CELERY_BROKER_URL", "redis://redis:6379/0"))
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", getattr(settings, "CELERY_RESULT_BACKEND", CELERY_BROKER_URL))

celery = Celery("back_umbral", broker=CELERY_BROKER_URL, backend=CELERY_RESULT_BACKEND)

# Example basic configuration; users can override via environment variables
celery.conf.update(task_serializer='json', accept_content=['json'], result_serializer='json', timezone='UTC')

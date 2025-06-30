from celery import Celery
from app.shared.config import settings
from celery.signals import worker_init
from app.worker.services.ml_service import MLService

celery_app = Celery(
    "text_processor",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend
)

# Расширенная конфигурация для более надежной работы
celery_app.conf.update(
    # Сериализация
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],

    # Настройки задач
    task_acks_late=True,  # Подтверждение задачи только после успешного выполнения
    task_reject_on_worker_lost=True,  # Перезапуск задачи при потере воркера
    
    # Настройки воркеров
    worker_prefetch_multiplier=1,  # Ограничение количества задач, которые воркер берет за раз
    worker_max_tasks_per_child=200,  # Перезапуск воркера после 200 задач для предотвращения утечек памяти
    
    # Настройки результатов
    result_expires=3600,  # Хранение результатов в течение часа
)

# Include tasks module to ensure task discovery
celery_app.conf.include = ['app.worker.tasks']
@worker_init.connect
def _load_ml_service(sender, **kwargs):
    print("Загрузка ML-сервиса...")
    MLService()
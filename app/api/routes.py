from fastapi import APIRouter, HTTPException, Query
from app.api.schemas import (
    TextRequest, 
    TaskResponse, 
    TaskStatusResponse
)
from app.worker.tasks import add_review_task, find_similar_reviews
from celery.result import AsyncResult
from app.worker.celery_app import celery_app
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

@router.post(
    "/add_review",
    response_model=TaskResponse,
    summary="Добавить отзыв",
    description="Добавляет новый отзыв и его вектор в базу данных. Возвращает идентификатор задачи для отслеживания статуса."
)
async def add_review_endpoint(req: TextRequest):
    """
    Args:
        req (TextRequest): Текст отзыва для добавления.
    Returns:
        TaskResponse: Идентификатор задачи (task_id) для отслеживания статуса.
    """
    try:
        task = add_review_task.delay(req.text)
        return TaskResponse(task_id=task.id)
    except Exception as e:
        logger.error(f"Ошибка при добавлении отзыва: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post(
    "/find_similar",
    response_model=TaskResponse,
    summary="Найти похожие отзывы",
    description="Ищет отзывы, похожие на переданный текст. Возвращает идентификатор задачи для отслеживания статуса."
)
async def find_similar_endpoint(
    req: TextRequest,
    limit: int = Query(
        3,
        ge=1,
        le=10,
        description="Максимальное количество результатов (от 1 до 10, по умолчанию 3)"
    )
):
    """
    Args:
        req (TextRequest): Текст для поиска похожих отзывов.
        limit (int): Максимальное количество результатов (от 1 до 10, по умолчанию 3).
    Returns:
        TaskResponse: Идентификатор задачи (task_id) для отслеживания статуса.
    """
    try:
        task = find_similar_reviews.delay(req.text, limit)
        return TaskResponse(task_id=task.id)
    except Exception as e:
        logger.error(f"Ошибка при поиске похожих отзывов: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get(
    "/status/{task_id}",
    response_model=TaskStatusResponse,
    response_model_exclude_none=True,
    summary="Проверить статус задачи",
    description="Проверяет статус асинхронной задачи по её идентификатору. Возвращает статус и результат, если задача завершена."
)
async def get_status(
    task_id: str
):
    """
    Args:
        task_id (str): Идентификатор задачи.
    Returns:
        TaskStatusResponse: Статус задачи (pending, processing, done, error) и результат, если задача завершена.
    """
    try:
        task = AsyncResult(task_id, app=celery_app)
        
        if task.state == "PENDING":
            return TaskStatusResponse(status="pending")
        elif task.state in ("STARTED", "RETRY"):
            return TaskStatusResponse(status="processing")
        elif task.state == "SUCCESS":
            return TaskStatusResponse(status="done", data=task.result)
        else:
            return TaskStatusResponse(status="error", error=str(task.result))
    except Exception as e:
        logger.error(f"Ошибка при получении статуса задачи: {e}")
        raise HTTPException(status_code=500, detail=str(e)) 
import logging
import logging.config
from app.worker.celery_app import celery_app
from app.worker.services.review_service import ReviewService

logger = logging.getLogger(__name__)

@celery_app.task(name="tasks.add_review_task", bind=True, max_retries=3, default_retry_delay=10)
def add_review_task(self, text: str):
    """
    Задача для добавления отзыва
    
    Args:
        text: Текст отзыва
        
    Returns:
        dict: Информация о добавленном отзыве
    """
    try:
        logger.info(f"Начало задачи добавления отзыва: {text[:50]}...")
        result = ReviewService.add_new_review(text)
        logger.info(f"Отзыв успешно добавлен с id={result['id']}")
        return result
    except Exception as exc:
        logger.error(f"Ошибка при добавлении отзыва: {exc}")
        raise self.retry(exc=exc)

@celery_app.task(name="tasks.find_similar_reviews", bind=True, max_retries=3, default_retry_delay=10)
def find_similar_reviews(self, text: str, limit: int = 3):
    """
    Задача для поиска похожих отзывов
    
    Args:
        text: Текст для поиска похожих отзывов
        limit: Максимальное количество результатов
        
    Returns:
        dict: Результаты поиска
    """
    try:
        logger.info(f"Начало задачи поиска похожих отзывов: {text[:50]}...")
        result = ReviewService.find_similar(text, limit)
        logger.info(f"Найдено {len(result['results'])} похожих отзывов")
        return result
    except Exception as exc:
        logger.error(f"Ошибка при поиске похожих отзывов: {exc}")
        raise self.retry(exc=exc)
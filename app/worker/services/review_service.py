import logging
from app.db.database import add_review, find_similar_reviews
from app.worker.services.ml_service import MLService
from app.worker.redis_client import get_redis_client
import hashlib
import json

logger = logging.getLogger(__name__)

class ReviewService:
    """Сервис для работы с отзывами"""
    
    @staticmethod
    def add_new_review(text: str):
        """
        Добавление нового отзыва

        :param text: Текст отзыва
        :return: dict с информацией о добавленном отзыве
        """
        try:
            # Получаем эмбеддинг текста
            embedding = MLService().get_embedding(text)
            # Добавляем отзыв в базу данных
            review_id = add_review(text, embedding)
            return {
                "id": review_id,
                "text": text
            }
        except Exception as e:
            logger.error(f"Ошибка при добавлении отзыва: {e}")
            raise
    
    @staticmethod
    def find_similar(text: str, limit: int = 3):
        """
        Поиск похожих отзывов

        :param text: Текст для поиска похожих отзывов
        :param limit: Максимальное количество результатов
        :return: dict с результатами поиска
        """
        try:
            # -------------------------------------------------------------
            # Кэширование результатов в Redis
            # -------------------------------------------------------------
            redis_client = None  # будет установлен ниже при успешном подключении
            cache_key = f"similar:{hashlib.sha256(text.encode('utf-8')).hexdigest()}:{limit}"

            try:
                redis_client = get_redis_client()
                cached_value = redis_client.get(cache_key)
            except Exception as cache_exc:  # pragma: no cover – в тестах Redis недоступен
                logger.warning("Redis недоступен: %s", cache_exc)
                cached_value = None

            if cached_value:
                logger.info("Cache hit for key %s", cache_key)
                try:
                    return json.loads(cached_value)
                except json.JSONDecodeError:
                    # повреждённые данные в кэше – игнорируем
                    logger.warning("Повреждённый JSON в Redis по ключу %s", cache_key)
            else:
                logger.debug("Cache miss for key %s", cache_key)

            # Получаем эмбеддинг текста
            embedding = MLService().get_embedding(text)
            
            # Ищем похожие отзывы
            similar_reviews = find_similar_reviews(embedding, limit)
            
            result = {
                "query": text,
                "results": similar_reviews
            }
            # Пишем в кэш
            if redis_client is not None:
                try:
                    # Храним один час
                    redis_client.setex(cache_key, 3600, json.dumps(result))
                except Exception as cache_exc:  # pragma: no cover
                    logger.warning("Не удалось записать результат в Redis: %s", cache_exc)

            return result
        except Exception as e:
            logger.error(f"Ошибка при поиске похожих отзывов: {e}")
            raise
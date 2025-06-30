import logging
from functools import lru_cache

import redis

from app.shared.config import settings

logger = logging.getLogger(__name__)

# По умолчанию используем базу 2, чтобы не конфликтовать с Celery (0 и 1)
_DEFAULT_CACHE_DB = 2


@lru_cache()
def get_redis_client(db: int = _DEFAULT_CACHE_DB) -> redis.Redis:
    """Возвращает singleton-подключение к Redis.

    Параметры
    ----------
    db: int, optional
        Номер базы Redis. По умолчанию 2 – отделяемся от Celery broker/result.
    """
    try:
        client = redis.Redis(
            host=settings.redis_host,
            port=settings.redis_port,
            db=db,
            decode_responses=True,
        )
        # Пробуем обратиться к серверу, чтобы ошибка проявилась сразу
        client.ping()
        logger.info("Redis client initialised (db=%s)", db)
        return client
    except Exception as exc:  # pragma: no cover – падать приложение может, но в тестах заменят
        logger.error("Не удалось инициализировать Redis: %s", exc)
        raise 
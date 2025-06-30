#!/usr/bin/env python
"""
Скрипт для инициализации базы данных и загрузки векторов
"""
import torch
import logging
import logging.config
import sys
import argparse

from app.db.database import init_db, bulk_insert_reviews, reset_db, remove_duplicate_reviews
from app.shared.logger import LOGGING

# Настройка логирования
logging.config.dictConfig(LOGGING)
logger = logging.getLogger(__name__)

def load_vectors():
    """Загрузка векторов из файла и сохранение в БД"""
    try:
        # Загружаем векторы из файла
        logger.info("Загрузка векторов из файла...")
        data = torch.load("app/vectors/vectors.pt", weights_only=False)
        texts = data['texts']
        vecs = data['vecs'].float()
        
        # Подготавливаем данные для вставки
        records = []
        for text, vec in zip(texts, vecs):
            records.append((text, vec.tolist()))
        
        logger.info(f"Подготовлено {len(records)} записей для вставки в БД")
        
        # Вставляем данные в БД
        count = bulk_insert_reviews(records)
        
        logger.info(f"Загрузка векторов завершена успешно. Всего записей: {count}")
    except Exception as e:
        logger.error(f"Ошибка при загрузке векторов: {e}")
        raise

def parse_args():
    """Парсинг CLI-аргументов"""
    parser = argparse.ArgumentParser(
        description="Инициализация базы данных и загрузка векторных представлений"
    )
    parser.add_argument(
        "--reset-db",
        action="store_true",
        help="Полностью удалить существующие данные и заново создать структуру базы данных",
    )
    parser.add_argument(
        "--unique",
        action="store_true",
        help="Гарантировать уникальность записей: после загрузки удалить дубликаты",
    )
    parser.add_argument(
        "--load-vectors",
        action="store_true",
        help="Не загружать векторы при инициализации базы данных",
    )
    return parser.parse_args()

if __name__ == "__main__":
    args = parse_args()
    try:
        if args.reset_db:
            logger.info("Сброс базы данных и повторная инициализация...")
            reset_db()
        else:
            logger.info("Инициализация базы данных (без сброса)...")
            init_db()

        # Загружаем векторы, если не пропущено
        if args.load_vectors:
            load_vectors()
            logger.info("Векторы загружены")

        # Удаляем дубликаты, если указана соответствующая опция
        if args.unique:
            removed = remove_duplicate_reviews()
            logger.info(f"Удалено дубликатов: {removed}")

        logger.info("Инициализация завершена успешно")
    except Exception as e:
        logger.error(f"Ошибка при инициализации: {e}")
        sys.exit(1) 
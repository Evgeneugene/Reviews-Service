import logging
from typing import List, Sequence, Tuple

from sqlalchemy import (
    create_engine,
    Integer,
    Text as SQLText,
    DateTime,
    func,
    Index,
    select,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker, Session
from pgvector.sqlalchemy import Vector
import datetime

from app.shared.config import settings

logger = logging.getLogger(__name__)

engine = create_engine(str(settings.database_url), pool_pre_ping=True, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, future=True)

class Base(DeclarativeBase):
    pass

EMBEDDING_DIM = 768  # размерность эмбеддингов

class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    text: Mapped[str] = mapped_column(SQLText, nullable=False)
    embedding: Mapped[list] = mapped_column(Vector(EMBEDDING_DIM), nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index(
            "idx_reviews_embedding_ivfflat",
            "embedding",
            postgresql_using="ivfflat",
            postgresql_with={"lists": 100},
        ),
    )

def init_db():
    """Создание расширения pgvector и таблиц."""
    try:
        with engine.begin() as conn:
            conn.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS vector")
        Base.metadata.create_all(engine)
        logger.info("База данных инициализирована (SQLAlchemy)")
    except Exception as e:
        logger.error(f"Ошибка при инициализации базы данных: {e}")
        raise

def add_review(text: str, embedding: Sequence[float]):
    """Добавить один отзыв и вернуть его id."""
    try:
        with SessionLocal() as session:
            review = Review(text=text, embedding=list(embedding))
            session.add(review)
            session.commit()
            session.refresh(review)
            logger.info("Добавлен отзыв id=%s", review.id)
            return review.id
    except Exception as e:
        logger.error(f"Ошибка при добавлении отзыва: {e}")
        raise

def find_similar_reviews(embedding: Sequence[float], limit: int = 3):
    """Найти похожие отзывы по косинусному расстоянию."""
    try:
        with SessionLocal() as session:
            dist_expr = Review.embedding.cosine_distance(list(embedding))
            stmt = (
                select(Review.id, Review.text, dist_expr.label("distance"))
                .order_by(dist_expr)
                .limit(limit)
            )
            rows: List[Tuple[int, str, float]] = session.execute(stmt).all()

            results = []
            for review_id, review_text, distance in rows:
                similarity = max(0.0, 1.0 - float(distance))
                results.append({
                    "id": review_id,
                    "text": review_text,
                    "similarity": similarity,
                })
            return results
    except Exception as e:
        logger.error(f"Ошибка при поиске похожих отзывов: {e}")
        raise

def bulk_insert_reviews(records):
    """Массовая вставка отзывов.

    Args:
        records: последовательность (text, embedding)
    Returns: общее количество строк в таблице после вставки
    """
    try:
        with SessionLocal() as session:
            objs = [Review(text=text, embedding=list(vec)) for text, vec in records]
            session.bulk_save_objects(objs)
            session.commit()
            total: int = session.scalar(select(func.count(Review.id)))
            logger.info("Bulk insert: теперь в таблице %s строк", total)
            return total
    except Exception as e:
        logger.error(f"Ошибка при массовой вставке отзывов: {e}")
        raise

def reset_db():
    """Полностью удалить таблицы и создать заново."""
    try:
        Base.metadata.drop_all(engine)
        logger.info("Таблицы удалены")
        init_db()
    except Exception as e:
        logger.error(f"Ошибка при сбросе базы данных: {e}")
        raise

def remove_duplicate_reviews():
    """Удалить дубликаты по тексту. Возвращает количество удалённых строк."""
    try:
        with SessionLocal() as session:
            dup_subq = (
                select(
                    Review.id,
                    func.row_number().over(
                        partition_by=Review.text,
                        order_by=Review.id
                    ).label("rn"),
                ).subquery()
            )

            del_stmt = (
                Review.__table__.delete()
                .where(Review.id.in_(select(dup_subq.c.id).where(dup_subq.c.rn > 1)))
            )

            result = session.execute(del_stmt)
            session.commit()
            deleted = result.rowcount or 0
            logger.info("Удалено дубликатов: %s", deleted)
            return deleted
    except Exception as e:
        logger.error(f"Ошибка при удалении дубликатов: {e}")
        raise
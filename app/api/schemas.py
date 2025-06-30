from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Any
from datetime import datetime

class TextRequest(BaseModel):
    """Запрос с текстом для обработки"""
    text: str = Field(..., min_length=1, max_length=10000, description="Текст для обработки")

class TaskResponse(BaseModel):
    """Ответ с идентификатором задачи"""
    task_id: str = Field(..., description="Идентификатор задачи")

class TaskStatusResponse(BaseModel):
    """Ответ со статусом задачи.

    Помимо общего для всех задач поля ``status`` содержит также
    дополнительную информацию, специфичную для каждой задачи и доступную
    только после её завершения. Если задача ещё выполняется – поле
    ``data`` будет ``null``.
    """

    status: str = Field(..., description="Статус задачи (pending, processing, done, error)")
    data: Optional[Any] = Field(
        None,
        description=(
            "Дополнительные данные, специфичные для завершённой задачи. Например, "
            "для add_review это информация о добавленном отзыве, а для find_similar "
            "— исходный запрос и список найденных отзывов."
        ),
    )
    error: Optional[str] = Field(None, description="Сообщение об ошибке") 
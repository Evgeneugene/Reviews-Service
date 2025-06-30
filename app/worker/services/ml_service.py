import torch
from transformers import AutoTokenizer, AutoModel
import logging
from app.shared.config import settings

logger = logging.getLogger(__name__)

class MLService:
    """
    Сервис для работы с ML-моделью.
    Реализует паттерн Singleton для экономии ресурсов.
    """

    _instance = None
    _model = None
    _tokenizer = None

    def __new__(cls):
        if cls._instance is None:
            logger.info("Инициализация MLService")
            cls._instance = super(MLService, cls).__new__(cls)
            if cls._model is None or cls._tokenizer is None:
                cls._load_model()
        return cls._instance

    @classmethod
    def _load_model(cls):
        """
        Загрузка модели и токенизатора

        :return: None
        """
        try:
            logger.info(f"Загрузка модели из {settings.ml_path}")
            model_id = settings.ml_id          
            cache_dir = settings.ml_path
            cls._tokenizer = AutoTokenizer.from_pretrained(model_id, cache_dir=cache_dir)
            cls._model = AutoModel.from_pretrained(model_id, cache_dir=cache_dir, device_map="cpu").eval()
            logger.info("Модель успешно загружена")
        except Exception as e:
            logger.error(f"Ошибка при загрузке модели: {e}")
            raise

    def get_embedding(self, text: str) -> list:
        """
        Получение эмбеддинга для текста

        :param text: Текст для получения эмбеддинга
        :return: Эмбеддинг текста в виде списка
        """
        try:
            with torch.no_grad():
                inputs = self._tokenizer(text, return_tensors="pt", truncation=True, padding=True)
                outputs = self._model(**inputs)
                # Используем CLS-токен в качестве эмбеддинга всего текста
                embedding = outputs.last_hidden_state[:, 0, :]
            return embedding.squeeze().tolist()
        except Exception as e:
            logger.error(f"Ошибка при получении эмбеддинга: {e}")
            raise

    def batch_get_embeddings(self, texts: list) -> list:
        """
        Получение эмбеддингов для списка текстов

        :param texts: Список текстов для получения эмбеддингов
        :return: Список эмбеддингов
        """
        try:
            with torch.no_grad():
                inputs = self._tokenizer(texts, return_tensors="pt", truncation=True, padding=True)
                outputs = self._model(**inputs)
                # Используем CLS-токен в качестве эмбеддинга всего текста
                embeddings = outputs.last_hidden_state[:, 0, :]
            return [emb.tolist() for emb in embeddings]
        except Exception as e:
            logger.error(f"Ошибка при получении эмбеддингов: {e}")
            raise 


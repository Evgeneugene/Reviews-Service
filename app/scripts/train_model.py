"""
Скрипт для дообучения модели DistilBERT на датасете отзывов IMDB 
"""
import os
import sys
import logging
import logging.config
import torch
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    Trainer,
    TrainingArguments,
)
from datasets import load_dataset
import numpy as np
from tqdm import tqdm
from app.shared.logger import LOGGING
import wandb

# Настройка логирования
logging.config.dictConfig(LOGGING)
logger = logging.getLogger(__name__)

# Инициализация W&B
wandb.init(project="my_distilbert_project")

# Параметры обучения
BATCH_SIZE = 16
EPOCHS = 2
LEARNING_RATE = 2e-5
MAX_LENGTH = 128
MODEL_NAME = "distilbert-base-uncased"
OUTPUT_DIR = "my_distilbert_sentiment"

def load_imdb_dataset():
    """Загрузка датасета IMDB"""
    logger.info("Загрузка датасета IMDB...")
    dataset = load_dataset("imdb")
    return dataset

def tokenize_dataset(dataset, tokenizer):
    """Токенизация датасета"""
    logger.info("Токенизация датасета...")

    def tokenize_function(examples):
        return tokenizer(
            examples["text"],
            padding="max_length",
            truncation=True,
            max_length=MAX_LENGTH,
        )

    tokenized_dataset = dataset.map(
        tokenize_function,
        batched=True,
        remove_columns=["text"],
    )

    return tokenized_dataset

def save_model_and_tokenizer(model, tokenizer, output_dir):
    """Сохранение модели и токенизатора"""
    logger.info(f"Сохранение модели в {output_dir}...")

    # Создаем директорию, если её нет
    os.makedirs(output_dir, exist_ok=True)

    # Сохраняем модель и токенизатор
    model.save_pretrained(output_dir)
    tokenizer.save_pretrained(output_dir)

    logger.info("Модель и токенизатор успешно сохранены")

def extract_embeddings(model, tokenizer, dataset, output_file, device):
    """Извлечение векторных представлений для текстов"""
    logger.info("Извлечение векторных представлений...")

    model.eval()
    texts = []
    embeddings = []

    # Берем только 1000 примеров для векторизации
    samples = dataset["train"].select(range(1000))

    for example in tqdm(samples, desc="Извлечение векторов"):
        text = example["text"]
        texts.append(text)

        # Токенизация текста
        inputs = tokenizer(
            text,
            return_tensors="pt",
            padding="max_length",
            truncation=True,
            max_length=MAX_LENGTH,
        ).to(device)

        # Получение эмбеддингов
        with torch.no_grad():
            outputs = model.distilbert(**inputs)
            # Берем последний скрытый слой
            embedding = outputs.last_hidden_state[:, 0, :]  # CLS-токен
            embeddings.append(embedding.cpu())

    # Объединяем все эмбеддинги
    embeddings_tensor = torch.cat(embeddings, dim=0)

    # Сохраняем тексты и эмбеддинги
    torch.save(
        {
            "texts": texts,
            "vecs": embeddings_tensor,
        },
        output_file,
    )

    logger.info(f"Векторные представления сохранены в {output_file}")
    logger.info(f"Размер тензора эмбеддингов: {embeddings_tensor.shape}")

def main():
    """Основная функция"""
    try:
        # Определяем устройство
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        logger.info(f"Используемое устройство: {device}")

        dataset = load_imdb_dataset()
        tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
        tokenized_dataset = tokenize_dataset(dataset, tokenizer)
        model = AutoModelForSequenceClassification.from_pretrained(
            MODEL_NAME,
            num_labels=2,  # Бинарная классификация (положительный/отрицательный)
        )
        training_args = TrainingArguments(
            output_dir=OUTPUT_DIR,
            num_train_epochs=EPOCHS,
            per_device_train_batch_size=BATCH_SIZE,
            learning_rate=LEARNING_RATE,
            logging_dir=os.path.join(OUTPUT_DIR, "logs"),
            logging_steps=100,
            save_strategy="epoch",
            report_to=["wandb"],
            remove_unused_columns=False,
            load_best_model_at_end=False,
        )

        trainer = Trainer(
            model=model,
            args=training_args,
            train_dataset=tokenized_dataset["train"],
            tokenizer=tokenizer,
        )

        # Обучаем модель
        logger.info("Начало обучения модели с помощью Trainer...")
        trainer.train()

        # Сохраняем модель и токенизатор
        save_model_and_tokenizer(model, tokenizer, OUTPUT_DIR)

        model.to(device)

        # Извлекаем векторные представления
        extract_embeddings(model, tokenizer, dataset, "vectors.pt", device)

        logger.info("Обучение и векторизация успешно завершены")
    except Exception as e:
        logger.error(f"Ошибка при обучении модели: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main() 
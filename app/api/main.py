import logging
import logging.config
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import time
from app.api.routes import router as api_router
from app.shared.logger import LOGGING
from app.shared.config import settings

# Настройка логирования
logging.config.dictConfig(LOGGING)
logger = logging.getLogger(__name__)

# Создание приложения FastAPI
app = FastAPI(
    title=settings.app_name,
    description="Сервис для поиска похожих отзывов по смыслу",
    version=settings.app_version,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Добавление middleware для CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Middleware для логирования запросов
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    
    # Обработка запроса
    try:
        response = await call_next(request)
        process_time = time.time() - start_time
        logger.info(
            f"Request: {request.method} {request.url.path} "
            f"Status: {response.status_code} "
            f"Time: {process_time:.3f}s"
        )
        return response
    except Exception as e:
        process_time = time.time() - start_time
        logger.error(
            f"Request: {request.method} {request.url.path} "
            f"Error: {str(e)} "
            f"Time: {process_time:.3f}s"
        )
        
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal Server Error"}
        )

# Обработчик исключений
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Необработанное исключение: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal Server Error"}
    )

# Подключение маршрутов API
app.include_router(api_router, prefix="/api/v1")

@app.get("/")
async def root():
    """Корневой эндпоинт для проверки работоспособности сервиса с какой-то минимальной информацией"""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "ok"
    }

@app.get("/health")
async def health_check():
    """Эндпоинт для проверки для автоматических проверок и Liveness/Readiness в кубере."""
    return {"status": "healthy"} 
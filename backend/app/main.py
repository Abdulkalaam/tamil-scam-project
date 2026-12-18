import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import router as api_router
from app.core.config import Settings, get_settings
from app.core.database import build_engine_and_session, init_db
from app.core.security import InMemoryRateLimiter, RateLimitMiddleware, SecurityHeadersMiddleware
from app.services.ocr_service import OCRService
from app.services.scam_detector import ScamDetectionPipeline
from app.services.vector_engine import VectorSearchEngine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def create_app(custom_settings: Settings | None = None) -> FastAPI:
    settings = custom_settings or get_settings()
    rate_limiter = InMemoryRateLimiter(
        max_requests=settings.RATE_LIMIT_REQUESTS,
        window_seconds=settings.RATE_LIMIT_WINDOW_SECONDS,
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        logger.info("Starting %s...", settings.APP_NAME)
        db_engine, session_factory = build_engine_and_session(settings.DATABASE_URL)
        init_db(db_engine)
        app.state.db_engine = db_engine
        app.state.SessionLocal = session_factory

        vector_engine = VectorSearchEngine(settings)
        vector_engine.initialize()

        ocr_service = OCRService(settings)
        app.state.pipeline = ScamDetectionPipeline(
            settings=settings,
            vector_engine=vector_engine,
            ocr_service=ocr_service,
        )
        app.state.rate_limiter = rate_limiter
        logger.info("Pipeline ready (FAISS vectors=%d).", vector_engine.index_size)
        yield
        db_engine.dispose()
        logger.info("Shutting down %s.", settings.APP_NAME)

    app = FastAPI(
        title=settings.APP_NAME,
        description="Explainable Tamil, English, and Tanglish Financial Scam SMS Detection API using Transformer Embeddings & FAISS.",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RateLimitMiddleware, settings=settings, limiter=rate_limiter)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content={"detail": "An internal server error occurred while processing your request."},
        )

    app.include_router(api_router, prefix=settings.API_PREFIX)
    return app


app = create_app()

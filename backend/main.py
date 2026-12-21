from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.analysis import router as analysis_router
from backend.api.auth import router as auth_router
from backend.api.evaluation import router as evaluation_router
from backend.api.fairness import router as fairness_router
from backend.api.jobs import router as jobs_router
from backend.api.reports import router as reports_router
from backend.api.resumes import router as resumes_router
from backend.config import get_settings
from backend.database.base import Base
from backend.database.session import get_engine
import backend.models  # noqa: F401 - register all 12 ORM tables


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    engine = get_engine()
    Base.metadata.create_all(bind=engine)
    yield


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        description=(
            "An Evidence-Driven, Explainable and Fair Framework for "
            "Resume-Job Matching and Candidate Trust Assessment."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )

    cors_kwargs = dict(
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )
    if settings.CORS_ORIGIN_REGEX:
        cors_kwargs["allow_origin_regex"] = settings.CORS_ORIGIN_REGEX

    app.add_middleware(
        CORSMiddleware,
        **cors_kwargs,
    )

    app.include_router(auth_router, prefix=settings.API_V1_PREFIX)
    app.include_router(resumes_router, prefix=settings.API_V1_PREFIX)
    app.include_router(jobs_router, prefix=settings.API_V1_PREFIX)
    app.include_router(analysis_router, prefix=settings.API_V1_PREFIX)
    app.include_router(fairness_router, prefix=settings.API_V1_PREFIX)
    app.include_router(reports_router, prefix=settings.API_V1_PREFIX)
    app.include_router(evaluation_router, prefix=settings.API_V1_PREFIX)

    @app.get("/health", tags=["System"])
    def health_check() -> dict:
        return {
            "status": "ok",
            "app": settings.APP_NAME,
            "version": "1.0.0",
            "decision_support_only": True,
        }

    return app


app = create_app()

import logging
import logging.config
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.database import connect_db, disconnect_db
from app.routes import session, question

LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            "format": "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            "datefmt": "%Y-%m-%d %H:%M:%S",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "default",
        },
    },
    "root": {
        "level": "INFO",
        "handlers": ["console"],
    },
    "loggers": {
        "app": {"level": "DEBUG", "handlers": ["console"], "propagate": False},
        "uvicorn": {"level": "INFO"},
    },
}

logging.config.dictConfig(LOGGING_CONFIG)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Adaptive Diagnostic Engine",
    description=(
        "AI-driven Computerized Adaptive Testing (CAT) system using "
        "3-Parameter IRT, Maximum Fisher Information item selection, "
        "SEM-based early stopping, and Grok-powered personalized study plans."
    ),
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(session.router, prefix="/api", tags=["Session"])
app.include_router(question.router, prefix="/api", tags=["Questions"])


@app.on_event("startup")
async def startup():
    await connect_db()
    logger.info("Adaptive Diagnostic Engine v2.0.0 started.")


@app.on_event("shutdown")
async def shutdown():
    await disconnect_db()
    logger.info("Server shutdown complete.")


@app.get("/", tags=["Default"])
async def root():
    return {
        "name": "Adaptive Diagnostic Engine",
        "version": "2.0.0",
        "algorithm": "3PL IRT + Maximum Fisher Information + SEM Early Stopping",
        "ai": "Grok (xAI) via OpenAI-compatible API",
        "docs": "/docs",
        "health": "/api/health",
    }

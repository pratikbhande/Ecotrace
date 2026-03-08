import os
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from database import engine, Base
import models  # noqa: F401 — registers all models

# Create tables
Base.metadata.create_all(bind=engine)

from routes import projects, servers, usage, alerts, chat
from services.scheduler import start_scheduler
from seed import seed_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting EcoTrace API...")
    seed_database()
    start_scheduler()
    logger.info("EcoTrace API ready.")
    yield
    # Shutdown
    from services.scheduler import scheduler
    if scheduler.running:
        scheduler.shutdown(wait=False)
    logger.info("EcoTrace API shutdown complete.")


app = FastAPI(
    title="EcoTrace API",
    description="Carbon Footprint Intelligence Dashboard API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(projects.router, prefix="/api", tags=["projects"])
app.include_router(servers.router, prefix="/api", tags=["servers"])
app.include_router(usage.router, prefix="/api", tags=["usage"])
app.include_router(alerts.router, prefix="/api", tags=["alerts"])
app.include_router(chat.router, prefix="/api", tags=["chat"])


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "ecotrace-api", "version": "1.0.0"}

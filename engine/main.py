"""NarrateStudio Python Engine — FastAPI backend."""

import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from engine.api import books, nlp, tts, voices
from engine.db.repository import get_engine
from engine.tts.cache import AudioCacheManager
from engine.tts.fish_client import FishSpeechClient

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle."""
    logger.info("Starting NarrateStudio Engine...")

    # Initialize database
    get_engine()
    logger.info("Database initialized")

    # Initialize TTS client
    client = FishSpeechClient()
    cache = AudioCacheManager()
    tts.init_tts(client, cache)

    is_healthy = await client.health_check()
    if is_healthy:
        logger.info("Fish Speech server connected")
    else:
        logger.warning("Fish Speech server not available — TTS will not work until it's started")

    yield

    # Shutdown
    await client.close()
    logger.info("Engine stopped")


app = FastAPI(
    title="NarrateStudio Engine",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS for Electron renderer
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes
app.include_router(books.router)
app.include_router(nlp.router)
app.include_router(tts.router)
app.include_router(voices.router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "narrate-studio-engine"}


if __name__ == "__main__":
    uvicorn.run(
        "engine.main:app",
        host="127.0.0.1",
        port=9876,
        reload=True,
        log_level="info",
    )

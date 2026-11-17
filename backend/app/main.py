"""Fasal Nigehbaan API entry point. Run: uvicorn app.main:app --reload (from backend/)."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import config
from .health import run_checks

app = FastAPI(
    title="Fasal Nigehbaan API",
    description="Satellite crop health and irrigation advisory (decision support, not an irrigation controller).",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    """Status of satellite, weather, LLM and TTS providers."""
    return run_checks()

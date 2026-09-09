from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.api.routes import router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: validate critical config
    from app.core.config import config
    import os, pathlib

    # Ensure project root exists
    pathlib.Path(config.OVIO_PROJECT_ROOT).mkdir(parents=True, exist_ok=True)
    pathlib.Path(config.OVIO_MEDIA_ROOT).mkdir(parents=True, exist_ok=True)

    print(f"[OVIO] Backend starting. Project root: {config.OVIO_PROJECT_ROOT}")
    print(f"[OVIO] Gemini model: {config.GEMINI_PRIMARY_MODEL}")

    # Warm Gemini client
    try:
        from app.core.ai import gemini_client
        print(f"[OVIO] Gemini client initialized.")
    except Exception as e:
        print(f"[OVIO] WARNING: Gemini client failed to initialize: {e}")

    yield
    print("[OVIO] Backend shutdown.")


app = FastAPI(
    title="OVIO API",
    description="Orchestration of Video Intelligence & Optimization — AI-powered DaVinci Resolve automation",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/")
def root():
    return {
        "service": "OVIO API",
        "version": "1.0.0",
        "docs": "/docs",
    }

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root (two levels up from this file)
_env_path = Path(__file__).parent.parent.parent.parent / ".env"
load_dotenv(dotenv_path=_env_path)

class Config:
    # Gemini
    GEMINI_PRIMARY_API_KEY: str = os.getenv("GEMINI_PRIMARY_API_KEY", "")
    GEMINI_PRIMARY_MODEL: str = os.getenv("GEMINI_PRIMARY_MODEL", "gemini-2.5-flash")
    GEMINI_FALLBACK_API_KEY: str = os.getenv("GEMINI_FALLBACK_API_KEY", "")
    GEMINI_FALLBACK_MODEL: str = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-2.5-flash")

    # Google Cloud
    GOOGLE_CLOUD_PROJECT: str = os.getenv("GOOGLE_CLOUD_PROJECT", "")
    GOOGLE_CLOUD_LOCATION: str = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")

    # Parallel
    PARALLEL_API_KEY: str = os.getenv("PARALLEL_API_KEY", "")

    # Media
    OVIO_MEDIA_ROOT: str = os.getenv("OVIO_MEDIA_ROOT", r"C:\Projects\Ovio\media")
    OVIO_PROJECT_ROOT: str = os.getenv("OVIO_PROJECT_ROOT", r"C:\Projects\Ovio\projects")

    # DaVinci Local Worker
    RESOLVE_WORKER_URL: str = os.getenv("RESOLVE_WORKER_URL", "http://localhost:7799")
    RESOLVE_SCRIPT_API: str = os.getenv("RESOLVE_SCRIPT_API", "")
    RESOLVE_SCRIPT_LIB: str = os.getenv("RESOLVE_SCRIPT_LIB", "")

    # App
    MAX_CORRECTION_RETRIES: int = int(os.getenv("MAX_CORRECTION_RETRIES", "3"))
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

config = Config()

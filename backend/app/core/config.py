import os
from pathlib import Path
from dotenv import load_dotenv

# Search for .env file across standard project root and backend directories
_possible_env_paths = [
    Path(__file__).resolve().parent.parent.parent.parent / ".env",
    Path(__file__).resolve().parent.parent.parent / ".env",
    Path.cwd() / ".env",
]

for env_path in _possible_env_paths:
    if env_path.is_file():
        load_dotenv(dotenv_path=env_path)
        break
else:
    load_dotenv()


class Config:
    # Gemini AI Configuration
    GEMINI_PRIMARY_API_KEY: str = os.getenv("GEMINI_PRIMARY_API_KEY", "")
    GEMINI_PRIMARY_MODEL: str = os.getenv("GEMINI_PRIMARY_MODEL", "gemini-2.5-flash")
    GEMINI_FALLBACK_API_KEY: str = os.getenv("GEMINI_FALLBACK_API_KEY", "")
    GEMINI_FALLBACK_MODEL: str = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-2.5-flash")

    # Google Cloud and Vertex AI / Agent Builder Configuration
    GOOGLE_CLOUD_PROJECT: str = os.getenv("GOOGLE_CLOUD_PROJECT", "")
    GOOGLE_CLOUD_LOCATION: str = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
    GOOGLE_APPLICATION_CREDENTIALS: str = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "")
    GCS_BUCKET_NAME: str = os.getenv("GCS_BUCKET_NAME", "ovio-cinema-renders")

    # Partner Integration: Parallel (Search API and MCP Adapter)
    PARALLEL_API_KEY: str = os.getenv("PARALLEL_API_KEY", "")
    PARALLEL_API_BASE_URL: str = os.getenv("PARALLEL_API_BASE_URL", "https://api.parallel.ai/v1")

    # Media and Project Storage Paths
    OVIO_MEDIA_ROOT: str = os.getenv("OVIO_MEDIA_ROOT", r"C:\Projects\Ovio\media")
    OVIO_PROJECT_ROOT: str = os.getenv("OVIO_PROJECT_ROOT", r"C:\Projects\Ovio\projects")

    # DaVinci Resolve Local Worker
    RESOLVE_WORKER_URL: str = os.getenv("RESOLVE_WORKER_URL", "http://localhost:7799")
    RESOLVE_SCRIPT_API: str = os.getenv("RESOLVE_SCRIPT_API", "")
    RESOLVE_SCRIPT_LIB: str = os.getenv("RESOLVE_SCRIPT_LIB", "")

    # Application Behavior
    MAX_CORRECTION_RETRIES: int = int(os.getenv("MAX_CORRECTION_RETRIES", "3"))
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")


config = Config()

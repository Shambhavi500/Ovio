"""
OVIO Media Service.
Discovers, inspects, and caches metadata for media files (Photos + Videos).
Supports Images: JPG, JPEG, PNG, WEBP, BMP, TIFF.
Supports Videos: MP4, MOV, AVI, MKV, MXF, M4V, WMV.
"""
import os
import re
import json
import uuid
import subprocess
from pathlib import Path
from typing import Optional
from PIL import Image

from app.core.schemas import MediaFile
from app.core.config import config
from app.core.security import validate_path, SecurityError

_CACHE: dict[str, MediaFile] = {}  # path -> MediaFile

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff", ".tif"}
VIDEO_EXTS = {".mp4", ".mov", ".avi", ".mkv", ".mxf", ".r3d", ".braw", ".m4v", ".wmv"}
ALL_MEDIA_EXTS = IMAGE_EXTS | VIDEO_EXTS


def _get_ffmpeg_exe() -> Optional[str]:
    """Get path to ffmpeg executable, checking imageio_ffmpeg first."""
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        import shutil
        return shutil.which("ffmpeg")


def _run_ffprobe(file_path: str) -> Optional[dict]:
    """Run ffprobe to extract media metadata if available on system."""
    import shutil
    if not shutil.which("ffprobe"):
        return None
    try:
        result = subprocess.run(
            [
                "ffprobe", "-v", "quiet",
                "-print_format", "json",
                "-show_streams", "-show_format",
                file_path
            ],
            capture_output=True, text=True, timeout=15
        )
        if result.returncode == 0:
            return json.loads(result.stdout)
    except Exception:
        pass
    return None


def _probe_video_with_ffmpeg(file_path: str) -> dict:
    """Probe video metadata using ffmpeg -i."""
    ffmpeg_exe = _get_ffmpeg_exe()
    if not ffmpeg_exe:
        return {}

    try:
        result = subprocess.run(
            [ffmpeg_exe, "-hide_banner", "-i", file_path],
            capture_output=True, text=True, timeout=15
        )
        stderr = result.stderr or ""
    except Exception:
        return {}

    meta = {}
    # Duration: 00:00:10.50
    dur_match = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", stderr)
    if dur_match:
        h, m, s = float(dur_match.group(1)), float(dur_match.group(2)), float(dur_match.group(3))
        meta["duration"] = round(h * 3600 + m * 60 + s, 2)

    # Video stream: Stream #0:0... Video: h264 (...), yuv420p, 1920x1080 [SAR 1:1 DAR 16:9], 30 fps
    video_match = re.search(r"Video:\s*(\w+)[^,\n]*,[^,\n]*,.*?(\d{2,5})x(\d{2,5})", stderr)
    if video_match:
        meta["codec"] = video_match.group(1)
        meta["resolution"] = f"{video_match.group(2)}x{video_match.group(3)}"

    # FPS
    fps_match = re.search(r"(\d+(?:\.\d+)?)\s*fps", stderr)
    if fps_match:
        meta["fps"] = float(fps_match.group(1))

    # Audio
    if "Audio:" in stderr:
        meta["audio"] = True
    else:
        meta["audio"] = False

    return meta


def inspect_file(file_path: str) -> MediaFile:
    """
    Inspect a single media file (photo or video) and return MediaFile metadata.
    """
    if file_path in _CACHE:
        return _CACHE[file_path]

    try:
        safe_path = validate_path(file_path)
    except SecurityError as e:
        raise ValueError(f"Media access denied: {e}")

    if not safe_path.exists():
        raise FileNotFoundError(f"Media file not found: {file_path}")

    filename = safe_path.name
    size = safe_path.stat().st_size
    suffix = safe_path.suffix.lower()

    if size == 0:
        raise ValueError(f"Corrupted media file (0 bytes): {filename}")

    if suffix not in ALL_MEDIA_EXTS:
        raise ValueError(f"Unsupported media extension '{suffix}'. Supported: {sorted(ALL_MEDIA_EXTS)}")

    duration = None
    resolution = None
    fps = None
    codec = None
    audio = False
    is_image = suffix in IMAGE_EXTS

    # 1. Image handling
    if is_image:
        try:
            with Image.open(safe_path) as img:
                w, h = img.size
                resolution = f"{w}x{h}"
                codec = img.format or suffix.lstrip(".").upper()
                duration = 5.0  # default 5.0 seconds on timeline
                audio = False
                fps = None
        except Exception as e:
            raise ValueError(f"Corrupted or unreadable image file '{filename}': {e}")

    # 2. Video handling
    else:
        # Try ffprobe first
        probe = _run_ffprobe(str(safe_path))
        if probe:
            streams = probe.get("streams", [])
            fmt = probe.get("format", {})
            duration = float(fmt.get("duration", 0)) or None

            for stream in streams:
                if stream.get("codec_type") == "video":
                    w = stream.get("width")
                    h = stream.get("height")
                    if w and h:
                        resolution = f"{w}x{h}"
                    raw_fps = stream.get("r_frame_rate", "")
                    if "/" in raw_fps:
                        parts = raw_fps.split("/")
                        try:
                            fps = round(int(parts[0]) / int(parts[1]), 3)
                        except ZeroDivisionError:
                            pass
                    codec = stream.get("codec_name")
                elif stream.get("codec_type") == "audio":
                    audio = True
        else:
            # Fallback to ffmpeg -i
            meta = _probe_video_with_ffmpeg(str(safe_path))
            duration = meta.get("duration")
            resolution = meta.get("resolution")
            fps = meta.get("fps")
            codec = meta.get("codec")
            audio = meta.get("audio", False)

    media_file = MediaFile(
        id=str(uuid.uuid5(uuid.NAMESPACE_URL, str(safe_path))),
        filename=filename,
        path=str(safe_path),
        duration=duration,
        resolution=resolution,
        fps=fps,
        codec=codec,
        audio=audio,
        size_bytes=size,
    )
    _CACHE[file_path] = media_file
    return media_file


def inspect_files(file_paths: list[str]) -> list[MediaFile]:
    """Inspect multiple media files."""
    results = []
    for fp in file_paths:
        try:
            results.append(inspect_file(fp))
        except Exception as e:
            results.append(MediaFile(
                id=str(uuid.uuid4()),
                filename=os.path.basename(fp),
                path=fp,
                analysis={"error": str(e)},
            ))
    return results


def discover_media(directory: str) -> list[MediaFile]:
    """Discover all media files (photos + videos) in a directory."""
    try:
        safe_dir = validate_path(directory)
    except SecurityError as e:
        raise ValueError(str(e))

    found = []
    for p in safe_dir.iterdir():
        if p.is_file() and p.suffix.lower() in ALL_MEDIA_EXTS:
            try:
                found.append(inspect_file(str(p)))
            except Exception:
                pass
    return found


def clear_cache() -> None:
    """Clear the metadata cache."""
    _CACHE.clear()

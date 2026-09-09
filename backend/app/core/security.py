import os
from pathlib import Path
from app.core.config import config


class SecurityError(Exception):
    """Raised when a path traversal or unauthorized access is detected."""
    pass


ALLOWED_ROOTS = [
    Path(config.OVIO_MEDIA_ROOT).resolve(),
    Path(config.OVIO_PROJECT_ROOT).resolve(),
    Path(r"C:\Projects\Ovio").resolve(),
]


def validate_path(raw_path: str, allow_non_existent: bool = False) -> Path:
    """
    Validate that a given path is within an allowed root.
    Rejects: path traversal (../), symlink escapes, absolute paths outside roots.

    Returns the resolved Path if valid.
    Raises SecurityError if invalid.
    """
    if not raw_path:
        raise SecurityError("Empty path provided.")

    try:
        resolved = Path(raw_path).resolve()
    except Exception as e:
        raise SecurityError(f"Invalid path: {e}")

    # Reject traversal attempts in the raw string
    if ".." in Path(raw_path).parts:
        raise SecurityError(f"Path traversal detected in: {raw_path}")

    # Check against allowed roots
    for root in ALLOWED_ROOTS:
        try:
            resolved.relative_to(root)
            # Also check for symlink escape
            if resolved.is_symlink():
                real = resolved.readlink() if hasattr(resolved, "readlink") else Path(os.readlink(resolved))
                real_resolved = real.resolve()
                real_resolved.relative_to(root)  # Will raise ValueError if outside
            # Existence check
            if not allow_non_existent and not resolved.exists():
                raise SecurityError(f"Path does not exist: {resolved}")
            return resolved
        except ValueError:
            continue  # Not under this root, try next

    raise SecurityError(
        f"Access denied: path '{resolved}' is outside allowed roots. "
        f"Allowed: {[str(r) for r in ALLOWED_ROOTS]}"
    )


def add_allowed_root(path: str) -> None:
    """Dynamically add an allowed root (e.g., when user configures a media root)."""
    resolved = Path(path).resolve()
    if resolved not in ALLOWED_ROOTS:
        ALLOWED_ROOTS.append(resolved)


def is_safe_filename(filename: str) -> bool:
    """Basic filename safety check."""
    dangerous = ["..", "/", "\\", ":", "*", "?", '"', "<", ">", "|"]
    return not any(c in filename for c in dangerous)

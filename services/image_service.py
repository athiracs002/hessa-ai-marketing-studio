"""Persistent product image validation, optimization, storage, and cleanup."""

from __future__ import annotations

import base64
import io
from pathlib import Path
import re
from typing import Iterable, List, Optional, Tuple
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from uuid import uuid4

from PIL import Image, ImageOps, UnidentifiedImageError

from core.config import BASE_DIR, get_config
from core.constants import MAX_IMAGE_FILE_SIZE_BYTES
from models.product import Product
from utils.logger import get_logger

logger = get_logger(__name__)

_FORMAT_TO_EXT = {
    "JPEG": ("jpg", "image/jpeg"),
    "PNG": ("png", "image/png"),
    "WEBP": ("webp", "image/webp"),
}
_EXT_TO_MIME = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}
_MAX_IMAGE_DIMENSION = 1600


def is_http_url(value: Optional[str]) -> bool:
    """Return True if value is a valid HTTP or HTTPS URL."""
    if not value:
        return False
    parsed = urlparse(value.strip())
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def validate_image_bytes(raw_bytes: bytes) -> Tuple[bytes, str]:
    """Validate format, size <= 10 MB, and optimize oversized images preserving aspect ratio."""
    if not raw_bytes:
        raise ValueError("Uploaded image file is empty.")
    if len(raw_bytes) > MAX_IMAGE_FILE_SIZE_BYTES:
        raise ValueError("Image exceeds the 10 MB maximum file size limit.")

    try:
        with Image.open(io.BytesIO(raw_bytes)) as probe_img:
            probe_img.verify()
        with Image.open(io.BytesIO(raw_bytes)) as img:
            fmt = (img.format or "").upper()
            if fmt not in _FORMAT_TO_EXT:
                raise ValueError(
                    f"Unsupported image format '{fmt or 'unknown'}'. Allowed: JPG, JPEG, PNG, WebP."
                )
            ext, _ = _FORMAT_TO_EXT[fmt]

            normalized = ImageOps.exif_transpose(img)
            if max(normalized.size) > _MAX_IMAGE_DIMENSION:
                normalized.thumbnail(
                    (_MAX_IMAGE_DIMENSION, _MAX_IMAGE_DIMENSION),
                    Image.Resampling.LANCZOS,
                )

            out_buf = io.BytesIO()
            if fmt == "JPEG":
                if normalized.mode in {"RGBA", "LA", "P"}:
                    normalized = normalized.convert("RGB")
                normalized.save(out_buf, format="JPEG", quality=88, optimize=True)
            elif fmt == "PNG":
                normalized.save(out_buf, format="PNG", optimize=True)
            else:
                normalized.save(out_buf, format="WEBP", quality=88)

            return out_buf.getvalue(), ext
    except ValueError:
        raise
    except (UnidentifiedImageError, OSError, SyntaxError) as exc:
        raise ValueError("Invalid or corrupted image file. Please upload a valid JPG, PNG, or WebP.") from exc


def save_uploaded_image(
    raw_bytes: bytes,
    product_id: str,
    images_dir: Optional[Path] = None,
) -> str:
    """Validate, optimize, and persist an uploaded product image to disk.

    Returns a normalized workspace-relative path (e.g., `data/product_images/HF013_abc.jpg`)
    when stored inside BASE_DIR, or an absolute path string otherwise.
    """
    optimized_bytes, ext = validate_image_bytes(raw_bytes)
    target_dir = (images_dir or get_config().product_images_dir).resolve()
    target_dir.mkdir(parents=True, exist_ok=True)

    safe_pid = re.sub(r"[^A-Za-z0-9_-]", "", product_id) or "PRODUCT"
    filename = f"{safe_pid}_{uuid4().hex[:10]}.{ext}"
    dest = target_dir / filename
    dest.write_bytes(optimized_bytes)

    try:
        rel = dest.relative_to(BASE_DIR.resolve())
        return rel.as_posix()
    except ValueError:
        return str(dest)


def resolve_local_image_path(image_ref: Optional[str]) -> Optional[Path]:
    """Resolve a non-URL image reference to an existing local Path if available."""
    if not image_ref or is_http_url(image_ref):
        return None
    candidate = Path(image_ref)
    if not candidate.is_absolute():
        candidate = BASE_DIR / candidate
    try:
        resolved = candidate.resolve()
        if resolved.is_file():
            return resolved
    except OSError:
        return None
    return None


def image_ref_to_display_src(image_ref: Optional[str]) -> Optional[str]:
    """Convert an HTTP URL or local image path into a browser-renderable src URI."""
    if not image_ref:
        return None
    if is_http_url(image_ref):
        return image_ref.strip()
    local_path = resolve_local_image_path(image_ref)
    if local_path is None:
        return None
    mime = _EXT_TO_MIME.get(local_path.suffix.lower(), "image/jpeg")
    try:
        encoded = base64.b64encode(local_path.read_bytes()).decode("ascii")
        return f"data:{mime};base64,{encoded}"
    except OSError:
        return None


def probe_image_url(url: str, timeout: float = 5.0) -> Tuple[bool, str]:
    """Check HTTP/HTTPS URL syntax and remote reachability/content-type for preview."""
    cleaned = url.strip()
    if not is_http_url(cleaned):
        return False, "Please enter a valid HTTP or HTTPS image URL."

    headers = {"User-Agent": "Mozilla/5.0"}
    for method in ("HEAD", "GET"):
        try:
            req = Request(cleaned, headers=headers, method=method)
            with urlopen(req, timeout=timeout) as resp:
                status = getattr(resp, "status", 200)
                ctype = (resp.headers.get("Content-Type") or "").lower()
                if status >= 400:
                    return False, f"Image URL returned HTTP {status}."
                if ctype and not (ctype.startswith("image/") or "octet-stream" in ctype):
                    return False, f"URL did not return an image content-type ({ctype})."
                return True, "Image URL verified."
        except Exception as exc:
            if method == "HEAD":
                continue
            return False, f"Could not reach image URL ({exc})."
    return False, "Image URL unavailable."


def cleanup_unreferenced_images(
    products: List[Product],
    candidate_refs: Iterable[str],
    images_dir: Optional[Path] = None,
) -> List[str]:
    """Delete local managed image files that are no longer referenced by any product."""
    target_dir = (images_dir or get_config().product_images_dir).resolve()
    referenced_paths: set[Path] = set()
    for prod in products:
        for ref in prod.all_images:
            resolved = resolve_local_image_path(ref)
            if resolved is not None:
                referenced_paths.add(resolved)

    deleted: List[str] = []
    for ref in candidate_refs:
        resolved = resolve_local_image_path(ref)
        if resolved is None:
            continue
        # Only manage files inside the designated product_images directory
        try:
            resolved.relative_to(target_dir)
        except ValueError:
            continue
        if resolved in referenced_paths:
            continue
        try:
            resolved.unlink()
            deleted.append(ref)
        except OSError as exc:
            logger.warning("Failed to remove unreferenced image %s: %s", ref, exc)
    return deleted

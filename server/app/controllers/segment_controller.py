from __future__ import annotations
import asyncio
import os

from fastapi import HTTPException, UploadFile

from app.config import settings
from app.services.segmenter_service import get_segmenter
from app.services.job_service import create_job_dir, build_zip

_JPEG_MAGIC = b"\xff\xd8\xff"
_PNG_MAGIC = b"\x89\x50\x4e\x47"
_ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png"}


def _is_valid_image_bytes(header: bytes) -> bool:
    return header[:3] == _JPEG_MAGIC or header[:4] == _PNG_MAGIC


def _write_bytes(path: str, data: bytes) -> None:
    with open(path, "wb") as fh:
        fh.write(data)


async def run_segment_job(
    file: UploadFile,
    min_area: int,
    classes: str | None,
    clip_threshold: float,
) -> tuple[str, str, str]:
    """
    Validate the upload and run the full segmentation pipeline.

    Returns:
        (zip_path, job_dir, jobid)

    Raises:
        HTTPException 400  — invalid file type or content
        HTTPException 413  — file too large
        HTTPException 422  — parameter out of range
    """
    # --- Content-type check ---
    if file.content_type not in _ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Unsupported file type '{file.content_type}'. "
                "Only image/jpeg and image/png are accepted."
            ),
        )

    # --- Read entire upload (needed for size + magic byte checks before touching disk) ---
    raw = await file.read()

    if len(raw) > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=413,
            detail=(
                f"File exceeds the maximum allowed size of {settings.max_upload_size_mb} MB. "
                f"Received {len(raw) / 1024 / 1024:.1f} MB."
            ),
        )

    if len(raw) < 4:
        raise HTTPException(status_code=400, detail="File is too small to be a valid image.")

    # --- Magic byte check (guards against spoofed content-type) ---
    if not _is_valid_image_bytes(raw):
        raise HTTPException(
            status_code=400,
            detail="File content does not match a valid JPEG or PNG signature.",
        )

    # --- Parameter validation ---
    if min_area < 0:
        raise HTTPException(status_code=422, detail="min_area must be >= 0.")
    if not (0.0 <= clip_threshold <= 1.0):
        raise HTTPException(
            status_code=422, detail="clip_threshold must be between 0.0 and 1.0."
        )

    # --- Parse class list ---
    classes_list: list[str] | None = None
    if classes:
        classes_list = [c.strip() for c in classes.split(",") if c.strip()] or None

    # --- Create isolated job workspace ---
    jobid, job_dir = create_job_dir()

    safe_name = (file.filename or "upload.jpg").replace("/", "_").replace("\\", "_")
    input_path = os.path.join(job_dir, safe_name)
    out_dir = os.path.join(job_dir, "out")

    # Offload all blocking disk I/O to a thread pool so the event loop stays free
    await asyncio.to_thread(os.makedirs, out_dir, exist_ok=True)
    await asyncio.to_thread(_write_bytes, input_path, raw)

    # CRITICAL: segment_image() is entirely synchronous (SAM inference + CLIP + cv2 + PIL).
    # It can take 30-60 seconds. Running it directly in an async function would block the
    # entire event loop and starve every other request. asyncio.to_thread() runs it in
    # the default ThreadPoolExecutor, keeping the event loop responsive.
    saved = await asyncio.to_thread(
        get_segmenter().segment_image,
        input_path,
        out_dir,
        min_area,
        classes_list,
        clip_threshold,
    )

    # build_zip() does synchronous zipfile I/O — also offloaded
    zip_path = await asyncio.to_thread(build_zip, saved, job_dir)

    return zip_path, job_dir, jobid

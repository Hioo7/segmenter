from __future__ import annotations
import os
import shutil
import uuid
import zipfile

from app.config import settings


def create_job_dir() -> tuple[str, str]:
    """
    Create a UUID-isolated job directory under settings.jobs_dir.

    Returns:
        (jobid, job_dir) — the UUID string and absolute path to the job directory.
    """
    jobid = str(uuid.uuid4())
    job_dir = os.path.join(settings.jobs_dir, jobid)
    os.makedirs(job_dir, exist_ok=True)
    return jobid, job_dir


def build_zip(saved_paths: list[str], job_dir: str) -> str:
    """
    Zip all segment output files into segments.zip inside job_dir.

    Args:
        saved_paths: absolute paths returned by Segmenter.segment_image()
        job_dir: the job's root directory

    Returns:
        Absolute path to the created zip file.
    """
    zip_path = os.path.join(job_dir, "segments.zip")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in saved_paths:
            zf.write(p, arcname=os.path.basename(p))
    return zip_path


def cleanup_job(job_dir: str) -> None:
    """
    Delete the job directory and all contents.

    No-op in dev mode. In production mode, deletes the directory after the
    response has been sent (called as a FastAPI BackgroundTask).
    """
    if not settings.is_production:
        return
    if os.path.isdir(job_dir):
        shutil.rmtree(job_dir, ignore_errors=True)

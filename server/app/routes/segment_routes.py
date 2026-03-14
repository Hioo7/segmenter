from __future__ import annotations
import asyncio
import os
import zipfile

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, JSONResponse

from app.config import settings
from app.controllers.segment_controller import run_segment_job
from app.services.job_service import build_zip, cleanup_job

router = APIRouter()


@router.post("/segment", summary="Segment an image into parts")
async def segment(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(..., description="JPEG or PNG image to segment"),
    min_area: int | None = Query(
        default=None,
        ge=0,
        description="Minimum mask area in pixels. Defaults to DEFAULT_MIN_AREA env var.",
    ),
    classes: str | None = Query(
        default=None,
        description=(
            "Comma-separated class names for CLIP to score against "
            "(e.g. 'flower,leaf,stem'). Leave empty to use the built-in open-vocabulary list."
        ),
    ),
    clip_threshold: float | None = Query(
        default=None,
        ge=0.0,
        le=1.0,
        description=(
            "Minimum CLIP similarity score to keep a mask (0–1). "
            "Defaults to DEFAULT_CLIP_THRESHOLD env var."
        ),
    ),
):
    resolved_min_area = min_area if min_area is not None else settings.default_min_area
    resolved_threshold = clip_threshold if clip_threshold is not None else settings.default_clip_threshold

    zip_path, job_dir, jobid = await run_segment_job(
        file=file,
        min_area=resolved_min_area,
        classes=classes,
        clip_threshold=resolved_threshold,
    )

    # Cleanup runs AFTER the FileResponse bytes are fully sent to the client.
    # In dev mode cleanup_job is a no-op; in production it deletes the job dir.
    background_tasks.add_task(cleanup_job, job_dir)

    return FileResponse(
        zip_path,
        media_type="application/zip",
        filename="segments.zip",
        headers={"X-Job-Id": jobid},
        background=background_tasks,
    )


@router.get("/jobs/{jobid}/files", summary="List output files for a job")
async def list_job_files(jobid: str):
    out_dir = os.path.join(settings.jobs_dir, jobid, "out")
    exists = await asyncio.to_thread(os.path.exists, out_dir)
    if not exists:
        raise HTTPException(status_code=404, detail="Job not found")
    files = await asyncio.to_thread(os.listdir, out_dir)
    return JSONResponse({"jobid": jobid, "files": sorted(files)})


@router.get("/jobs/{jobid}/download", summary="Download the segments zip for a job")
async def download_job_zip(jobid: str):
    job_dir = os.path.join(settings.jobs_dir, jobid)
    zip_path = os.path.join(job_dir, "segments.zip")

    zip_exists = await asyncio.to_thread(os.path.exists, zip_path)
    if not zip_exists:
        out_dir = os.path.join(job_dir, "out")
        out_exists = await asyncio.to_thread(os.path.exists, out_dir)
        if not out_exists:
            raise HTTPException(status_code=404, detail="Job not found")
        file_names = await asyncio.to_thread(os.listdir, out_dir)
        saved = [os.path.join(out_dir, f) for f in file_names]
        zip_path = await asyncio.to_thread(build_zip, saved, job_dir)

    return FileResponse(zip_path, media_type="application/zip", filename="segments.zip")


@router.get("/jobs/{jobid}/file/{filename}", summary="Download a single output file")
async def get_job_file(jobid: str, filename: str):
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid filename.")
    file_path = os.path.join(settings.jobs_dir, jobid, "out", filename)
    exists = await asyncio.to_thread(os.path.exists, file_path)
    if not exists:
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(file_path)

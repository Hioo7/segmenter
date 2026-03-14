from __future__ import annotations
import os
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.services.segmenter_service import init_segmenter
from app.routes.segment_routes import router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ---- Startup ----
    os.makedirs(settings.jobs_dir, exist_ok=True)
    os.makedirs(settings.models_dir, exist_ok=True)

    print(f"[startup] run_mode    = {settings.run_mode}")
    print(f"[startup] jobs_dir    = {settings.jobs_dir}")
    print(f"[startup] models_dir  = {settings.models_dir}")
    print(f"[startup] checkpoint  = {settings.resolved_sam_checkpoint}")
    print("[startup] Loading SAM ViT-H + CLIP ViT-L/14 — this may take a minute on first run ...")

    init_segmenter()

    print("[startup] Models ready. Accepting requests.")
    yield

    # ---- Shutdown ----
    print("[shutdown] Server stopping.")


def create_app() -> FastAPI:
    app = FastAPI(
        title="Image Segmenter",
        description=(
            "Zero-shot image segmentation service powered by SAM ViT-H and CLIP ViT-L/14. "
            "Segments any image into labeled parts without retraining."
        ),
        version="2.0.0",
        lifespan=lifespan,
    )

    # ✅ ADD CORS HERE
    origins = [
        "http://localhost:5173",  # React Vite frontend
    ]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,   # allow React app
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # routes
    app.include_router(router)

    return app


app = create_app()


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.run_mode == "dev",
    )
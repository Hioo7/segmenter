# Image Segmenter

Zero-shot image segmentation service. Upload any JPEG or PNG and receive a ZIP of segmented parts — no retraining needed.

Powered by **SAM ViT-H** (Segment Anything) for mask generation and **CLIP ViT-L/14** for zero-shot semantic labeling.

---

## Project structure

```
segmenter/
├── app/
│   ├── config/         # Pydantic settings (env vars)
│   ├── controllers/    # Request validation + pipeline orchestration
│   ├── routes/         # FastAPI router definitions
│   ├── services/       # Segmentation pipeline + job lifecycle
│   └── main.py         # App factory + lifespan
├── gunicorn.conf.py    # Gunicorn config (used in Docker)
├── Dockerfile
├── .env.template       # Copy to .env before running
└── requirements.txt
```

---

## Local development

### 1. Create and activate a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

```bash
cp .env.template .env
# Edit .env if needed — defaults work out of the box for dev
```

### 4. Run the development server

```bash
python -m app.main
```

The server starts at `http://localhost:8000` with hot-reload enabled in `dev` mode.

> **First run:** SAM ViT-H (~2.4 GB) downloads automatically to `models/` on startup. CLIP ViT-L/14 (~1.7 GB) downloads from OpenAI's CDN. Expect 5-10 minutes on first boot depending on your connection.

---

## Docker

### Build the image

```bash
docker build -t segmenter .
```

### Run the container

```bash
docker run -p 8000:8000 \
  -v $(pwd)/models:/app/models \
  -v $(pwd)/jobs:/app/jobs \
  segmenter
```

Mounting `models/` means the SAM checkpoint persists across container restarts and rebuilds — it only downloads once.

### Override settings at runtime

```bash
docker run -p 8000:8000 \
  -v $(pwd)/models:/app/models \
  -v $(pwd)/jobs:/app/jobs \
  -e GUNICORN_WORKERS=2 \
  -e DEFAULT_CLIP_THRESHOLD=0.3 \
  segmenter
```

Or pass a full env file:

```bash
docker run -p 8000:8000 \
  -v $(pwd)/models:/app/models \
  -v $(pwd)/jobs:/app/jobs \
  --env-file .env \
  segmenter
```

---

## API

### `POST /segment`

Upload an image, receive a ZIP of segmented parts.

| Parameter | Type | Default | Description |
|---|---|---|---|
| `file` | file | required | JPEG or PNG image |
| `classes` | string | — | Comma-separated labels for CLIP (e.g. `flower,leaf,stem`). Leave empty to use the built-in 40-class vocabulary. |
| `clip_threshold` | float | `0.2` | Minimum CLIP similarity to keep a mask (0–1). Higher = stricter. |
| `min_area` | int | `100` | Minimum mask area in pixels. |

**Response:** `segments.zip` containing:
- `{index}_{label}_score_{confidence}.png` — per-instance RGBA crops
- `class_{label}_merged.png` — full-image binary mask per class
- `class_{label}_merged_crop.png` — bounding-box crop of merged mask
- `overlay.png` — colour-coded overlay of all masks

The `X-Job-Id` response header contains the job UUID for subsequent requests.

**Example (curl):**

```bash
curl -X POST http://localhost:8000/segment \
  -F "file=@photo.jpg" \
  -F "classes=sky,tree,building" \
  --output segments.zip
```

---

### `GET /jobs/{jobid}/files`

List all output files for a completed job (dev mode only — files are deleted in production).

### `GET /jobs/{jobid}/download`

Re-download the `segments.zip` for a job.

### `GET /jobs/{jobid}/file/{filename}`

Download a single output file by name.

---

## Configuration reference

All settings are read from environment variables or a `.env` file.

| Variable | Default | Description |
|---|---|---|
| `RUN_MODE` | `dev` | `dev` keeps job folders after responding; `production` deletes them. |
| `JOBS_DIR` | `jobs` | Directory for per-job working files. |
| `MODELS_DIR` | `models` | Directory where SAM checkpoint is stored. |
| `SAM_CHECKPOINT` | — | Optional explicit path to a SAM `.pth` file. |
| `MAX_UPLOAD_SIZE_MB` | `20` | Maximum accepted upload size. |
| `DEFAULT_CLIP_THRESHOLD` | `0.2` | Default CLIP similarity threshold. |
| `DEFAULT_MIN_AREA` | `100` | Default minimum mask area in pixels. |
| `HOST` | `0.0.0.0` | Bind address. |
| `PORT` | `8000` | Bind port. |
| `GUNICORN_WORKERS` | `1` | Number of Gunicorn worker processes. Each worker loads ~4.1 GB of models. |
| `GUNICORN_TIMEOUT` | `300` | Worker timeout in seconds. Must exceed worst-case inference time. |
| `LOG_LEVEL` | `info` | Gunicorn/Uvicorn log level. |

FROM python:3.11-slim

# System deps: OpenCV requires libGL + libGLib; git is needed to install SAM/CLIP from GitHub
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgl1-mesa-glx \
        libglib2.0-0 \
        git \
    && rm -rf /var/lib/apt/lists/*

# Non-root runtime user
RUN groupadd --gid 1001 appgroup \
    && useradd --uid 1001 --gid appgroup --shell /bin/bash --create-home appuser

WORKDIR /app

# Install Python dependencies (cached layer — rebuild only when requirements change)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source and Gunicorn config
COPY app/ app/
COPY gunicorn.conf.py .

# Create volume mount points with correct ownership
RUN mkdir -p models jobs && chown -R appuser:appgroup /app

USER appuser

# models/ and jobs/ are mounted externally so state survives container restarts
VOLUME ["/app/models", "/app/jobs"]

EXPOSE 8000

# Production defaults — override via environment variables or --env-file
ENV RUN_MODE=production \
    JOBS_DIR=/app/jobs \
    MODELS_DIR=/app/models \
    HOST=0.0.0.0 \
    PORT=8000 \
    GUNICORN_WORKERS=1 \
    GUNICORN_TIMEOUT=300 \
    LOG_LEVEL=info

CMD ["gunicorn", "app.main:app", "--config", "gunicorn.conf.py"]

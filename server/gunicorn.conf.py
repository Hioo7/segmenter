import os

# Bind address — matches the Dockerfile EXPOSE and ENV defaults
bind = f"0.0.0.0:{os.getenv('PORT', '8000')}"

# UvicornWorker gives each Gunicorn process a full ASGI/asyncio event loop.
# Pure Gunicorn sync workers do not support ASGI — this class is required for FastAPI.
worker_class = "uvicorn.workers.UvicornWorker"

# WARNING: each worker loads its own copy of SAM ViT-H (~2.4 GB) + CLIP ViT-L/14 (~1.7 GB).
# 2 workers = ~8 GB RAM, 4 workers = ~16 GB RAM.
# Since heavy inference is offloaded to asyncio.to_thread(), a single worker can
# serve multiple concurrent requests. Keep this low unless you have the RAM budget.
workers = int(os.getenv("GUNICORN_WORKERS", "1"))

# Gunicorn kills any worker that doesn't respond within `timeout` seconds.
# SAM inference can take 30-60 s; set this well above your worst-case inference time.
timeout = int(os.getenv("GUNICORN_TIMEOUT", "300"))

# How long to wait for connections to close during graceful shutdown
graceful_timeout = 30

# Keep-alive for idle connections
keepalive = 5

# Log to stdout/stderr so Docker/container runtimes capture them
loglevel = os.getenv("LOG_LEVEL", "info")
accesslog = "-"
errorlog = "-"

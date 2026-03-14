from __future__ import annotations
import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    run_mode: str = Field(default="dev", pattern="^(dev|production)$")
    jobs_dir: str = Field(default="jobs")
    models_dir: str = Field(default="models")
    # Optional explicit path to a SAM checkpoint; overrides the default derived from models_dir
    sam_checkpoint: str | None = Field(default=None)
    max_upload_size_mb: int = Field(default=20)
    default_clip_threshold: float = Field(default=0.2)
    default_min_area: int = Field(default=100)
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000)

    @property
    def resolved_sam_checkpoint(self) -> str:
        if self.sam_checkpoint:
            return self.sam_checkpoint
        return os.path.join(self.models_dir, "sam_vit_h_4b8939.pth")

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def is_production(self) -> bool:
        return self.run_mode == "production"


settings = Settings()

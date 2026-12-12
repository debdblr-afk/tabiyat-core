"""Configuration loaded once from the environment / .env."""
from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Tabiyat core"
    app_version: str = "1.1.0"
    port: int = 8080
    environment: str = "development"
    stub_mode: bool = False
    auto_migrate: bool = False
    auto_seed: bool = False

    database_url: str = "postgresql://localhost/tabiyat_core"
    internal_api_key: str = "dev-internal-key"
    phone_hash_salt: str = "dev-salt-change-me"

    nebius_base_url: str = "https://api.tokenfactory.nebius.com/v1/"
    nebius_api_key: str = ""
    nebius_model: str = "meta-llama/Meta-Llama-3.1-70B-Instruct"
    model_temperature: float = 0.1
    model_max_tokens: int = 700
    model_timeout_seconds: float = 25.0
    model_input_usd_per_m: float = 0.50
    model_output_usd_per_m: float = 1.50
    model_budget_usd: float = 25.0

    demo_data_notice: bool = True
    cors_origins: str = Field(default="", description="Comma-separated, optional.")

    @property
    def model_configured(self) -> bool:
        return bool(self.nebius_api_key and self.nebius_model and self.nebius_base_url)

    @property
    def model_label(self) -> str:
        return f"nebius/{self.nebius_model}" if self.model_configured else "fallback/keyword"

    @property
    def allowed_origins(self) -> list[str]:
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

"""Configuration: secrets from the environment/.env, everything else from YAML."""

import os
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal
from zoneinfo import ZoneInfo

import yaml
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(os.getenv("TENDER_WATCH_ROOT", Path(__file__).resolve().parents[2]))


class ConfigError(Exception):
    """Raised when a configuration file is missing or malformed."""


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")  # catch typos in YAML keys


class AppConfig(StrictModel):
    name: str
    timezone: str

    @field_validator("timezone")
    @classmethod
    def known_timezone(cls, value: str) -> str:
        ZoneInfo(value)
        return value


class HttpConfig(StrictModel):
    timeout_seconds: float = Field(gt=0)
    max_retries: int = Field(ge=0)
    backoff_seconds: float = Field(ge=0)
    requests_per_minute: int = Field(gt=0)


class OcrConfig(StrictModel):
    min_chars_per_page: int = Field(ge=0)
    mode: Literal["fast", "balanced", "accurate"]


class LlmConfig(StrictModel):
    model: str


class LoggingConfig(StrictModel):
    level: Literal["DEBUG", "INFO", "WARNING", "ERROR"]
    directory: str
    max_bytes: int = Field(gt=0)
    backup_count: int = Field(ge=0)


class Settings(StrictModel):
    app: AppConfig
    http: HttpConfig
    ocr: OcrConfig
    llm: LlmConfig
    logging: LoggingConfig


class Secrets(BaseSettings):
    model_config = SettingsConfigDict(env_file_encoding="utf-8", extra="ignore")

    datalab_api_key: SecretStr = SecretStr("")
    llm_api_key: SecretStr = SecretStr("")
    telegram_bot_token: SecretStr = SecretStr("")
    telegram_chat_id: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: SecretStr = SecretStr("")
    smtp_from_email: str = ""
    notification_email: str = ""

    @field_validator("smtp_port", mode="before")
    @classmethod
    def blank_port_uses_default(cls, value: Any) -> Any:
        return 587 if value == "" else value


def load_yaml(path: Path) -> dict[str, Any]:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise ConfigError(f"Cannot load {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"{path} must contain a mapping")
    return data


@lru_cache
def get_settings() -> Settings:
    return Settings.model_validate(load_yaml(PROJECT_ROOT / "config" / "settings.yaml"))


@lru_cache
def get_secrets() -> Secrets:
        return Secrets(_env_file=PROJECT_ROOT / ".env")  # pyright: ignore[reportCallIssue]

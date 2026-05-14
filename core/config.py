import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        return default


def _first_env(*names: str, default: str = "") -> str:
    for name in names:
        value = os.getenv(name)
        if value and value.strip():
            return value.strip()
    return default


@dataclass(frozen=True)
class Settings:
    API_KEY: str
    BASE_URL: str
    VLM_MODEL: str
    GRADIO_SERVER_NAME: str
    GRADIO_SERVER_PORT: int
    PROMPT_DIR: Path

    def require_api_key(self) -> str:
        if not self.API_KEY:
            raise ValueError("API_KEY is not set. Add API_KEY or OPENAI_API_KEY to .env.")
        return self.API_KEY

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            API_KEY=_first_env("OPENAI_API_KEY", "API_KEY"),
            BASE_URL=_first_env("OPENAI_BASE_URL", "BASE_URL", default="https://api.avalai.ir/v1"),
            VLM_MODEL=_first_env("VLM_MODEL", "MODEL_NAME", "CHAT_MODEL", default="gpt-4o-mini"),
            GRADIO_SERVER_NAME=_first_env("GRADIO_SERVER_NAME", default="127.0.0.1"),
            GRADIO_SERVER_PORT=_env_int("GRADIO_SERVER_PORT", 7860),
            PROMPT_DIR=PROJECT_ROOT / "app" / "prompts",
        )


settings = Settings.from_env()

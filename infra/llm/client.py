import logging
from typing import Any, TypeVar

import instructor
from openai import OpenAI
from pydantic import BaseModel

from core.config import Settings

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


class ModelRequestError(Exception):
    pass


class OpenAIClient:
    """OpenAI-compatible Instructor client for structured text and vision requests."""

    def __init__(self, config: Settings | None = None):
        self.settings = config or Settings.from_env()
        self.client = OpenAI(
            api_key=self.settings.require_api_key(),
            base_url=self.settings.BASE_URL or None,
        )
        self.structured_client = instructor.from_openai(
            self.client,
            mode=instructor.Mode.JSON,
        )
        logger.info("Initialized OpenAI-compatible VLM client with model %s", self.settings.VLM_MODEL)

    def structured_completion(
        self,
        response_model: type[T],
        messages: list[dict[str, Any]],
        temperature: float = 0.2,
        model: str | None = None,
        max_tokens: int | None = None,
        max_retries: int = 2,
    ) -> T:
        kwargs: dict[str, Any] = {
            "model": model or self.settings.VLM_MODEL,
            "response_model": response_model,
            "messages": messages,
            "temperature": temperature,
            "max_retries": max_retries,
        }
        if max_tokens is not None:
            kwargs["max_tokens"] = max_tokens

        try:
            return self.structured_client.chat.completions.create(**kwargs)
        except Exception as exc:
            logger.error("Structured VLM completion failed", exc_info=True)
            raise ModelRequestError(str(exc)) from exc

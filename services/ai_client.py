"""Gemini AI client wrapper with structured JSON parsing and bounded retries (Section 8)."""

from __future__ import annotations

import json
import re
from typing import Any, Optional, Type, TypeVar

from pydantic import BaseModel, ValidationError

from core.config import AppConfig, get_config
from utils.logger import get_logger

T = TypeVar("T", bound=BaseModel)
logger = get_logger(__name__)

_CODE_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


class AIClientError(Exception):
    """Typed AI service error mapped to SRS Section 12 error codes."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message

    def __str__(self) -> str:
        return f"[{self.code}] {self.message}"


class GeminiAIClient:
    """Wrapper around the Google Gen AI SDK enforcing structured Pydantic output."""

    def __init__(
        self,
        config: Optional[AppConfig] = None,
        sdk_client: Any = None,
    ) -> None:
        self.config = config or get_config()
        self._sdk_client = sdk_client

    def _get_client(self) -> Any:
        if self._sdk_client is not None:
            return self._sdk_client
        if not self.config.gemini_api_key:
            raise AIClientError(
                "ERR-03",
                "Gemini API key is missing. Add GEMINI_API_KEY to .env or Streamlit secrets.",
            )
        from google import genai
        from google.genai import types

        http_options = types.HttpOptions(
            timeout=self.config.request_timeout_seconds * 1000
        )
        self._sdk_client = genai.Client(
            api_key=self.config.gemini_api_key,
            http_options=http_options,
        )
        return self._sdk_client

    def generate_structured(
        self,
        system_instruction: str,
        user_prompt: str,
        schema: Type[T],
        temperature: Optional[float] = None,
    ) -> T:
        """Call Gemini and validate JSON against `schema` with bounded retries."""
        client = self._get_client()
        temp = (
            self.config.generation_temperature
            if temperature is None
            else temperature
        )

        last_error: Optional[Exception] = None
        prompt_to_send = user_prompt

        for attempt in range(self.config.max_retries + 1):
            try:
                raw_text = self._invoke_model(
                    client=client,
                    system_instruction=system_instruction,
                    user_prompt=prompt_to_send,
                    schema=schema,
                    temperature=temp,
                )
                cleaned = self._clean_json_text(raw_text)
                return schema.model_validate_json(cleaned)
            except AIClientError:
                raise
            except (json.JSONDecodeError, ValidationError, ValueError) as exc:
                last_error = exc
                logger.warning(
                    "Structured output validation failed on attempt %s: %s",
                    attempt + 1,
                    type(exc).__name__,
                )
                prompt_to_send = (
                    f"{user_prompt}\n\n"
                    "IMPORTANT CORRECTION: Your previous response did not match the required JSON schema. "
                    f"Validation issue: {exc}. Return ONLY valid JSON matching the exact schema."
                )

        raise AIClientError(
            "ERR-08",
            f"AI returned invalid structured JSON after {self.config.max_retries + 1} attempts: {last_error}",
        )

    def _invoke_model(
        self,
        client: Any,
        system_instruction: str,
        user_prompt: str,
        schema: Type[T],
        temperature: float,
    ) -> str:
        """Execute SDK call and translate transport/API errors into ERR codes."""
        try:
            from google.genai import types

            gen_config = types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=temperature,
                response_mime_type="application/json",
                response_schema=schema,
            )
            response = client.models.generate_content(
                model=self.config.gemini_model,
                contents=user_prompt,
                config=gen_config,
            )
            text = getattr(response, "text", None)
            if not text:
                raise AIClientError("ERR-09", "AI response was empty or missing required fields.")
            return text
        except AIClientError:
            raise
        except TimeoutError as exc:
            raise AIClientError(
                "ERR-07",
                f"AI request timed out after {self.config.request_timeout_seconds} seconds.",
            ) from exc
        except Exception as exc:
            raise self._classify_exception(exc) from exc

    @staticmethod
    def _clean_json_text(raw_text: str) -> str:
        stripped = raw_text.strip()
        return _CODE_FENCE_RE.sub("", stripped).strip()

    @staticmethod
    def _classify_exception(exc: Exception) -> AIClientError:
        msg = str(exc).lower()
        name = type(exc).__name__.lower()

        if "timeout" in msg or "timed out" in msg or "timeout" in name:
            return AIClientError("ERR-07", "AI request timed out. Please retry.")
        if "401" in msg or "403" in msg or "api key" in msg or "permission" in msg or "unauthenticated" in msg:
            return AIClientError(
                "ERR-04",
                "Authentication failed: check that GEMINI_API_KEY is valid and active.",
            )
        if "429" in msg or "quota" in msg or "rate limit" in msg or "resource_exhausted" in msg:
            return AIClientError(
                "ERR-05",
                "API quota or rate limit exceeded. Wait briefly and retry; your inputs are preserved.",
            )
        if (
            "connect" in msg
            or "network" in msg
            or "dns" in msg
            or "socket" in msg
            or "unreachable" in msg
        ):
            return AIClientError(
                "ERR-06",
                "Network error reaching Gemini API. Check connectivity and retry.",
            )
        return AIClientError("ERR-06", f"AI request failed: {exc}")

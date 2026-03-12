from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from openai import OpenAI
from pydantic import BaseModel


logger = logging.getLogger(__name__)


@dataclass
class LLMResult:
    output: str | BaseModel
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None


def _usage_value(usage: Any, *keys: str) -> int | None:
    for key in keys:
        if usage is None:
            return None
        value = usage.get(key) if isinstance(usage, dict) else getattr(usage, key, None)
        if value is not None:
            return int(value)
    return None


def _message_content_to_text(content: Any) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for chunk in content:
            chunk_text = chunk.get("text", "") if isinstance(chunk, dict) else getattr(chunk, "text", "")
            chunk_text = str(chunk_text).strip()
            if chunk_text:
                parts.append(chunk_text)
        return "\n".join(parts).strip()
    return str(content).strip()


def resolve_provider_client(*, provider: str, client: Any | None = None) -> Any | None:
    if provider == "openai":
        if isinstance(client, str):
            return OpenAI(api_key=client)
        return client
    if provider == "gemini":
        if isinstance(client, str):
            try:
                from google import genai
            except ImportError as exc:
                raise RuntimeError(
                    "Gemini provider requires `google-genai`."
                ) from exc
            return genai.Client(api_key=client)
        return client
    if provider == "mistral":
        if isinstance(client, str):
            try:
                from mistralai import Mistral
            except ImportError as exc:
                raise RuntimeError(
                    "Mistral provider requires `mistralai`."
                ) from exc
            return Mistral(api_key=client)
        return client
    return client


class LLM:
    def __init__(
        self,
        *,
        provider: str = "openai",
        model: str = "gpt-4.1-mini",
        client: Any | None = None,
        temperature: float | None = 0.1,
        top_p: float | None = None,
        structured_output: type[BaseModel] | None = None,
        system_prompt: str | None = None,
    ) -> None:
        self.provider = provider
        self.model = model
        self.temperature = temperature
        self.top_p = top_p
        self.structured_output = structured_output
        self.system_prompt = system_prompt
        self.client = resolve_provider_client(provider=provider, client=client)

    def call(self, prompt: str) -> LLMResult:
        if self.client is None:
            raise RuntimeError("No client configured.")

        handlers = {
            "openai": self._call_openai,
            "gemini": self._call_gemini,
            "mistral": self._call_mistral,
        }
        try:
            handler = handlers[self.provider]
        except KeyError as exc:
            raise NotImplementedError(f"Provider '{self.provider}' is not implemented yet.") from exc

        try:
            logger.debug("Calling LLM provider=%s model=%s", self.provider, self.model)
            return handler(prompt)
        except Exception as exc:
            logger.exception("LLM call failed provider=%s model=%s", self.provider, self.model)
            raise RuntimeError(
                f"LLM call failed for provider='{self.provider}' model='{self.model}': {exc}"
            ) from exc

    def _call_openai(self, prompt: str) -> LLMResult:
        kwargs: dict[str, Any] = {"model": self.model, "input": prompt}
        if self.temperature is not None:
            kwargs["temperature"] = self.temperature
        if self.top_p is not None:
            kwargs["top_p"] = self.top_p
        if self.system_prompt:
            kwargs["instructions"] = self.system_prompt

        if self.structured_output is not None:
            response = self.client.responses.parse(**kwargs, text_format=self.structured_output)
            output_text = (response.output_text or "").strip()
            if output_text:
                output = self.structured_output.model_validate_json(output_text)
            else:
                parsed = response.output_parsed
                if parsed is None:
                    raise RuntimeError("Model returned no structured output.")
                output = self.structured_output.model_validate(parsed.model_dump())
        else:
            response = self.client.responses.create(**kwargs)
            output_text = (response.output_text or "").strip()
            if not output_text:
                raise RuntimeError("Model returned empty output.")
            output = output_text

        usage = getattr(response, "usage", None)
        return LLMResult(
            output=output,
            input_tokens=_usage_value(usage, "input_tokens", "prompt_tokens"),
            output_tokens=_usage_value(usage, "output_tokens", "completion_tokens"),
            total_tokens=_usage_value(usage, "total_tokens"),
        )

    def _call_gemini(self, prompt: str) -> LLMResult:
        config: dict[str, Any] = {}
        if self.temperature is not None:
            config["temperature"] = self.temperature
        if self.top_p is not None:
            config["top_p"] = self.top_p
        if self.system_prompt:
            config["system_instruction"] = self.system_prompt
        if self.structured_output is not None:
            config["response_mime_type"] = "application/json"
            config["response_json_schema"] = self.structured_output.model_json_schema()

        kwargs: dict[str, Any] = {"model": self.model, "contents": prompt}
        if config:
            kwargs["config"] = config
        response = self.client.models.generate_content(**kwargs)
        text = (getattr(response, "text", "") or "").strip()
        if not text:
            raise RuntimeError("Model returned empty output.")

        if self.structured_output is not None:
            output: str | BaseModel = self.structured_output.model_validate_json(text)
        else:
            output = text

        usage = getattr(response, "usage_metadata", None) or getattr(response, "usageMetadata", None)
        return LLMResult(
            output=output,
            input_tokens=_usage_value(usage, "prompt_token_count", "promptTokenCount"),
            output_tokens=_usage_value(usage, "candidates_token_count", "candidatesTokenCount"),
            total_tokens=_usage_value(usage, "total_token_count", "totalTokenCount"),
        )

    def _call_mistral(self, prompt: str) -> LLMResult:
        messages: list[dict[str, str]] = [{"role": "user", "content": prompt}]
        if self.system_prompt:
            messages.insert(0, {"role": "system", "content": self.system_prompt})
        kwargs: dict[str, Any] = {"model": self.model, "messages": messages}
        if self.temperature is not None:
            kwargs["temperature"] = self.temperature
        if self.top_p is not None:
            kwargs["top_p"] = self.top_p

        if self.structured_output is not None:
            response = self.client.chat.parse(**kwargs, response_format=self.structured_output)
            parsed = response.choices[0].message.parsed
            if parsed is None:
                raise RuntimeError("Model returned no structured output.")
            output: str | BaseModel = parsed
        else:
            response = self.client.chat.complete(**kwargs)
            content = response.choices[0].message.content
            text = _message_content_to_text(content)
            if not text:
                raise RuntimeError("Model returned empty output.")
            output = text

        usage = getattr(response, "usage", None)
        return LLMResult(
            output=output,
            input_tokens=_usage_value(usage, "prompt_tokens", "input_tokens"),
            output_tokens=_usage_value(usage, "completion_tokens", "output_tokens"),
            total_tokens=_usage_value(usage, "total_tokens"),
        )

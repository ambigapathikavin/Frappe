"""Multi-provider LLM adapter layer (Gemini, OpenAI-compatible, Ollama).

Kept intentionally free of Frappe imports so providers can be unit tested
directly and reused across background jobs, API endpoints, and future modules.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

import requests


class ProviderError(RuntimeError):
	"""Raised when an AI provider request fails or is misconfigured."""


@dataclass
class ProviderConfig:
	provider_type: str  # "Gemini" | "OpenAI Compatible" | "Ollama"
	model_name: str
	api_key: str | None = None
	base_url: str | None = None
	temperature: float = 0.7
	max_tokens: int = 2048
	timeout: int = 60


@dataclass
class AIResponse:
	content: str
	provider: str
	model: str
	tokens_used: int = 0
	raw: dict[str, Any] = field(default_factory=dict)


class BaseAIProvider(ABC):
	def __init__(self, config: ProviderConfig):
		self.config = config

	@abstractmethod
	def chat(
		self,
		messages: list[dict[str, str]],
		system_prompt: str | None = None,
	) -> AIResponse:
		"""Send a chat completion request and return a normalized AIResponse."""


class GeminiProvider(BaseAIProvider):
	DEFAULT_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"

	def chat(
		self,
		messages: list[dict[str, str]],
		system_prompt: str | None = None,
	) -> AIResponse:
		if not self.config.api_key:
			raise ProviderError("Gemini API key is missing in AI Provider Profile.")

		base_url = (self.config.base_url or self.DEFAULT_BASE_URL).rstrip("/")
		model = self.config.model_name.strip()
		url = f"{base_url}/models/{model}:generateContent"

		contents: list[dict[str, Any]] = []
		for msg in messages:
			role = msg.get("role", "user")
			text = msg.get("content", "")
			if not text or role == "system":
				continue
			gemini_role = "model" if role == "assistant" else "user"
			contents.append({"role": gemini_role, "parts": [{"text": text}]})

		payload: dict[str, Any] = {
			"contents": contents,
			"generationConfig": {
				"temperature": float(self.config.temperature),
				"maxOutputTokens": int(self.config.max_tokens),
			},
		}
		if system_prompt:
			payload["systemInstruction"] = {"parts": [{"text": system_prompt}]}

		response = requests.post(
			url,
			headers={
				"Content-Type": "application/json",
				"x-goog-api-key": self.config.api_key,
			},
			json=payload,
			timeout=self.config.timeout,
		)
		if response.status_code >= 400:
			raise ProviderError(f"Gemini request failed ({response.status_code}): {response.text[:400]}")

		data = response.json()
		candidates = data.get("candidates") or []
		if not candidates:
			raise ProviderError("Gemini returned no candidates.")

		parts = (candidates[0].get("content") or {}).get("parts") or []
		text = "\n".join(p.get("text", "") for p in parts if p.get("text")).strip()
		usage = data.get("usageMetadata") or {}
		tokens = int(usage.get("totalTokenCount") or 0)

		return AIResponse(
			content=text,
			provider="Gemini",
			model=model,
			tokens_used=tokens,
			raw=data,
		)


class OpenAICompatibleProvider(BaseAIProvider):
	"""Works with OpenAI, Groq, Together, OpenRouter, LM Studio, vLLM, etc."""

	DEFAULT_BASE_URL = "https://api.openai.com/v1"

	def chat(
		self,
		messages: list[dict[str, str]],
		system_prompt: str | None = None,
	) -> AIResponse:
		base_url = (self.config.base_url or self.DEFAULT_BASE_URL).rstrip("/")
		url = f"{base_url}/chat/completions"

		api_messages: list[dict[str, str]] = []
		if system_prompt:
			api_messages.append({"role": "system", "content": system_prompt})
		for msg in messages:
			role = msg.get("role", "user")
			content = msg.get("content", "")
			if not content:
				continue
			if role not in ("system", "user", "assistant"):
				role = "user"
			api_messages.append({"role": role, "content": content})

		headers = {"Content-Type": "application/json"}
		if self.config.api_key:
			headers["Authorization"] = f"Bearer {self.config.api_key}"

		payload = {
			"model": self.config.model_name.strip(),
			"messages": api_messages,
			"temperature": float(self.config.temperature),
			"max_tokens": int(self.config.max_tokens),
		}

		response = requests.post(
			url,
			headers=headers,
			json=payload,
			timeout=self.config.timeout,
		)
		if response.status_code >= 400:
			raise ProviderError(
				f"OpenAI-compatible request failed ({response.status_code}): {response.text[:400]}"
			)

		data = response.json()
		choices = data.get("choices") or []
		if not choices:
			raise ProviderError("Provider returned no completion choices.")

		content = ((choices[0].get("message") or {}).get("content") or "").strip()
		usage = data.get("usage") or {}
		tokens = int(usage.get("total_tokens") or 0)

		return AIResponse(
			content=content,
			provider="OpenAI Compatible",
			model=self.config.model_name.strip(),
			tokens_used=tokens,
			raw=data,
		)


class OllamaProvider(BaseAIProvider):
	DEFAULT_BASE_URL = "http://localhost:11434"

	def chat(
		self,
		messages: list[dict[str, str]],
		system_prompt: str | None = None,
	) -> AIResponse:
		base_url = (self.config.base_url or self.DEFAULT_BASE_URL).rstrip("/")
		url = f"{base_url}/api/chat"

		api_messages: list[dict[str, str]] = []
		if system_prompt:
			api_messages.append({"role": "system", "content": system_prompt})
		for msg in messages:
			content = msg.get("content", "")
			if not content:
				continue
			api_messages.append({"role": msg.get("role", "user"), "content": content})

		payload = {
			"model": self.config.model_name.strip(),
			"messages": api_messages,
			"stream": False,
			"options": {
				"temperature": float(self.config.temperature),
				"num_predict": int(self.config.max_tokens),
			},
		}

		response = requests.post(url, json=payload, timeout=self.config.timeout)
		if response.status_code >= 400:
			raise ProviderError(f"Ollama request failed ({response.status_code}): {response.text[:400]}")

		data = response.json()
		content = ((data.get("message") or {}).get("content") or "").strip()
		tokens = int(data.get("prompt_eval_count") or 0) + int(data.get("eval_count") or 0)

		return AIResponse(
			content=content,
			provider="Ollama",
			model=self.config.model_name.strip(),
			tokens_used=tokens,
			raw=data,
		)


def get_provider(config: ProviderConfig) -> BaseAIProvider:
	provider_type = (config.provider_type or "").strip()
	if provider_type == "Gemini":
		return GeminiProvider(config)
	if provider_type in ("OpenAI Compatible", "OpenAI"):
		return OpenAICompatibleProvider(config)
	if provider_type == "Ollama":
		return OllamaProvider(config)
	raise ProviderError(f"Unsupported AI provider type: {provider_type!r}")

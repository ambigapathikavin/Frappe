import sys
import types
import unittest
from unittest.mock import MagicMock, patch

# Allow running tests without requests installed in a bare Python environment
if "requests" not in sys.modules:
	requests_stub = types.ModuleType("requests")
	requests_stub.post = MagicMock()
	sys.modules["requests"] = requests_stub

from personal_ai.ai.providers import (
	GeminiProvider,
	OllamaProvider,
	OpenAICompatibleProvider,
	ProviderConfig,
	ProviderError,
	get_provider,
)


def _mock_response(status_code: int, json_data: dict, text: str = ""):
	resp = MagicMock()
	resp.status_code = status_code
	resp.json.return_value = json_data
	resp.text = text
	return resp


class TestProviders(unittest.TestCase):
	def test_factory_returns_expected_classes(self):
		self.assertIsInstance(
			get_provider(ProviderConfig(provider_type="Gemini", model_name="gemini-2.5-flash", api_key="k")),
			GeminiProvider,
		)
		self.assertIsInstance(
			get_provider(
				ProviderConfig(provider_type="OpenAI Compatible", model_name="gpt-4o-mini", api_key="k")
			),
			OpenAICompatibleProvider,
		)
		self.assertIsInstance(
			get_provider(ProviderConfig(provider_type="Ollama", model_name="llama3.1")),
			OllamaProvider,
		)
		with self.assertRaises(ProviderError):
			get_provider(ProviderConfig(provider_type="Unknown", model_name="m"))

	@patch("personal_ai.ai.providers.requests.post")
	def test_gemini_chat(self, mock_post):
		mock_post.return_value = _mock_response(
			200,
			{
				"candidates": [{"content": {"parts": [{"text": "Hello from Gemini!"}]}}],
				"usageMetadata": {"totalTokenCount": 42},
			},
		)
		provider = GeminiProvider(
			ProviderConfig(provider_type="Gemini", model_name="gemini-2.5-flash", api_key="test-key")
		)
		reply = provider.chat(
			messages=[{"role": "user", "content": "Hi"}],
			system_prompt="Be brief.",
		)
		self.assertEqual(reply.content, "Hello from Gemini!")
		self.assertEqual(reply.provider, "Gemini")
		self.assertEqual(reply.tokens_used, 42)
		_, kwargs = mock_post.call_args
		self.assertEqual(kwargs["headers"]["x-goog-api-key"], "test-key")
		self.assertIn("systemInstruction", kwargs["json"])

	def test_gemini_requires_api_key(self):
		provider = GeminiProvider(ProviderConfig(provider_type="Gemini", model_name="gemini-2.5-flash"))
		with self.assertRaises(ProviderError):
			provider.chat(messages=[{"role": "user", "content": "Hi"}])

	@patch("personal_ai.ai.providers.requests.post")
	def test_openai_compatible_chat(self, mock_post):
		mock_post.return_value = _mock_response(
			200,
			{
				"choices": [{"message": {"content": "Hello from OpenAI!"}}],
				"usage": {"total_tokens": 19},
			},
		)
		provider = OpenAICompatibleProvider(
			ProviderConfig(
				provider_type="OpenAI Compatible",
				model_name="gpt-4o-mini",
				api_key="sk-test",
				base_url="https://example.local/v1/",
			)
		)
		reply = provider.chat(
			messages=[{"role": "user", "content": "Hi"}],
			system_prompt="System note",
		)
		self.assertEqual(reply.content, "Hello from OpenAI!")
		self.assertEqual(reply.tokens_used, 19)
		args, kwargs = mock_post.call_args
		self.assertEqual(args[0], "https://example.local/v1/chat/completions")
		self.assertEqual(kwargs["json"]["messages"][0]["role"], "system")

	@patch("personal_ai.ai.providers.requests.post")
	def test_ollama_chat(self, mock_post):
		mock_post.return_value = _mock_response(
			200,
			{
				"message": {"content": "Hello from Ollama!"},
				"prompt_eval_count": 10,
				"eval_count": 5,
			},
		)
		provider = OllamaProvider(ProviderConfig(provider_type="Ollama", model_name="llama3.1"))
		reply = provider.chat(messages=[{"role": "user", "content": "Hi"}])
		self.assertEqual(reply.content, "Hello from Ollama!")
		self.assertEqual(reply.tokens_used, 15)


if __name__ == "__main__":
	unittest.main()

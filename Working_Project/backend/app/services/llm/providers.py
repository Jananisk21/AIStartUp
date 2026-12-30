"""One small adapter per LLM provider. Each returns plain text or raises ProviderError."""
import os
import threading
from dataclasses import dataclass

import httpx

from ...config import LLM_MAX_TOKENS, LLM_TIMEOUT, LOCAL_LLM_ENABLED


class ProviderError(Exception):
    pass


@dataclass
class Provider:
    name: str
    label: str
    kind: str            # openai | gemini | anthropic | embedded
    model: str
    base_url: str = ""
    api_key: str = ""
    configured: bool = False
    note: str = ""
    transport = None     # tests inject an httpx.MockTransport here

    def _post(self, url, headers, body):
        try:
            with httpx.Client(timeout=LLM_TIMEOUT, transport=self.transport) as c:
                r = c.post(url, headers=headers, json=body)
        except httpx.HTTPError as e:
            raise ProviderError(f"{type(e).__name__}: could not reach {self.label}") from None
        if r.status_code >= 400:
            try:
                e = r.json().get("error", {})
                msg = e.get("message", "") if isinstance(e, dict) else str(e)
            except (ValueError, AttributeError):
                msg = ""
            raise ProviderError(f"HTTP {r.status_code}: {msg[:180]}")
        try:
            return r.json()
        except ValueError:
            raise ProviderError("The provider did not return JSON") from None

    def generate(self, system: str, messages: list[dict], schema: dict | None = None, max_tokens: int = LLM_MAX_TOKENS) -> str:
        try:
            text = getattr(self, "_" + self.kind)(system, messages, schema, max_tokens)
        except (KeyError, IndexError, TypeError):
            raise ProviderError("Unexpected response format") from None
        if not (text or "").strip():
            raise ProviderError("Empty response")
        return text.strip()

    def _openai(self, system, messages, schema, max_tokens):
        body = {"model": self.model, "messages": [{"role": "system", "content": system}] + messages}
        # api.openai.com expects max_completion_tokens, compatible servers expect max_tokens
        body["max_completion_tokens" if self.name == "openai" else "max_tokens"] = max_tokens
        if schema:
            body["response_format"] = {"type": "json_object"}
            if self.name in {"ollama"}:
                body["response_format"] = {"type": "json_object", "schema": schema}
        head = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        return self._post(f"{self.base_url}/chat/completions", head, body)["choices"][0]["message"]["content"]

    def _gemini(self, system, messages, schema, max_tokens):
        body = {"system_instruction": {"parts": [{"text": system}]},
                "contents": [{"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]} for m in messages],
                "generationConfig": {"maxOutputTokens": max_tokens * 3} | ({"responseMimeType": "application/json"} if schema else {})}
        d = self._post(f"{self.base_url}/models/{self.model}:generateContent", {"x-goog-api-key": self.api_key}, body)
        return "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"])

    def _anthropic(self, system, messages, schema, max_tokens):
        body = {"model": self.model, "max_tokens": max_tokens, "system": system, "messages": messages}
        d = self._post(f"{self.base_url}/messages", {"x-api-key": self.api_key, "anthropic-version": "2023-06-01"}, body)
        return "".join(p.get("text", "") for p in d["content"] if p.get("type") == "text")

    def _embedded(self, system, messages, schema, max_tokens):
        return _embedded_generate(system, messages, schema, min(max_tokens, 320))


_llm, _lock = None, threading.Lock()


def _gguf_path():
    p = os.getenv("LOCAL_LLM_PATH")
    if p:
        return p
    from importlib.util import find_spec
    s = find_spec("llm_smollm2")  # PyPI package that ships the SmolLM2-135M-Instruct weights
    if not s or not s.submodule_search_locations:
        raise ProviderError("Install requirements-local-llm.txt or set LOCAL_LLM_PATH")
    from pathlib import Path
    return str(next(Path(s.submodule_search_locations[0]).glob("*.gguf")))


def _embedded_generate(system, messages, schema, max_tokens):
    global _llm
    with _lock:  # llama.cpp contexts are not thread safe
        if _llm is None:
            try:
                from llama_cpp import Llama
                _llm = Llama(_gguf_path(), n_ctx=4096, verbose=False, seed=42)
            except ImportError:
                raise ProviderError("llama-cpp-python is not installed") from None
        fmt = {"type": "json_object", "schema": schema} if schema else None
        try:
            r = _llm.create_chat_completion([{"role": "system", "content": system}] + messages, max_tokens=max_tokens,
                                            temperature=0.2, repeat_penalty=1.15, response_format=fmt)
        except (ValueError, RuntimeError) as e:
            raise ProviderError(str(e)[:180]) from None
        return r["choices"][0]["message"]["content"]


def build() -> dict[str, Provider]:
    e = os.getenv
    ps = [
        Provider("openai", "OpenAI", "openai", e("OPENAI_MODEL", "gpt-6.1-terra"), e("OPENAI_BASE_URL", "https://api.openai.com/v1"), e("OPENAI_API_KEY", "")),
        Provider("gemini", "Google Gemini", "gemini", e("GEMINI_MODEL", "gemini-3.7-flash"), e("GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta"), e("GEMINI_API_KEY", "")),
        Provider("anthropic", "Anthropic Claude", "anthropic", e("ANTHROPIC_MODEL", "claude-haiku-5-5"), e("ANTHROPIC_BASE_URL", "https://api.anthropic.com/v1"), e("ANTHROPIC_API_KEY", "")),
        Provider("groq", "Groq", "openai", e("GROQ_MODEL", "openai/gpt-oss-120b"), e("GROQ_BASE_URL", "https://api.groq.com/openai/v1"), e("GROQ_API_KEY", "")),
        Provider("ollama", "Ollama / local server", "openai", e("OLLAMA_MODEL", "llama3.2"), e("OLLAMA_BASE_URL", "")),
        Provider("local", "Built-in small model", "embedded", "SmolLM2-135M-Instruct (Q4)"),
    ]
    for p in ps:
        if p.name == "ollama":
            p.configured, p.note = bool(p.base_url), "Set OLLAMA_BASE_URL, for example http://localhost:11434/v1"
        elif p.name == "local":
            p.configured, p.note = LOCAL_LLM_ENABLED, "Set LOCAL_LLM_ENABLED=true after installing requirements-local-llm.txt"
        else:
            p.configured, p.note = bool(p.api_key), f"Set {p.name.upper()}_API_KEY in backend/.env"
    return {p.name: p for p in ps}

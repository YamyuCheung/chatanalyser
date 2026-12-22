"""
Unified, zero-dependency LLM & Embedding Client.
Supports:
- OpenAI-compatible APIs (OpenAI, DeepSeek, OpenRouter, Groq, vLLM, LM Studio, SiliconFlow)
- Ollama native local API (/api/chat, /api/embed, /api/tags model discovery)
- Anthropic Claude (/v1/messages)
- Google Gemini (OpenAI-compat or native generateContent)
- Graceful offline fallback (extractive mode when no LLM is reachable)
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any, Dict, Generator, List, Optional

from .config import Settings, load_settings


class LLMError(RuntimeError):
    pass


class UnifiedLLMClient:
    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or load_settings()
        self._resolved_provider: Optional[str] = None

    def _http_json(
        self,
        url: str,
        payload: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[int] = None,
        retries: int = 2,
    ) -> Dict[str, Any]:
        hdrs = {"User-Agent": "ChatAnalyser/2.0"}
        if headers:
            hdrs.update(headers)
        data = None
        method = "GET"
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            hdrs["Content-Type"] = "application/json"
            method = "POST"

        last_err: Optional[Exception] = None
        for attempt in range(retries + 1):
            try:
                req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
                with urllib.request.urlopen(req, timeout=timeout or self.settings.llm_timeout_sec) as resp:
                    return json.loads(resp.read().decode("utf-8", "replace"))
            except urllib.error.HTTPError as e:
                body = e.read().decode("utf-8", "replace")[:300]
                if e.code in (429, 500, 502, 503, 504) and attempt < retries:
                    time.sleep(0.8 * (attempt + 1))
                    continue
                raise LLMError(f"HTTP {e.code} from {url}: {body}") from e
            except Exception as e:
                last_err = e
                if attempt < retries:
                    time.sleep(0.5 * (attempt + 1))
                    continue
        raise LLMError(f"Request to {url} failed: {last_err}")

    def ollama_is_reachable(self) -> bool:
        try:
            res = self._http_json(f"{self.settings.ollama_base_url}/api/tags", timeout=3, retries=0)
            return isinstance(res, dict) and "models" in res
        except Exception:
            return False

    def resolve_provider(self) -> str:
        """Resolve effective provider: openai | ollama | anthropic | gemini | extractive."""
        if self._resolved_provider is not None:
            return self._resolved_provider

        p = self.settings.llm_provider
        if p in ("extractive", "offline", "none"):
            self._resolved_provider = "extractive"
            return self._resolved_provider
        if p in ("openai", "deepseek", "openrouter", "vllm", "lmstudio"):
            self._resolved_provider = "openai" if self.settings.llm_api_key else "extractive"
            return self._resolved_provider
        if p == "anthropic":
            self._resolved_provider = "anthropic" if self.settings.llm_api_key else "extractive"
            return self._resolved_provider
        if p == "gemini":
            self._resolved_provider = "gemini" if self.settings.llm_api_key else "extractive"
            return self._resolved_provider
        if p == "ollama":
            self._resolved_provider = "ollama" if self.ollama_is_reachable() else "extractive"
            return self._resolved_provider

        # auto detection: cloud key first -> local Ollama -> offline extractive fallback
        if self.settings.llm_api_key:
            base_l = self.settings.llm_base_url.lower()
            if "anthropic.com" in base_l:
                self._resolved_provider = "anthropic"
            elif "generativelanguage.googleapis.com" in base_l and "/openai" not in base_l:
                self._resolved_provider = "gemini"
            else:
                self._resolved_provider = "openai"
            return self._resolved_provider

        if self.ollama_is_reachable():
            self._resolved_provider = "ollama"
            return self._resolved_provider

        self._resolved_provider = "extractive"
        return self._resolved_provider

    @property
    def is_llm_available(self) -> bool:
        return self.resolve_provider() != "extractive"

    def active_model_name(self) -> str:
        p = self.resolve_provider()
        if p == "extractive":
            return "extractive-local"
        if p == "ollama":
            return self.settings.llm_model or self.settings.ollama_chat_model
        if p == "anthropic":
            return self.settings.llm_model or "claude-sonnet-4-20250514"
        if p == "gemini":
            return self.settings.llm_model or "gemini-2.5-flash"
        return self.settings.llm_model or "gpt-4o-mini"

    def discover_models(self) -> List[str]:
        """Query live model catalog from Ollama or OpenAI-compatible provider (used by UI & Tech Radar)."""
        p = self.resolve_provider()
        if p == "ollama":
            try:
                res = self._http_json(f"{self.settings.ollama_base_url}/api/tags", timeout=5, retries=0)
                return [m["name"] for m in res.get("models", []) if isinstance(m, dict) and m.get("name")]
            except Exception:
                return []
        if p == "openai" and self.settings.llm_api_key:
            base = self.settings.llm_base_url or "https://api.openai.com/v1"
            try:
                res = self._http_json(
                    f"{base}/models",
                    headers={"Authorization": f"Bearer {self.settings.llm_api_key}"},
                    timeout=8,
                    retries=0,
                )
                return [m["id"] for m in res.get("data", []) if isinstance(m, dict) and m.get("id")][:50]
            except Exception:
                return []
        return []

    def generate(
        self,
        prompt: str,
        *,
        system_prompt: str = "",
        json_mode: bool = False,
        temperature: float = 0.2,
    ) -> str:
        p = self.resolve_provider()
        if p == "extractive":
            raise LLMError("No LLM provider configured (running in offline extractive mode).")

        if p == "ollama":
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            payload: Dict[str, Any] = {
                "model": self.active_model_name(),
                "messages": messages,
                "stream": False,
                "options": {"temperature": temperature},
            }
            if json_mode:
                payload["format"] = "json"
            res = self._http_json(f"{self.settings.ollama_base_url}/api/chat", payload=payload)
            return ((res.get("message") or {}).get("content") or "").strip()

        if p == "anthropic":
            base = self.settings.llm_base_url or "https://api.anthropic.com"
            payload = {
                "model": self.active_model_name(),
                "max_tokens": 4096,
                "temperature": temperature,
                "messages": [{"role": "user", "content": prompt}],
            }
            if system_prompt:
                payload["system"] = system_prompt
            res = self._http_json(
                f"{base}/v1/messages",
                payload=payload,
                headers={
                    "x-api-key": self.settings.llm_api_key,
                    "anthropic-version": "2023-06-01",
                },
            )
            blocks = res.get("content") or []
            return "".join(b.get("text", "") for b in blocks if isinstance(b, dict)).strip()

        if p == "gemini":
            model = self.active_model_name()
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={self.settings.llm_api_key}"
            payload = {
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": temperature},
            }
            if system_prompt:
                payload["systemInstruction"] = {"parts": [{"text": system_prompt}]}
            if json_mode:
                payload["generationConfig"]["responseMimeType"] = "application/json"
            res = self._http_json(url, payload=payload)
            cands = res.get("candidates") or []
            if not cands:
                raise LLMError("Empty Gemini response")
            parts = (cands[0].get("content") or {}).get("parts") or []
            return "".join(pt.get("text", "") for pt in parts if isinstance(pt, dict)).strip()

        # OpenAI-compatible (OpenAI, DeepSeek, OpenRouter, vLLM, LM Studio, etc.)
        base = self.settings.llm_base_url or "https://api.openai.com/v1"
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        payload = {
            "model": self.active_model_name(),
            "messages": messages,
            "temperature": temperature,
            "stream": False,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        res = self._http_json(
            f"{base}/chat/completions",
            payload=payload,
            headers={"Authorization": f"Bearer {self.settings.llm_api_key}"},
        )
        choices = res.get("choices") or []
        if not choices:
            raise LLMError("Empty OpenAI-compatible choices")
        return ((choices[0].get("message") or {}).get("content") or "").strip()

    def generate_stream(
        self,
        prompt: str,
        *,
        system_prompt: str = "",
        temperature: float = 0.2,
    ) -> Generator[str, None, None]:
        """Stream cumulative text chunks (falls back to single-shot yield for non-SSE providers)."""
        p = self.resolve_provider()
        if p == "openai":
            base = self.settings.llm_base_url or "https://api.openai.com/v1"
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            payload = {
                "model": self.active_model_name(),
                "messages": messages,
                "temperature": temperature,
                "stream": True,
            }
            req = urllib.request.Request(
                f"{base}/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Authorization": f"Bearer {self.settings.llm_api_key}",
                    "Content-Type": "application/json",
                    "User-Agent": "ChatAnalyser/2.0",
                },
                method="POST",
            )
            full_text = ""
            with urllib.request.urlopen(req, timeout=self.settings.llm_timeout_sec) as resp:
                for raw_line in resp:
                    line = raw_line.decode("utf-8", "replace").strip()
                    if not line.startswith("data: "):
                        continue
                    chunk_raw = line[6:]
                    if chunk_raw == "[DONE]":
                        break
                    try:
                        obj = json.loads(chunk_raw)
                        delta = (obj["choices"][0].get("delta") or {}).get("content") or ""
                        if delta:
                            full_text += delta
                            yield full_text
                    except Exception:
                        continue
            if not full_text:
                yield ""
            return

        # Clean fallback for Ollama / Anthropic / Gemini
        yield self.generate(prompt, system_prompt=system_prompt, temperature=temperature)

    def embed(self, texts: List[str]) -> List[List[float]]:
        """Optional embedding API supporting Ollama /api/embed and OpenAI-compatible /embeddings."""
        if not texts:
            return []
        ep = self.settings.embed_provider
        if ep in ("none", "off", "disabled"):
            return []

        if ep == "ollama" or (ep == "auto" and self.ollama_is_reachable()):
            model = self.settings.embed_model or self.settings.ollama_embed_model
            try:
                res = self._http_json(
                    f"{self.settings.ollama_base_url}/api/embed",
                    payload={"model": model, "input": texts},
                    timeout=30,
                    retries=1,
                )
                if isinstance(res.get("embeddings"), list):
                    return res["embeddings"]
            except Exception:
                # Older Ollama versions use /api/embeddings one-by-one
                out = []
                for t in texts:
                    r = self._http_json(
                        f"{self.settings.ollama_base_url}/api/embeddings",
                        payload={"model": model, "prompt": t},
                        timeout=20,
                        retries=0,
                    )
                    out.append(r.get("embedding") or [])
                return out

        if ep == "openai" or (ep == "auto" and self.settings.llm_api_key and self.resolve_provider() == "openai"):
            base = self.settings.llm_base_url or "https://api.openai.com/v1"
            model = self.settings.embed_model or "text-embedding-3-small"
            res = self._http_json(
                f"{base}/embeddings",
                payload={"model": model, "input": texts},
                headers={"Authorization": f"Bearer {self.settings.llm_api_key}"},
                timeout=30,
                retries=1,
            )
            items = sorted(res.get("data") or [], key=lambda x: x.get("index", 0))
            return [it.get("embedding") or [] for it in items]

        return []

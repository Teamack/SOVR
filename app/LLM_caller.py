#!/usr/bin/env python3
"""
LLM Caller - Unified interface for Claude, GPT, Mistral, and Local LLMs
Fully dotenv-enabled hardened version for SOVR Model-3 cluster.
"""

import os
from typing import Optional

# ---------------------------------------------------------
# LOAD ENVIRONMENT (.env)
# ---------------------------------------------------------
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    # SOVR must never crash if python-dotenv is not installed
    pass

# Providers
from openai import OpenAI
import anthropic
import requests

try:
    from mistralai import Mistral
except ImportError:
    Mistral = None  # optional dependency


class LLMCaller:
    """Abstraction layer over multiple LLM providers used by SOVR."""

    def __init__(self, provider: str = 'gpt', api_key: str = None, mistral_agent_id: Optional[str] = None):
        self.provider = provider.lower()
        self.agent_id = mistral_agent_id

        # ---------------------------------------------------------
        # Claude (Anthropic)
        # ---------------------------------------------------------
        if self.provider == 'claude':
            self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
            if not self.api_key:
                raise ValueError("❌ ANTHROPIC_API_KEY missing or not loaded. Ensure .env contains ANTHROPIC_API_KEY=<key>")

        # ---------------------------------------------------------
        # GPT (OpenAI)
        # ---------------------------------------------------------
        elif self.provider == 'gpt':
            self.api_key = api_key or os.getenv("OPENAI_API_KEY") or os.getenv("OPENAI_KEY")
            if not self.api_key:
                raise ValueError("❌ OPENAI_API_KEY missing or not loaded. Ensure .env contains OPENAI_API_KEY=<key>")

        # ---------------------------------------------------------
        # MISTRAL
        # ---------------------------------------------------------
        elif self.provider == 'mistral':
            if Mistral is None:
                raise ValueError("❌ mistralai package not installed: pip install mistralai")

            self.api_key = api_key or os.getenv("MISTRAL_API_KEY")
            if not self.api_key:
                raise ValueError("❌ MISTRAL_API_KEY missing.")

            self.agent_id = self.agent_id or os.getenv("MISTRAL_AGENT_ID")
            if not self.agent_id:
                raise ValueError("❌ Mistral requires agent_id or MISTRAL_AGENT_ID.")

        # ---------------------------------------------------------
        # LOCAL OLLAMA
        # ---------------------------------------------------------
        elif self.provider == 'local':
            self.api_key = None  # local needs none

        # ---------------------------------------------------------
        else:
            raise ValueError(f"❌ Unknown provider: {provider}")

    # ---------------------------------------------------------
    # PUBLIC INTERFACE
    # ---------------------------------------------------------

    def generate_patches(self, prompt: str) -> str:
        if self.provider == 'claude':
            return self._call_claude(prompt)
        if self.provider == 'gpt':
            return self._call_gpt(prompt)
        if self.provider == 'mistral':
            return self._call_mistral(prompt)
        if self.provider == 'local':
            return self._call_local_llm(prompt)
        raise ValueError("Unknown provider")

    # ---------------------------------------------------------
    # CLAUDE IMPLEMENTATION
    # ---------------------------------------------------------

    def _call_claude(self, prompt: str) -> str:
        client = anthropic.Anthropic(api_key=self.api_key)

        response = client.messages.create(
            model="claude-3-5-sonnet-latest",
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}],
        )

        blocks = []
        for block in response.content:
            if hasattr(block, "text"):
                blocks.append(block.text)

        return "\n".join(blocks)

    # ---------------------------------------------------------
    # GPT IMPLEMENTATION (OpenAI)
    # ---------------------------------------------------------

    def _call_gpt(self, prompt: str) -> str:
        client = OpenAI(api_key=self.api_key)

        system_msg = (
            "You generate STRICT semantic patches for the patcher.py engine. "
            "Return ONLY patch blocks in the required format. No explanation."
        )

        response = client.chat.completions.create(
            model="gpt-4o",  # Fixed: was invalid "gpt-5.1"
            messages=[
                {"role": "system", "content": system_msg},
                {"role": "user", "content": prompt},
            ],
            temperature=0.1,
        )

        return response.choices[0].message.content.strip()

    # ---------------------------------------------------------
    # MISTRAL IMPLEMENTATION (AGENTS API)
    # ---------------------------------------------------------

    def _call_mistral(self, prompt: str) -> str:
        mistral = Mistral(api_key=self.api_key)

        res = mistral.agents.complete(
            agent_id=self.agent_id,
            messages=[{"role": "user", "content": prompt}],
            stream=False,
        )

        # Mistral returns different structures depending on version
        if hasattr(res, "output_text"):
            return res.output_text.strip()

        return str(res).strip()

    # ---------------------------------------------------------
    # LOCAL OLLAMA IMPLEMENTATION (Defense-Grade)
    # ---------------------------------------------------------

    # Preferred models in order of capability for code generation
    LOCAL_MODEL_PRIORITY = [
        "deepseek-coder:33b",    # Best for complex code
        "codellama:34b",          # Strong code generation
        "deepseek-coder:6.7b",   # Good balance
        "codellama:13b",          # Solid performer
        "codellama:7b",           # Lightweight
        "codellama",              # Default tag
        "llama3.1:8b",           # General purpose fallback
        "mistral:7b",            # Alternative fallback
    ]

    def _get_available_ollama_models(self) -> list:
        """Query Ollama for available models. Air-gap safe."""
        try:
            r = requests.get("http://localhost:11434/api/tags", timeout=5)
            if r.status_code == 200:
                data = r.json()
                return [m.get("name", "") for m in data.get("models", [])]
        except Exception:
            pass
        return []

    def _select_best_local_model(self) -> str:
        """Select the best available local model for code generation."""
        available = self._get_available_ollama_models()
        if not available:
            return "codellama"  # Default, will fail gracefully if not present

        # Check priority list
        for preferred in self.LOCAL_MODEL_PRIORITY:
            for available_model in available:
                # Match base name (ignore version tags)
                if preferred.split(":")[0] in available_model:
                    return available_model

        # Return first available as last resort
        return available[0] if available else "codellama"

    def _check_ollama_health(self) -> dict:
        """Check Ollama service health. Returns status dict."""
        status = {
            "online": False,
            "models": [],
            "version": None,
            "error": None
        }
        try:
            # Check version endpoint
            r = requests.get("http://localhost:11434/api/version", timeout=3)
            if r.status_code == 200:
                status["online"] = True
                status["version"] = r.json().get("version", "unknown")

            # Get models
            status["models"] = self._get_available_ollama_models()
        except requests.exceptions.ConnectionError:
            status["error"] = "Ollama not running. Start with: ollama serve"
        except Exception as e:
            status["error"] = str(e)

        return status

    def _call_local_llm(self, prompt: str) -> str:
        """
        Call local Ollama LLM. Defense-grade implementation:
        - Auto-selects best available model
        - Health checks before call
        - Extended timeout for air-gapped environments
        - Graceful degradation with informative errors
        """
        # Health check
        health = self._check_ollama_health()
        if not health["online"]:
            error_msg = health.get("error", "Ollama service unavailable")
            return f"❌ Local LLM offline: {error_msg}\n\nTo start Ollama:\n  1. Install: https://ollama.ai\n  2. Run: ollama serve\n  3. Pull model: ollama pull codellama"

        # Select best model
        model = self._select_best_local_model()

        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "num_ctx": 8192,      # Extended context for code
                "temperature": 0.1,    # Low temp for deterministic output
                "top_p": 0.9,
            }
        }

        try:
            # Extended timeout for complex code generation
            r = requests.post(
                "http://localhost:11434/api/generate",
                json=payload,
                timeout=300  # 5 min for large generations
            )

            if r.status_code != 200:
                return f"❌ Ollama error ({r.status_code}): {r.text[:200]}"

            response = r.json().get("response", "").strip()

            if not response:
                return "❌ Empty response from local LLM. Try a different model."

            return response

        except requests.exceptions.Timeout:
            return f"❌ Local LLM timeout (model: {model}). Consider a smaller model or simpler prompt."
        except Exception as e:
            return f"❌ Local LLM error: {e}"


# ---------------------------------------------------------
# LLM SESSION WRAPPER (Used by ForgeAgent)
# ---------------------------------------------------------

class LLMSession:
    """
    Higher-level LLM interface used by ForgeAgent and other SOVR components.

    Provides a unified complete() method that handles system/user message separation
    and provider selection via environment variables.
    """

    def __init__(self, provider: str = None, api_key: str = None):
        """
        Initialize LLM session.

        Args:
            provider: LLM provider ('claude', 'gpt', 'mistral', 'local').
                     If None, auto-detects from available API keys.
            api_key: Optional explicit API key (otherwise uses env vars).
        """
        self.provider = provider or self._detect_provider()
        self._caller = None
        self._api_key = api_key

    def _detect_provider(self) -> str:
        """Auto-detect available LLM provider from environment."""
        import os

        # Prefer Claude, then GPT, then Mistral, then local
        if os.getenv("ANTHROPIC_API_KEY"):
            return "claude"
        if os.getenv("OPENAI_API_KEY") or os.getenv("OPENAI_KEY"):
            return "gpt"
        if os.getenv("MISTRAL_API_KEY"):
            return "mistral"
        return "local"

    def _get_caller(self) -> LLMCaller:
        """Lazy initialization of LLMCaller."""
        if self._caller is None:
            self._caller = LLMCaller(provider=self.provider, api_key=self._api_key)
        return self._caller

    def complete(
        self,
        system_message: str = "",
        user_message: str = "",
        temperature: float = 0.1,
    ) -> str:
        """
        Generate a completion with system and user messages.

        Args:
            system_message: System prompt/instructions
            user_message: User query/task
            temperature: Generation temperature (currently ignored by underlying caller)

        Returns:
            Generated response text
        """
        # Combine system and user messages for the underlying caller
        full_prompt = ""
        if system_message:
            full_prompt += f"[SYSTEM]\n{system_message}\n\n"
        if user_message:
            full_prompt += f"[USER]\n{user_message}"

        if not full_prompt.strip():
            return ""

        caller = self._get_caller()
        return caller.generate_patches(full_prompt.strip())

    def generate(self, prompt: str) -> str:
        """Simple generation without system/user separation."""
        caller = self._get_caller()
        return caller.generate_patches(prompt)


# ---------------------------------------------------------
# MANUAL TEST BLOCK
# ---------------------------------------------------------

if __name__ == "__main__":
    import sys

    provider = sys.argv[1] if len(sys.argv) > 1 else "gpt"
    caller = LLMCaller(provider=provider)

    prompt = "Generate a patch that adds try/except to: def x(a,b): return a/b"
    print(caller.generate_patches(prompt))

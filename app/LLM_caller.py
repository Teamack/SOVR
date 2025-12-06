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
            model="gpt-5.1",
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
    # LOCAL OLLAMA IMPLEMENTATION
    # ---------------------------------------------------------

    def _call_local_llm(self, prompt: str) -> str:
        payload = {
            "model": "codellama",
            "prompt": prompt,
            "stream": False,
        }

        try:
            r = requests.post("http://localhost:11434/api/generate", json=payload, timeout=60)
            return r.json().get("response", "").strip()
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

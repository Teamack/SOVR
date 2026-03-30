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
# LLMSession – alias expected by forge_agent
# Wraps LLMCaller with a clean complete() interface and
# auto-detects the provider from the LLM_PROVIDER env var.
# ---------------------------------------------------------

class LLMSession(LLMCaller):
    """
    Drop-in session wrapper used by ForgeAgent.

    Usage:
        session = LLMSession()
        result  = session.complete(system_message="...", user_message="...")

    Provider priority:
        1. LLM_PROVIDER env var  (claude | gpt | mistral | local)
        2. Falls back to 'claude' if ANTHROPIC_API_KEY is set
        3. Falls back to 'gpt'   otherwise
    """

    def __init__(self, provider: str = None, **kwargs):
        if provider is None:
            provider = os.getenv("LLM_PROVIDER")
        if provider is None:
            # Auto-detect based on available keys
            if os.getenv("ANTHROPIC_API_KEY"):
                provider = "claude"
            else:
                provider = "gpt"
        super().__init__(provider=provider, **kwargs)

    def complete(self, system_message: str = "", user_message: str = "") -> str:
        """
        Unified completion interface.
        Concatenates system + user message and delegates to generate_patches().
        """
        parts = [p for p in (system_message, user_message) if p]
        combined = "\n\n".join(parts)
        return self.generate_patches(combined)


# ---------------------------------------------------------
# MANUAL TEST BLOCK
# ---------------------------------------------------------

if __name__ == "__main__":
    import sys

    provider = sys.argv[1] if len(sys.argv) > 1 else "gpt"
    caller = LLMCaller(provider=provider)

    prompt = "Generate a patch that adds try/except to: def x(a,b): return a/b"
    print(caller.generate_patches(prompt))

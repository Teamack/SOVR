# NOTE: This module is used by dev_agent_coordinator as the ForgeAgent implementation.
# It wraps LLM calls and patch application for the current project.

#!/usr/bin/env python3
"""
FORGE AGENT – Class-based version for dev_agent_coordinator imports.
"""

import subprocess
import os
from pathlib import Path
from openai import OpenAI

MODEL = "gpt-5.1"

class ForgeAgent:
    """
    Class wrapper around the original Forge Agent functionality.
    Allows dev_agent_coordinator to import and call it cleanly.
    """

    def __init__(self, project_root: str = "."):
        self.root = Path(project_root).resolve()
        self.patcher = self.root / "patcher.py"
        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    # -----------------------------------------------------
    # INTERNAL HELPERS
    # -----------------------------------------------------

    def _git_diff(self) -> str:
        result = subprocess.run(
            ["git", "diff"],
            capture_output=True,
            text=True,
            cwd=str(self.root)
        )
        return result.stdout.strip()

    def _call_llm(self, prompt: str, diff: str) -> str:
        system_msg = (
            "You generate STRICT semantic patches for the patcher.py engine.\n"
            "Return ONLY patch blocks in this exact format:\n\n"
            "#PATCH\n"
            "file: path/to/file.py\n"
            "type: replace|insert_before|insert_after|add_import|append|delete_block\n"
            "start: \"pattern\" (if needed)\n"
            "end: \"pattern\" (if needed)\n"
            "match: \"pattern\" (if needed)\n"
            "---\n"
            "<new code here>\n"
            "---\n"
            "#ENDPATCH\n\n"
            "No explanations."
        )

        user_msg = f"DIFF:\n{diff}\n\nTASK:\n{prompt}"

        r = self.client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": system_msg},
                {"role": "user", "content": user_msg}
            ],
            temperature=0.1,
            max_output_tokens=8000
        )

        return r.choices[0].message.content.strip()

    def _apply_patches(self, txt: str) -> bool:
        process = subprocess.Popen(
            ["python", str(self.patcher)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=str(self.root),
            text=True,
        )

        stdout, stderr = process.communicate(input=txt)
        print(stdout)

        if process.returncode != 0:
            print(stderr)
            return False

        return True

    # -----------------------------------------------------
    # PUBLIC API
    # -----------------------------------------------------

    def run_task(self, task: str):
        """Top-level entry used by dev_agent_coordinator."""
        diff = self._git_diff()
        patches = self._call_llm(task, diff)
        return self._apply_patches(patches)


# ---------------------------------------------------------
# CLI MODE SUPPORT
# ---------------------------------------------------------

def main():
    agent = ForgeAgent()
    task = input("Describe change: ")
    agent.run_task(task)

if __name__ == "__main__":
    main()

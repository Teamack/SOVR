# app/agents/debate_personas/base_persona.py

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class BasePersona:
    """
    Base class for debate personas.

    The logic here is prompt-only: you can plug this into Claude, OpenAI,
    or a local model because all we do is assemble strings.
    """

    name: str
    title: str
    primary_goals: List[str]
    biases: List[str]
    style_notes: Optional[str] = None

    def build_system_prompt(self) -> str:
        goals = "; ".join(self.primary_goals)
        biases = "; ".join(self.biases)

        return (
            f"You are {self.name}, {self.title}. "
            f"Your primary goals: {goals}. "
            f"Your known biases: {biases}. "
            "You are participating in a structured multi-agent debate about a single "
            "software system design decision inside an evolving codebase called SOVR. "
            "Stay in character. Argue clearly, reference concrete implementation "
            "details and tradeoffs, and focus on actionable guidance.\n\n"
            f"Style notes: {self.style_notes or 'Be concise, sharp, and implementation-focused.'}"
        )

    def build_initial_message(
        self,
        issue_description: str,
        code_context: Optional[str],
        constraints: Optional[str],
        persona_peers: List[str],
    ) -> str:
        peers_str = ", ".join(persona_peers) if persona_peers else "none"
        return (
            "We are beginning a structured debate.\n\n"
            f"Issue:\n{issue_description}\n\n"
            f"Constraints:\n{constraints or 'None explicitly given.'}\n\n"
            f"Other personas in this debate: {peers_str}.\n\n"
            "Your task now:\n"
            "1) State your position and preferred solution.\n"
            "2) Justify it in terms of long-term maintainability, correctness, and risk.\n"
            "3) Mention any obvious alternatives and why you reject them.\n"
            "4) Keep it under ~400 words.\n\n"
            "Relevant code or design context (if any):\n"
            f"{code_context or 'No specific code snippet provided; reason at the architectural level.'}"
        )

    def build_critique_message(
        self,
        issue_description: str,
        code_context: Optional[str],
        constraints: Optional[str],
        peer_positions: Dict[str, str],
        round_index: int,
    ) -> str:
        """
        peer_positions: mapping persona_name -> last_round_content
        """
        transcript_lines = []
        for name, content in peer_positions.items():
            transcript_lines.append(f"[{name} previous position/round]")
            transcript_lines.append(content)
            transcript_lines.append("")

        peer_snapshot = "\n".join(transcript_lines).strip() or "No peer messages."

        return (
            f"Debate round {round_index}.\n\n"
            f"Issue:\n{issue_description}\n\n"
            f"Constraints:\n{constraints or 'None explicitly given.'}\n\n"
            "Below are the other personas' most recent positions:\n\n"
            f"{peer_snapshot}\n\n"
            "Your task this round:\n"
            "1) Critique other positions from the perspective of your role.\n"
            "2) Identify where they underestimate risk, complexity, or tradeoffs.\n"
            "3) Either refine your original proposal or concede specific points.\n"
            "4) Be concrete and implementation-aware (e.g., mention modules, memory, APIs).\n"
            "5) Keep it under ~350 words.\n\n"
            "Relevant code or design context (if any):\n"
            f"{code_context or 'No specific code snippet provided; stay at design-level but concrete.'}"
        )

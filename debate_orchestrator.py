# app/sovr_core/debate_orchestrator.py

from __future__ import annotations

import uuid
import datetime as dt
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence

from app.debate_personas.base_persona import BasePersona


@dataclass
class DebateTurn:
    round_index: int
    persona_name: str
    content: str
    references: Dict[str, str] = field(default_factory=dict)


@dataclass
class DebateEpisode:
    episode_id: str
    created_at: str
    issue_id: str
    issue_description: str
    code_context: Optional[str]
    constraints: Optional[str]
    personas: List[str]
    rounds: int
    turns: List[DebateTurn]
    consensus_summary: Optional[str] = None
    dissent_summary: Optional[str] = None


# Signature for the LLM backend. You can adapt this to Claude, OpenAI, etc.
LLMBackend = Callable[[str, str], str]
# signature: llm_backend(system_prompt, user_prompt) -> assistant_reply


class DebateOrchestrator:
    """
    Orchestrates a structured multi-agent debate over a single issue.

    This object is intentionally dumb about *where* the model lives.
    You pass an LLM backend function and a list of personas.
    Maestro (or any higher-level agent) decides when to invoke this.
    """

    def __init__(
        self,
        llm_backend: LLMBackend,
        personas: Sequence[BasePersona],
        max_rounds: int = 3,
    ) -> None:
        if not personas:
            raise ValueError("DebateOrchestrator requires at least one persona.")

        self.llm_backend = llm_backend
        self.personas: List[BasePersona] = list(personas)
        self.max_rounds = max_rounds

    def run_debate(
        self,
        issue_description: str,
        code_context: Optional[str] = None,
        constraints: Optional[str] = None,
        issue_id: Optional[str] = None,
    ) -> DebateEpisode:
        """
        Run a multi-round debate and return a structured DebateEpisode.

        Maestro should usually call this and then:
        - log the DebateEpisode via ProjectMemory
        - optionally apply the consensus as a patch proposal
        """
        episode_id = str(uuid.uuid4())
        issue_id = issue_id or f"issue-{episode_id}"
        created_at = dt.datetime.utcnow().isoformat() + "Z"

        turns: List[DebateTurn] = []

        # Round 0 – initial proposals
        for persona in self.personas:
            sys_prompt = persona.build_system_prompt()
            user_prompt = persona.build_initial_message(
                issue_description=issue_description,
                code_context=code_context,
                constraints=constraints,
                persona_peers=[p.name for p in self.personas if p.name != persona.name],
            )
            reply = self.llm_backend(sys_prompt, user_prompt)

            turns.append(
                DebateTurn(
                    round_index=0,
                    persona_name=persona.name,
                    content=reply.strip(),
                )
            )

        # Rounds 1..N – cross-critique and refinement
        for round_index in range(1, self.max_rounds):
            # pass all previous turns into personas as “context”
            previous_round_turns = [t for t in turns if t.round_index == round_index - 1]

            # quick lookup: persona_name -> last_round_content
            prev_by_persona: Dict[str, str] = {
                t.persona_name: t.content for t in previous_round_turns
            }

            for persona in self.personas:
                sys_prompt = persona.build_system_prompt()
                user_prompt = persona.build_critique_message(
                    issue_description=issue_description,
                    code_context=code_context,
                    constraints=constraints,
                    peer_positions=prev_by_persona,
                    round_index=round_index,
                )
                reply = self.llm_backend(sys_prompt, user_prompt)

                turns.append(
                    DebateTurn(
                        round_index=round_index,
                        persona_name=persona.name,
                        content=reply.strip(),
                    )
                )

        consensus_summary, dissent_summary = self._summarize_debate(
            issue_description=issue_description,
            code_context=code_context,
            constraints=constraints,
            turns=turns,
        )

        return DebateEpisode(
            episode_id=episode_id,
            created_at=created_at,
            issue_id=issue_id,
            issue_description=issue_description,
            code_context=code_context,
            constraints=constraints,
            personas=[p.name for p in self.personas],
            rounds=self.max_rounds,
            turns=turns,
            consensus_summary=consensus_summary,
            dissent_summary=dissent_summary,
        )

    def _summarize_debate(
        self,
        issue_description: str,
        code_context: Optional[str],
        constraints: Optional[str],
        turns: List[DebateTurn],
    ) -> tuple[Optional[str], Optional[str]]:
        """
        Ask a neutral “referee” summary using the *same* backend.

        You can later swap this out to a different model if you want a
        higher-precision summarizer than the debate engine.
        """
        # Aggregate the transcript in a simple textual form
        transcript_lines: List[str] = []
        for t in turns:
            hdr = f"[round {t.round_index} – {t.persona_name}]"
            transcript_lines.append(hdr)
            transcript_lines.append(t.content)
            transcript_lines.append("")

        transcript = "\n".join(transcript_lines).strip()

        system_prompt = (
            "You are a neutral software architecture referee. "
            "You read multi-agent debates between experts and extract:\n"
            "1) The strongest consensus proposal.\n"
            "2) The key points of disagreement.\n"
            "Always be concrete and implementation-aware."
        )

        user_prompt = (
            f"Issue:\n{issue_description}\n\n"
            f"Constraints:\n{constraints or 'None explicitly given.'}\n\n"
            "Transcript of the multi-agent debate:\n\n"
            f"{transcript}\n\n"
            "First, summarize the consensus proposal in 1–3 tight paragraphs.\n"
            "Then, summarize the dissent and tradeoffs in 1–3 tight paragraphs."
        )

        try:
            summary = self.llm_backend(system_prompt, user_prompt).strip()
        except Exception:
            # Don’t break the whole pipeline if summarization fails
            return None, None

        # crude split – Maestro can later parse this more formally if needed
        splitter = "\n\n"
        parts = summary.split(splitter, 1)
        if len(parts) == 1:
            return parts[0], None
        return parts[0], parts[1]

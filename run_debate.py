#!/usr/bin/env python3
"""
run_debate.py - Execute the Context-Learning AI System Architecture Debate

This script orchestrates a multi-round debate between SOVR personas to design
the industry-defining learning architecture.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from datetime import datetime

# Add app to path
sys.path.insert(0, str(Path(__file__).parent))

from app.debate_personas.architect import ArchitectPersona
from app.debate_personas.safety_officer import SafetyOfficerPersona
from app.debate_personas.innovator import InnovatorPersona
from app.debate_personas.minimalist import MinimalistPersona
from app.debate_personas.performance_engineer import PerformanceEngineerPersona
from debate_orchestrator import DebateOrchestrator, DebateEpisode
from app.LLM_caller import LLMCaller


def create_llm_backend():
    """Create LLM backend for debate."""
    # Use GPT for high-quality architectural reasoning
    caller = LLMCaller(provider='gpt')

    def backend(system_prompt: str, user_prompt: str) -> str:
        """LLM backend wrapper for debate orchestrator."""
        full_prompt = f"{system_prompt}\n\n{user_prompt}"
        return caller.generate_patches(full_prompt)

    return backend


def run_context_learning_debate():
    """Execute the full debate on context-learning architecture."""

    print("=" * 80)
    print("SOVR ARCHITECTURAL DEBATE: Context-Learning AI System")
    print("=" * 80)
    print()

    # Initialize personas
    personas = [
        ArchitectPersona(),
        SafetyOfficerPersona(),
        InnovatorPersona(),
        MinimalistPersona(),
        PerformanceEngineerPersona(),
    ]

    print("Personas initialized:")
    for p in personas:
        print(f"  - {p.name}: {p.title}")
    print()

    # Create LLM backend
    print("Initializing LLM backend (GPT)...")
    llm_backend = create_llm_backend()
    print("✓ LLM backend ready\n")

    # Create debate orchestrator
    orchestrator = DebateOrchestrator(
        llm_backend=llm_backend,
        personas=personas,
        max_rounds=4,  # Round 0, 1, 2, 3
    )

    # Define the debate issue
    issue_description = """
STRATEGIC QUESTION:
How do we architect SOVR v3.0 as a context-learning engine that:

1. Learns continuously from every development interaction
2. Builds progressively richer understanding of codebases, patterns, and decisions
3. Operates 100% locally for air-gapped/secure environments
4. Has a hardcoded constitutional firewall preventing PII storage and unsafe code generation
5. Outperforms cloud AI systems through superior context, not superior models

CORE INSIGHT:
Current AI systems focus on "thinking" - processing each request in isolation.
The industry-defining shift is to LEARNING - building progressively richer context
that makes models exponentially more effective over time.

Models are already powerful enough. What they lack is learned context.

YOUR TASK:
Design the architecture for a system that learns from every interaction,
compounds context exponentially, and has provable constitutional guarantees
for safety and privacy.
"""

    code_context = """
EXISTING SOVR CAPABILITIES:

1. ProjectMemory v3 (app/project_memory.py):
   - Multi-layer memory fabric with append-only event log
   - Pattern recognition and decision tracking
   - PII scrubbing infrastructure

2. TemporalIntelligence (app/temporal_inteligence.py):
   - Git history analysis and bug prediction

3. OracleAnalyzer (app/oracle_analyzer.py):
   - Proactive health monitoring and security detection

4. ExecutionSimulator (app/execution_simulator.py):
   - Sandbox testing before applying patches

5. MemoryGrid (app/memory/memory_grid.py):
   - Unified memory surface for context building

6. Constitutional Framework (app/security_constitution.py):
   - Basic safety rules (needs hardening)
"""

    constraints = """
CONSTRAINTS (Non-Negotiable):

Constitutional Guarantees:
- PII Firewall: No storage of emails, IPs, credentials
- Safety Constitution: No unsafe code generation
- Audit Trail: Cryptographically verifiable operations
- Provable Compliance: Through formal methods, not policy

Local-First Requirements:
- Zero cloud dependencies for core functionality
- Works in air-gapped environments
- Efficient on consumer hardware
- Optional cloud sync for non-secure deployments

Learning Requirements:
- Continuous learning from every interaction
- Context compounds exponentially, not linearly
- Measurable superiority: >95% patch success after 100 interactions
- Faster over time (learned context reduces LLM tokens needed)

Competitive Requirements:
- 10x better than GitHub Copilot (learns project patterns vs generic)
- 10x better than Cursor (constitutional guarantees + local-first)
- 10x better than Cloud Claude (compounding context without privacy concerns)
"""

    print("Starting debate...")
    print()

    # Run the debate
    episode: DebateEpisode = orchestrator.run_debate(
        issue_description=issue_description,
        code_context=code_context,
        constraints=constraints,
        issue_id="context-learning-architecture-v3",
    )

    print()
    print("=" * 80)
    print("DEBATE COMPLETE")
    print("=" * 80)
    print()

    # Save the debate transcript
    output_dir = Path(__file__).parent / "debate_outputs"
    output_dir.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    transcript_file = output_dir / f"debate_transcript_{timestamp}.json"

    # Serialize the debate episode
    transcript_data = {
        "episode_id": episode.episode_id,
        "created_at": episode.created_at,
        "issue_id": episode.issue_id,
        "issue_description": episode.issue_description,
        "personas": episode.personas,
        "rounds": episode.rounds,
        "turns": [
            {
                "round_index": turn.round_index,
                "persona_name": turn.persona_name,
                "content": turn.content,
                "references": turn.references,
            }
            for turn in episode.turns
        ],
        "consensus_summary": episode.consensus_summary,
        "dissent_summary": episode.dissent_summary,
    }

    with open(transcript_file, "w", encoding="utf-8") as f:
        json.dump(transcript_data, f, indent=2)

    print(f"✓ Debate transcript saved to: {transcript_file}")
    print()

    # Print summary
    print("DEBATE SUMMARY:")
    print(f"  Total rounds: {episode.rounds}")
    print(f"  Total turns: {len(episode.turns)}")
    print(f"  Personas: {', '.join(episode.personas)}")
    print()

    # Print each round's contributions
    for round_idx in range(episode.rounds + 1):
        round_turns = [t for t in episode.turns if t.round_index == round_idx]
        if round_turns:
            print(f"\nROUND {round_idx} ({len(round_turns)} contributions):")
            print("-" * 80)
            for turn in round_turns:
                print(f"\n[{turn.persona_name}]")
                print(turn.content[:500] + ("..." if len(turn.content) > 500 else ""))
                print()

    return episode


if __name__ == "__main__":
    try:
        episode = run_context_learning_debate()
        print("\n✓ Debate completed successfully")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Debate failed: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)

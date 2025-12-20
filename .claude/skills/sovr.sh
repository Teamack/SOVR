#!/bin/bash
# /sovr skill - Explicitly query SOVR's learned patterns
#
# Usage:
#   /sovr patterns [context]     - Show learned patterns
#   /sovr decisions              - Show architectural decisions
#   /sovr summary                - Show project summary
#   /sovr query <text>           - Query patterns by context
#   /sovr similar <error>        - Find similar past fixes

PROJECT_ROOT="${PROJECT_ROOT:-$(pwd)}"
SOVR_SCRIPT="$PROJECT_ROOT/app/claude_code_adapter.py"

if [ ! -f "$SOVR_SCRIPT" ]; then
    echo "Error: SOVR not found in project"
    exit 1
fi

# Parse command
COMMAND="${1:-summary}"
shift

case "$COMMAND" in
    patterns)
        python3 -c "
from pathlib import Path
import sys
sys.path.insert(0, '$PROJECT_ROOT')
from app.claude_code_adapter import LightweightSOVR

sovr = LightweightSOVR(project_root=Path('$PROJECT_ROOT'))
patterns = sovr.get_learned_patterns(limit=20)

if not patterns:
    print('No patterns learned yet.')
else:
    print('# Learned Patterns\n')
    for i, p in enumerate(patterns, 1):
        print(f\"{i}. {p.get('context', 'Unknown')}\")
        print(f\"   Confidence: {p.get('confidence', 0):.0%}, Used {p.get('frequency', 0)} times\")
        if p.get('description'):
            print(f\"   {p['description']}\")
        print()
"
        ;;

    decisions)
        python3 -c "
from pathlib import Path
import sys
sys.path.insert(0, '$PROJECT_ROOT')
from app.claude_code_adapter import LightweightSOVR

sovr = LightweightSOVR(project_root=Path('$PROJECT_ROOT'))
decisions = sovr.get_architectural_decisions(limit=10)

if not decisions:
    print('No architectural decisions recorded yet.')
else:
    print('# Architectural Decisions\n')
    for i, d in enumerate(decisions, 1):
        print(f\"{i}. {d.get('title', 'Unknown')}\")
        print(f\"   Made on: {d.get('timestamp', 'Unknown')}\")
        if d.get('context'):
            print(f\"   Context: {d['context']}\")
        print()
"
        ;;

    summary)
        python3 -c "
from pathlib import Path
import sys
sys.path.insert(0, '$PROJECT_ROOT')
from app.claude_code_adapter import LightweightSOVR

sovr = LightweightSOVR(project_root=Path('$PROJECT_ROOT'))
print(sovr.get_project_summary())
"
        ;;

    query)
        QUERY="$*"
        python3 -c "
from pathlib import Path
import sys
sys.path.insert(0, '$PROJECT_ROOT')
from app.claude_code_adapter import LightweightSOVR

sovr = LightweightSOVR(project_root=Path('$PROJECT_ROOT'))
patterns = sovr.query_patterns(context='$QUERY', limit=10)

if not patterns:
    print(f'No patterns found for: $QUERY')
else:
    print(f'# Patterns matching: $QUERY\n')
    for i, p in enumerate(patterns, 1):
        print(f\"{i}. {p.get('context', 'Unknown')}\")
        print(f\"   Relevance: {p.get('relevance_score', 0):.2f}\")
        print(f\"   {p.get('description', 'No description')}\")
        print()
"
        ;;

    similar)
        ERROR="$*"
        python3 -c "
from pathlib import Path
import sys
sys.path.insert(0, '$PROJECT_ROOT')
from app.claude_code_adapter import LightweightSOVR

sovr = LightweightSOVR(project_root=Path('$PROJECT_ROOT'))
fixes = sovr.get_similar_fixes(error_message='$ERROR')

if not fixes:
    print(f'No similar past fixes found for: $ERROR')
else:
    print(f'# Similar Past Fixes\n')
    for i, fix in enumerate(fixes, 1):
        print(f\"{i}. {fix.get('description', 'Unknown')}\")
        print(f\"   File: {fix.get('file_path', 'Unknown')}\")
        if fix.get('solution'):
            print(f\"   Solution: {fix['solution']}\")
        print()
"
        ;;

    *)
        echo "Unknown command: $COMMAND"
        echo ""
        echo "Usage:"
        echo "  /sovr patterns           - Show learned patterns"
        echo "  /sovr decisions          - Show architectural decisions"
        echo "  /sovr summary            - Show project summary"
        echo "  /sovr query <text>       - Query patterns by context"
        echo "  /sovr similar <error>    - Find similar past fixes"
        exit 1
        ;;
esac

#!/bin/bash
# Post-tool hook for SOVR learning from Claude Code actions
#
# This hook is called after every tool invocation by Claude Code.
# It captures the action and sends it to SOVR's passive learning engine.
#
# Environment variables provided by Claude Code:
# - TOOL_NAME: Name of the tool (Read, Write, Edit, Bash, etc.)
# - TOOL_PARAMS: JSON string of tool parameters
# - TOOL_RESULT: JSON string of tool result
# - PROJECT_ROOT: Path to project root

# Exit on error (but don't fail the main tool call)
set +e

# Check if SOVR observer is available
OBSERVER_SCRIPT="$PROJECT_ROOT/app/claude_code_observer.py"

if [ ! -f "$OBSERVER_SCRIPT" ]; then
    # SOVR not installed, silently exit
    exit 0
fi

# Check if learning is enabled in settings
SETTINGS_FILE="$PROJECT_ROOT/.claude/sovr-settings.json"
if [ -f "$SETTINGS_FILE" ]; then
    LEARNING_ENABLED=$(python3 -c "import json; f=open('$SETTINGS_FILE'); s=json.load(f); print(s.get('learning_enabled', True))" 2>/dev/null)
    if [ "$LEARNING_ENABLED" = "False" ]; then
        exit 0
    fi
fi

# Run observer in background (don't block tool completion)
python3 "$OBSERVER_SCRIPT" \
    --project-root "$PROJECT_ROOT" \
    --tool "$TOOL_NAME" \
    --params "${TOOL_PARAMS:-{}}" \
    --result "${TOOL_RESULT:-{}}" \
    &> /dev/null &

exit 0

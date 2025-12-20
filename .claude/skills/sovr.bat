@echo off
REM /sovr skill - Explicitly query SOVR's learned patterns (Windows)
REM
REM Usage:
REM   /sovr patterns [context]     - Show learned patterns
REM   /sovr decisions              - Show architectural decisions
REM   /sovr summary                - Show project summary
REM   /sovr query <text>           - Query patterns by context
REM   /sovr similar <error>        - Find similar past fixes

setlocal enabledelayedexpansion

if "%PROJECT_ROOT%"=="" set PROJECT_ROOT=%cd%
set SOVR_SCRIPT=%PROJECT_ROOT%\app\claude_code_adapter.py

if not exist "%SOVR_SCRIPT%" (
    echo Error: SOVR not found in project
    exit /b 1
)

set COMMAND=%1
if "%COMMAND%"=="" set COMMAND=summary

if "%COMMAND%"=="patterns" goto patterns
if "%COMMAND%"=="decisions" goto decisions
if "%COMMAND%"=="summary" goto summary
if "%COMMAND%"=="query" goto query
if "%COMMAND%"=="similar" goto similar

echo Unknown command: %COMMAND%
echo.
echo Usage:
echo   /sovr patterns           - Show learned patterns
echo   /sovr decisions          - Show architectural decisions
echo   /sovr summary            - Show project summary
echo   /sovr query ^<text^>       - Query patterns by context
echo   /sovr similar ^<error^>    - Find similar past fixes
exit /b 1

:patterns
python -c "from pathlib import Path; import sys; sys.path.insert(0, r'%PROJECT_ROOT%'); from app.claude_code_adapter import LightweightSOVR; sovr = LightweightSOVR(project_root=Path(r'%PROJECT_ROOT%')); patterns = sovr.get_learned_patterns(limit=20); print('# Learned Patterns\n') if patterns else print('No patterns learned yet.'); [print(f\"{i}. {p.get('context', 'Unknown')}\n   Confidence: {p.get('confidence', 0):.0%%}, Used {p.get('frequency', 0)} times\n   {p.get('description', '')}\n\") for i, p in enumerate(patterns, 1)]"
goto end

:decisions
python -c "from pathlib import Path; import sys; sys.path.insert(0, r'%PROJECT_ROOT%'); from app.claude_code_adapter import LightweightSOVR; sovr = LightweightSOVR(project_root=Path(r'%PROJECT_ROOT%')); decisions = sovr.get_architectural_decisions(limit=10); print('# Architectural Decisions\n') if decisions else print('No decisions recorded yet.'); [print(f\"{i}. {d.get('title', 'Unknown')}\n   Made on: {d.get('timestamp', 'Unknown')}\n\") for i, d in enumerate(decisions, 1)]"
goto end

:summary
python -c "from pathlib import Path; import sys; sys.path.insert(0, r'%PROJECT_ROOT%'); from app.claude_code_adapter import LightweightSOVR; sovr = LightweightSOVR(project_root=Path(r'%PROJECT_ROOT%')); print(sovr.get_project_summary())"
goto end

:query
shift
set QUERY=%*
python -c "from pathlib import Path; import sys; sys.path.insert(0, r'%PROJECT_ROOT%'); from app.claude_code_adapter import LightweightSOVR; sovr = LightweightSOVR(project_root=Path(r'%PROJECT_ROOT%')); patterns = sovr.query_patterns(context='%QUERY%', limit=10); print(f'# Patterns matching: %QUERY%\n') if patterns else print('No patterns found'); [print(f\"{i}. {p.get('context', 'Unknown')}\n   Relevance: {p.get('relevance_score', 0):.2f}\n   {p.get('description', '')}\n\") for i, p in enumerate(patterns, 1)]"
goto end

:similar
shift
set ERROR=%*
python -c "from pathlib import Path; import sys; sys.path.insert(0, r'%PROJECT_ROOT%'); from app.claude_code_adapter import LightweightSOVR; sovr = LightweightSOVR(project_root=Path(r'%PROJECT_ROOT%')); fixes = sovr.get_similar_fixes(error_message='%ERROR%'); print(f'# Similar Past Fixes\n') if fixes else print('No similar fixes found'); [print(f\"{i}. {fix.get('description', 'Unknown')}\n   File: {fix.get('file_path', 'Unknown')}\n   Solution: {fix.get('solution', '')}\n\") for i, fix in enumerate(fixes, 1)]"
goto end

:end
endlocal

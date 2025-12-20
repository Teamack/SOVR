@echo off
REM Post-tool hook for SOVR learning from Claude Code actions (Windows)
REM
REM This hook is called after every tool invocation by Claude Code.
REM It captures the action and sends it to SOVR's passive learning engine.
REM
REM Environment variables provided by Claude Code:
REM - TOOL_NAME: Name of the tool (Read, Write, Edit, Bash, etc.)
REM - TOOL_PARAMS: JSON string of tool parameters
REM - TOOL_RESULT: JSON string of tool result
REM - PROJECT_ROOT: Path to project root

REM Check if SOVR observer is available
set OBSERVER_SCRIPT=%PROJECT_ROOT%\app\claude_code_observer.py

if not exist "%OBSERVER_SCRIPT%" (
    REM SOVR not installed, silently exit
    exit /b 0
)

REM Check if learning is enabled in settings
set SETTINGS_FILE=%PROJECT_ROOT%\.claude\sovr-settings.json
if exist "%SETTINGS_FILE%" (
    REM TODO: Parse JSON to check learning_enabled
    REM For now, assume enabled
)

REM Run observer in background (use START to not block)
if "%TOOL_PARAMS%"=="" set TOOL_PARAMS={}
if "%TOOL_RESULT%"=="" set TOOL_RESULT={}

start /B python "%OBSERVER_SCRIPT%" --project-root "%PROJECT_ROOT%" --tool "%TOOL_NAME%" --params "%TOOL_PARAMS%" --result "%TOOL_RESULT%" >nul 2>&1

exit /b 0

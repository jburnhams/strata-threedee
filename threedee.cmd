@echo off
rem Launcher for Windows: runs the threedee CLI in the uv-managed project environment (same as `uv run threedee`).
uv run --project "%~dp0." threedee %*

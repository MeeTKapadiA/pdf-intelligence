# PDF Intelligence - Windows Startup Script
# Fully offline: sentence-transformers + llama-cpp-python. No Ollama.

$ErrorActionPreference = "Continue"
Write-Host "Starting PDF Intelligence (offline mode)..." -ForegroundColor Green
Set-Location $PSScriptRoot
python run.py

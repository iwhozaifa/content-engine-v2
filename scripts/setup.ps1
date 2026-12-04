# One-time setup on Windows (no WSL). Free tools only. Mirror of scripts/setup.sh.
#   powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
# Safe to re-run: it also updates yt-dlp, which sites break often.
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
function Refresh-Path {  # winget installs don't reach this session's PATH on their own
  $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" +
              [Environment]::GetEnvironmentVariable("Path", "User") + ";$HOME\.local\bin"
}

"1/6 ffmpeg, Python, Git (winget)"
if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
  throw "winget not found: install 'App Installer' from the Microsoft Store, then re-run."
}
foreach ($id in "Python.Python.3.13", "Gyan.FFmpeg", "Git.Git") {
  winget install --id $id -e --silent --accept-package-agreements --accept-source-agreements | Out-Null
}
Refresh-Path

"2/6 Local Python environment in .venv"
$py = ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { py -3.13 -m venv .venv }
& $py -m pip install --quiet --upgrade pip

"3/6 Python packages (yt-dlp latest; Whisper's first install downloads ~1-2 GB)"
& $py -m pip install --quiet --upgrade -r requirements.txt "yt-dlp[default]"

"4/6 Repo config"
if (Test-Path .git) { git config core.hooksPath scripts/hooks }  # a zip download has no .git
if (-not (Test-Path .env)) { Copy-Item .env.example .env; "  created .env from .env.example" }
New-Item -ItemType Directory -Force raw, tmp, logs, cache | Out-Null

"5/6 Claude Code CLI (the engine's LLM steps run through it, on your Claude subscription)"
if (-not (Get-Command claude -ErrorAction SilentlyContinue)) {
  Invoke-RestMethod https://claude.ai/install.ps1 | Invoke-Expression
  Refresh-Path
}

"6/6 Checks"
& .venv\Scripts\yt-dlp.exe --version
ffmpeg -version | Select-Object -First 1
& $py -m pytest -q | Select-Object -Last 1
& $py -c "from services.claude import find_binary; print('claude CLI OK (' + find_binary() + ')')"

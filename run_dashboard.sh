#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
export HOME="$PWD/.tmp/streamlit_home"
export TMPDIR="$PWD/.tmp"
export XDG_CACHE_HOME="$PWD/.cache"
mkdir -p "$HOME" "$XDG_CACHE_HOME"
PYTHON=python3
if [ -x .venv/bin/python ]; then PYTHON=.venv/bin/python; fi
exec "$PYTHON" -m streamlit run app.py --global.developmentMode=false --server.address=127.0.0.1 --server.port=8501 --server.headless=true --browser.gatherUsageStats=false

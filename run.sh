#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  for cmd in python3.12 python3.13 python3.11 python3; do
    if command -v "$cmd" >/dev/null && "$cmd" -c 'import sys; assert (3,11)<=sys.version_info[:2]<=(3,13)' 2>/dev/null; then
      "$cmd" -m venv .venv
      break
    fi
  done
fi
if [ ! -x .venv/bin/python ]; then
  echo "Install Python 3.12 with brew install python@3.12 or from python.org, then retry."
  exit 1
fi
if ! cmp -s requirements.txt .venv/installed.txt; then
  .venv/bin/python -m pip install -r requirements.txt
  cp requirements.txt .venv/installed.txt
fi
exec .venv/bin/python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501

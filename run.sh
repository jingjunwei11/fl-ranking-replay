#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 fetch.py
python3 evaluate.py
python3 audit.py

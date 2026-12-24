#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT_DIR="${1:-/opt/cursor/artifacts}"
mkdir -p "$OUT_DIR" "$ROOT/host/build"
g++ -std=c++17 -O2 -I "$ROOT/src" \
  "$ROOT/host/render_preview.cpp" "$ROOT/src/museum_card.cpp" \
  -o "$ROOT/host/build/render_preview"
"$ROOT/host/build/render_preview" "$ROOT/host/build/museum_card_preview.ppm" 0 0
"$ROOT/host/build/render_preview" "$ROOT/host/build/museum_card_etching.ppm" 16 1
python3 - <<PY
from PIL import Image
from pathlib import Path
out = Path("$OUT_DIR")
for src, name in [
    ("$ROOT/host/build/museum_card_preview.ppm", "museum_card_preview.png"),
    ("$ROOT/host/build/museum_card_etching.ppm", "museum_card_etching.png"),
]:
    im = Image.open(src).convert("RGB")
    dest = out / name
    im.save(dest)
    print(dest)
# Repo-local copy for documentation / CI artifacts
repo_preview = Path("$ROOT") / "host" / "museum_card_preview.png"
Image.open("$ROOT/host/build/museum_card_preview.ppm").convert("RGB").save(repo_preview)
print(repo_preview)
PY

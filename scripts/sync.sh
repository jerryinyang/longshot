#!/usr/bin/env bash
# Sync code (local -> research-server) and compact results (research-server -> local).
# Raw data stays on the server under /srv/longshot-data (never synced down).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
HOST="${LONGSHOT_HOST:-research-server}"
REMOTE=/srv/longshot
case "${1:-push}" in
  push)
    rsync -az --delete --exclude '.venv' --exclude '__pycache__' --exclude '.pytest_cache' \
      --exclude 'experiments/*/results' \
      "$ROOT/pyproject.toml" "$ROOT/src" "$ROOT/experiments" "$ROOT/scripts" "$ROOT/tests" "$HOST:$REMOTE/" ;;
  pull)
    # compact summaries only: experiments/*/results (csv/md/json, small)
    rsync -az --prune-empty-dirs --include '*/' --include 'results/***' --exclude '*' \
      "$HOST:$REMOTE/experiments/" "$ROOT/experiments/" ;;
  pull-track-a)
    # Track A compact tables only (csv); parquet intermediates and raw pulls stay on the server
    D=/srv/longshot-data/track_a/out
    mkdir -p "$ROOT/research/track_a/stage2_polymarket/tables" "$ROOT/experiments/A1_yield_engine_replay/results" "$ROOT/experiments/A2_synthetic_ladder_replay/results"
    rsync -az --include '*.csv' --exclude '*' "$HOST:$D/stage2/" "$ROOT/research/track_a/stage2_polymarket/tables/"
    rsync -az --include 'a1_*.csv' --exclude '*' "$HOST:$D/phase5/" "$ROOT/experiments/A1_yield_engine_replay/results/"
    rsync -az --include 'a2_*.csv' --exclude '*' "$HOST:$D/phase5/" "$ROOT/experiments/A2_synthetic_ladder_replay/results/" ;;
  *) echo "usage: sync.sh [push|pull|pull-track-a]"; exit 2 ;;
esac

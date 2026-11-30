#!/usr/bin/env bash
# Starts the Dagster UI (http://localhost:3000) and the daemon that runs schedules.
# Run history is kept in .dagster/ (not committed).
set -euo pipefail
cd "$(dirname "$0")/.."
export DAGSTER_HOME="$PWD/.dagster"
mkdir -p "$DAGSTER_HOME"
touch "$DAGSTER_HOME/dagster.yaml"   # empty config: default local storage, no warning
exec dagster dev -m orchestration.definitions "$@"
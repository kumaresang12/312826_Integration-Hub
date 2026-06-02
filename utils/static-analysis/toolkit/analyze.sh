#!/usr/bin/env bash
# =============================================================================
# analyze.sh — Shell wrapper for run_analysis.py
# =============================================================================
# Usage:
#   ./analyze.sh <codebase_path> [OPTIONS]
#
# All options are passed through to run_analysis.py.  Run with --help to see
# the full list.
#
# Examples:
#   ./analyze.sh /path/to/project
#   ./analyze.sh /path/to/project --skip-tests
#   ./analyze.sh /path/to/project --exclude v2 --exclude migrations --skip-tests
#   ./analyze.sh /path/to/project --output my_report.html --title "My Project"
# =============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# ── Check Python 3.8+ is available ──────────────────────────────────────────
find_python() {
  for cmd in python3 python; do
    if command -v "$cmd" &>/dev/null; then
      version=$("$cmd" -c 'import sys; print(sys.version_info[:2])' 2>/dev/null)
      major=$("$cmd" -c 'import sys; print(sys.version_info.major)' 2>/dev/null)
      minor=$("$cmd" -c 'import sys; print(sys.version_info.minor)' 2>/dev/null)
      if [[ "$major" -ge 3 && "$minor" -ge 8 ]]; then
        echo "$cmd"
        return 0
      fi
    fi
  done
  return 1
}

PYTHON=$(find_python) || {
  echo "❌  Python 3.8+ is required but was not found in PATH."
  echo "    Install it from https://www.python.org/downloads/ and try again."
  exit 1
}

# ── Show help if no args ─────────────────────────────────────────────────────
if [[ $# -eq 0 ]]; then
  "$PYTHON" "$SCRIPT_DIR/run_analysis.py" --help
  exit 0
fi

# ── Run analysis ─────────────────────────────────────────────────────────────
echo "🐍  Using $("$PYTHON" --version)"
exec "$PYTHON" "$SCRIPT_DIR/run_analysis.py" "$@"

#!/usr/bin/env sh
# Pure LF Unix/macOS/Linux One-Click Wrapper for Three-Tier Memory v3.0
set -e

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
export PYTHONDONTWRITEBYTECODE=1

if command -v python3 >/dev/null 2>&1 && python3 -c "import sys; assert sys.version_info >= (3, 8)" >/dev/null 2>&1; then
    PY_BIN="python3"
elif command -v python >/dev/null 2>&1 && python -c "import sys; assert sys.version_info >= (3, 8)" >/dev/null 2>&1; then
    PY_BIN="python"
else
    echo "❌ [Error] Python 3.8+ is required (tried 'python3' and 'python')." >&2
    exit 1
fi

exec "$PY_BIN" -B "$SCRIPT_DIR/install.py" "$@"

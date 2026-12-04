#!/bin/bash
set -eu
umask 077
root="$(cd "$(dirname "$0")" && pwd)"
runtime="$(mktemp -d /tmp/interviewiq.XXXXXXXX)"
tar -xzf "$root/runtime.tar.gz" -C "$runtime"
cd "$runtime/api"
export PYTHONPATH="$runtime/lib"
export PYTHONDONTWRITEBYTECODE=1
if [ -n "${IQ_BOOTSTRAP_PASSWORD:-}" ]; then
  python "$root/bootstrap.py"
  unset IQ_BOOTSTRAP_PASSWORD
fi
python -m alembic upgrade head
python -m uvicorn main:app --host 127.0.0.1 --port 8001 --no-access-log &
api=$!
cd "$runtime/web"
# Only the API needs database credentials and the managed identity endpoint.
env -i PATH="$PATH" HOME="$runtime" NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0 PORT=8000 "$runtime/node" server.js &
web=$!
cleanup() {
  trap - EXIT TERM INT
  kill "$web" "$api" 2>/dev/null || true
  wait || true
}
trap cleanup EXIT
trap 'exit 0' TERM INT
wait -n "$api" "$web"

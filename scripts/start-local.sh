#!/bin/sh
# Start an already installed native development workspace. Both listeners are local.
set -eu
cd "$(dirname "$0")/.."
if [ ! -x .venv/bin/python ] || [ ! -f apps/web/node_modules/next/dist/bin/next ]; then
  echo "Install Python and Node dependencies as described in docs/LOCAL_SETUP.md first." >&2
  exit 1
fi
node_bin=${NODE_BIN:-node}
bundled="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node"
if [ -z "${NODE_BIN:-}" ] && [ -x "$bundled" ]; then
  node_bin="$bundled"
fi
umask 077
mkdir -p .data
export DATABASE_URL=${DATABASE_URL:-sqlite:///./.data/interviewiq.db}
export NEXT_TELEMETRY_DISABLED=1
.venv/bin/alembic -c apps/api/alembic.ini upgrade head
if [ ! -f apps/web/.next/BUILD_ID ]; then
  (cd apps/web && "$node_bin" node_modules/next/dist/bin/next build --webpack)
fi
.venv/bin/uvicorn main:app --app-dir apps/api --host 127.0.0.1 --port 8000 --no-access-log &
api_pid=$!
(cd apps/web && exec "$node_bin" node_modules/next/dist/bin/next start -H 127.0.0.1) &
web_pid=$!
stop() {
  trap - INT TERM EXIT
  kill "$api_pid" "$web_pid" 2>/dev/null || true
  wait || true
}
trap stop EXIT
trap 'exit 0' INT TERM
echo "Open http://localhost:3000 once both services are ready. Stop with Ctrl-C."
while kill -0 "$api_pid" 2>/dev/null && kill -0 "$web_pid" 2>/dev/null; do sleep 2; done
exit 1

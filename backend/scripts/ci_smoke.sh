#!/bin/sh
# CI smoke run: migrate, start gunicorn with no import worker, wait for
# /api/health/, run the API smoke script, stop the server.
# Run from the backend/ folder:  sh scripts/ci_smoke.sh
# Exit code = the smoke script's exit code (1 if the server never answered).
set -u

HOST=127.0.0.1
PORT=8000
BASE="http://$HOST:$PORT"
SERVER_PID=""
OUT=$(mktemp) || exit 1

stop_server() {
    if [ -n "$SERVER_PID" ]; then
        kill "$SERVER_PID" 2>/dev/null
        wait "$SERVER_PID" 2>/dev/null
        SERVER_PID=""
    fi
    rm -f "$OUT"
}
# The server never outlives this script, however it ends.
trap stop_server EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

export CSV_IMPORT_ENABLED=False

python manage.py migrate --noinput || {
    echo "ci_smoke: migrate failed" >&2
    exit 1
}

python -m gunicorn backend.wsgi --bind "$HOST:$PORT" &
SERVER_PID=$!

ready=0
i=0
while [ "$i" -lt 30 ]; do
    if ! kill -0 "$SERVER_PID" 2>/dev/null; then
        echo "ci_smoke: gunicorn exited before it answered" >&2
        SERVER_PID=""
        exit 1
    fi
    if python -c "import sys, urllib.request; sys.exit(0 if urllib.request.urlopen('$BASE/api/health/', timeout=2).status == 200 else 1)" 2>/dev/null; then
        ready=1
        break
    fi
    i=$((i + 1))
    sleep 1
done

if [ "$ready" -ne 1 ]; then
    echo "ci_smoke: $BASE/api/health/ did not answer within 30 seconds" >&2
    exit 1
fi

SMOKE_NO_WORKER=1 python scripts/smoke_api.py "$BASE" >"$OUT" 2>&1
rc=$?
cat "$OUT"

# smoke_api.py only prints FAIL lines and exits 0, so a failed check must be
# turned into a failing exit code here.
if [ "$rc" -eq 0 ] && grep -q '^FAIL' "$OUT"; then
    echo "ci_smoke: at least one smoke check FAILED" >&2
    rc=1
fi

stop_server
exit "$rc"

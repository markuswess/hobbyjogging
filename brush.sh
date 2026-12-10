#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

STATE="${HOBBYJOGGING_BRUSH_STATE:-$ROOT/.run}"
PID_FILE="$STATE/brush.pid"
PORT_FILE="$STATE/brush.port"
DATABASE_FILE="$STATE/brush.database"
LOG_FILE="$STATE/brush.log"
PORT="${HOBBYJOGGING_BRUSH_PORT:-${BRUSH_PORT:-8765}}"
DATABASE="${HOBBYJOGGING_DB:-}"
PORT_EXPLICIT=0
DATABASE_EXPLICIT=0
if [[ -n "${HOBBYJOGGING_BRUSH_PORT:-}${BRUSH_PORT:-}" ]]; then
    PORT_EXPLICIT=1
fi
if [[ -n "${HOBBYJOGGING_DB:-}" ]]; then
    DATABASE_EXPLICIT=1
fi

usage() {
    cat <<'EOF'
Usage:
  ./brush.sh start   [--port N] [--database PATH]
  ./brush.sh stop
  ./brush.sh restart [--port N] [--database PATH]
  ./brush.sh status
  ./brush.sh logs

Starts the localhost review-brush server in the background on 127.0.0.1
(default port 8765), or stops/restarts/reports it. The PID, port and log live
under .run/ (override with HOBBYJOGGING_BRUSH_STATE). The server is a
single-user local tool: it has no login and must not be exposed.

Environment:
  HOBBYJOGGING_DB          database path (default: the brush default)
  HOBBYJOGGING_BRUSH_PORT port (default: 8765)
  HOBBYJOGGING_BRUSH_STATE state directory (default: .run)
EOF
}

if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
    usage
    exit 0
fi

command="${1:-}"
if [[ -z "$command" ]]; then
    usage
    exit 2
fi
shift

while [[ $# -gt 0 ]]; do
    case "$1" in
        --port)
            PORT="${2:?--port needs a value}"
            PORT_EXPLICIT=1
            shift 2
            ;;
        --database)
            DATABASE="${2:?--database needs a value}"
            DATABASE_EXPLICIT=1
            shift 2
            ;;
        *)
            echo "unknown option: $1" >&2
            usage
            exit 2
            ;;
    esac
done

if [[ "$PORT_EXPLICIT" == 0 && -f "$PORT_FILE" ]]; then
    PORT="$(cat "$PORT_FILE")"
fi
if [[ "$DATABASE_EXPLICIT" == 0 && -f "$DATABASE_FILE" ]]; then
    DATABASE="$(cat "$DATABASE_FILE")"
fi

URL="http://127.0.0.1:${PORT}/"
mkdir -p "$STATE"

pid() {
    [[ -f "$PID_FILE" ]] && cat "$PID_FILE" 2>/dev/null || true
}

alive() {
    local value
    value="$(pid)"
    [[ -n "$value" ]] && kill -0 "$value" 2>/dev/null
}

healthy() {
    curl -fsS --max-time 1 "$URL" >/dev/null 2>&1
}

port_busy() {
    healthy
}

start() {
    if alive; then
        echo "brush is already running (pid $(pid)) at $URL"
        exit 0
    fi
    if port_busy; then
        echo "port $PORT already answers at $URL but no PID file tracks it." >&2
        echo "Stop that process first (for example:" >&2
        echo "pkill -f 'hobbyjogging_import brush'), then retry." >&2
        exit 1
    fi

    local env_args=()
    if [[ -f .env ]]; then
        env_args=(--env-file .env)
    fi

    local db_args=()
    if [[ -n "$DATABASE" ]]; then
        db_args=(--database "$DATABASE")
    fi

    : >"$LOG_FILE"
    if command -v setsid >/dev/null 2>&1; then
        setsid bash -c \
            'exec uv run "$@"' _ "${env_args[@]}" python -m \
            hobbyjogging_import brush --no-open --port "$PORT" \
            "${db_args[@]}" >>"$LOG_FILE" 2>&1 &
    else
        nohup uv run "${env_args[@]}" python -m hobbyjogging_import brush \
            --no-open --port "$PORT" "${db_args[@]}" \
            >>"$LOG_FILE" 2>&1 &
    fi
    local server_pid=$!
    echo "$server_pid" >"$PID_FILE"
    echo "$PORT" >"$PORT_FILE"
    printf '%s\n' "$DATABASE" >"$DATABASE_FILE"

    for _ in $(seq 1 50); do
        if healthy; then
            echo "brush running (pid $server_pid) at $URL"
            echo "log: $LOG_FILE"
            return 0
        fi
        if ! kill -0 "$server_pid" 2>/dev/null; then
            break
        fi
        sleep 0.2
    done

    echo "brush did not answer on $URL" >&2
    tail -n 20 "$LOG_FILE" >&2 || true
    kill -- -"$server_pid" 2>/dev/null \
        || kill "$server_pid" 2>/dev/null || true
    rm -f "$PID_FILE"
    exit 1
}

stop() {
    if alive; then
        local server_pid
        server_pid="$(pid)"
        kill -- -"$server_pid" 2>/dev/null \
            || kill "$server_pid" 2>/dev/null || true
        for _ in $(seq 1 25); do
            if ! kill -0 "$server_pid" 2>/dev/null; then
                break
            fi
            sleep 0.2
        done
        if kill -0 "$server_pid" 2>/dev/null; then
            kill -KILL -- -"$server_pid" 2>/dev/null \
                || kill -KILL "$server_pid" 2>/dev/null || true
        fi
        rm -f "$PID_FILE"
        echo "brush stopped (pid $server_pid)"
        return 0
    fi
    rm -f "$PID_FILE"
    if port_busy; then
        echo "a server answers at $URL but no PID file tracks it." >&2
        echo "Stop it manually, for example:" >&2
        echo "pkill -f 'hobbyjogging_import brush'" >&2
        exit 1
    fi
    echo "brush is not running"
}

status() {
    if alive; then
        if healthy; then
            echo "running (pid $(pid)) at $URL"
        else
            echo "pid $(pid) is alive but $URL does not answer"
            exit 1
        fi
        return 0
    fi
    if port_busy; then
        echo "running (untracked; no PID file) at $URL"
        return 0
    fi
    echo "not running"
}

case "$command" in
    start)
        start
        ;;
    stop)
        stop
        ;;
    restart)
        stop || true
        start
        ;;
    status)
        status
        ;;
    logs)
        tail -n 100 "$LOG_FILE"
        ;;
    *)
        echo "unknown command: $command" >&2
        usage
        exit 2
        ;;
esac

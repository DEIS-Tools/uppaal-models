#!/usr/bin/env bash
# Run one UPPAAL TRON online test against an implementation that speaks the
# TRON SocketAdapter protocol (see tronsocket.py and Sect. 3.3 of manual.pdf).
#
# usage: run-tron.sh [-p PORT] MODEL.xml [TRON-OPTIONS...] -- IUT-COMMAND [ARGS...]
#
# TRON listens on PORT (default 9999); the implementation is started with
# TRON_PORT=PORT in its environment and connects to it.  The verdict is
# printed by TRON; the script exits with TRON's exit status (0: passed).
#
# example (from the examples/ directory):
#   tron/run-tron.sh tron/coffee/coffee.xml -P 5,20 -v 9 -- python3 tron/coffee/coffee_machine.py
set -uo pipefail

port=9999
if [ "${1:-}" = "-p" ]; then port=$2; shift 2; fi
[ $# -ge 3 ] || { sed -n '5p' "$0" >&2; exit 2; }
model=$1; shift
tron_opts=()
while [ $# -gt 0 ] && [ "$1" != "--" ]; do tron_opts+=("$1"); shift; done
[ "${1:-}" = "--" ] && [ $# -ge 2 ] || { echo "missing: -- IUT-COMMAND" >&2; exit 2; }
shift

tron -q "${tron_opts[@]}" -I SocketAdapter "$model" -- "$port" &
tron_pid=$!
TRON_PORT=$port "$@" &
iut_pid=$!
trap 'kill $tron_pid $iut_pid 2>/dev/null' INT TERM

wait $tron_pid
status=$?
sleep 0.2
kill $iut_pid 2>/dev/null
wait $iut_pid 2>/dev/null
exit $status

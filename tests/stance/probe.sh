#!/usr/bin/env bash
set -eu
node compare.cjs
python3 -m http.server 18761 --bind 127.0.0.1 > /dev/null 2>&1 &
server=$!
trap 'kill "$server" 2>/dev/null || true' EXIT
curl --retry 5 --retry-delay 1 --retry-connrefused -fsS http://127.0.0.1:18761/probe.html > /dev/null
timeout 90 "${CHROME:-google-chrome}" "$@" --headless --no-first-run --disable-background-networking --disable-component-update --disable-sync --user-data-dir="${RUNNER_TEMP:-/tmp}/stance-headless" --disable-dev-shm-usage --use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader --dump-dom http://127.0.0.1:18761/probe.html > "${RUNNER_TEMP:-/tmp}/stance-result.html"
node result.cjs "${RUNNER_TEMP:-/tmp}/stance-result.html"

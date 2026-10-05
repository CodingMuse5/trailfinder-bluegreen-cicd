#!/usr/bin/env bash
# Usage: run-ui-tests.sh <blue|green>
# Runs Selenium functional + visual tests against that colour, directly (not through nginx).
# Reports end up in reports/ui/.
source "$(dirname "$0")/common.sh"

color="${1:?usage: run-ui-tests.sh <blue|green>}"
ensure_network

if ! container_running "$SELENIUM_CONTAINER"; then
  log "Starting Selenium (headless Chrome) container"
  docker rm -f "$SELENIUM_CONTAINER" >/dev/null 2>&1 || true
  docker run -d --name "$SELENIUM_CONTAINER" --network "$NETWORK" --shm-size 2g "$SELENIUM_IMAGE" >/dev/null
fi

log "Waiting for Selenium to be ready"
for _ in $(seq 1 30); do
  if docker exec "$SELENIUM_CONTAINER" curl -sf http://localhost:4444/status 2>/dev/null | grep -q '"ready": *true'; then
    ready=1; break
  fi
  sleep 2
done
[ "${ready:-0}" = 1 ] || fail "Selenium did not start"

log "Building UI test image"
docker build -t "$UITEST_IMAGE" tests/e2e

log "Running Selenium tests against $color"
docker rm -f bg-uitests >/dev/null 2>&1 || true
set +e
docker run --name bg-uitests --network "$NETWORK" \
  -e BASE_URL="http://app-$color:5000" \
  -e EXPECTED_COLOR="$color" \
  -e SELENIUM_URL="http://$SELENIUM_CONTAINER:4444/wd/hub" \
  -e UPDATE_BASELINES="${UPDATE_BASELINES:-0}" \
  "$UITEST_IMAGE"
result=$?
set -e

rm -rf reports/ui && mkdir -p reports/ui
docker cp bg-uitests:/tests/reports/. reports/ui/ || true
docker rm -f bg-uitests >/dev/null

[ "$result" -eq 0 ] || fail "Selenium tests failed against $color (see reports/ui/)"
log "All UI tests passed on $color"

#!/usr/bin/env bash
# Runs the Flask unit tests inside Docker and copies the JUnit report out for Jenkins.
source "$(dirname "$0")/common.sh"

log "Building test image"
docker build --target test -t "$APP_IMAGE:test" app

log "Running unit tests"
docker rm -f bg-unit-tests >/dev/null 2>&1 || true
set +e
docker run --name bg-unit-tests "$APP_IMAGE:test"
result=$?
set -e

mkdir -p reports/unit
docker cp bg-unit-tests:/app/reports/. reports/unit/ || true
docker rm -f bg-unit-tests >/dev/null

[ "$result" -eq 0 ] || fail "unit tests failed"

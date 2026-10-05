#!/usr/bin/env bash
# Usage: deploy-idle.sh <version>
# Starts the new version on the colour that is NOT live. Users don't see it yet.
source "$(dirname "$0")/common.sh"

version="${1:?usage: deploy-idle.sh <version>}"
ensure_network

live="$(active_color)"
target="$(other_color "$live")"   # none -> blue, blue -> green, green -> blue
container="$(app_container "$target")"

# Save for later stages (tests, switch, rollback).
mkdir -p "$STATE_DIR"
echo "$live" > "$STATE_DIR/live"
echo "$target" > "$STATE_DIR/target"
echo "$version" > "$STATE_DIR/version"

log "Live: $live  ->  deploying v$version to: $target"

docker rm -f "$container" >/dev/null 2>&1 || true
docker run -d \
  --name "$container" \
  --network "$NETWORK" \
  --network-alias "app-$target" \
  -e APP_VERSION="$version" \
  -e APP_COLOR="$target" \
  --restart unless-stopped \
  "$APP_IMAGE:$version" >/dev/null

wait_until_healthy "$container"
log "$container is healthy (not receiving user traffic yet)"

#!/usr/bin/env bash
# Usage: switch-traffic.sh <blue|green>
# Points nginx (the public entry point) at that colour, then checks it really answers.
# If the check fails, traffic goes straight back to the old colour.
source "$(dirname "$0")/common.sh"

target="${1:?usage: switch-traffic.sh <blue|green>}"
container_running "$(app_container "$target")" || fail "$(app_container "$target") is not running"

live="$(active_color)"

if [ "$live" = "none" ]; then
  log "First deploy: starting nginx on port $PUBLIC_PORT pointing at $target"
  docker rm -f "$NGINX_CONTAINER" >/dev/null 2>&1 || true
  docker run -d --name "$NGINX_CONTAINER" --network "$NETWORK" \
    -p "$PUBLIC_PORT:80" -e ACTIVE_COLOR="$target" --restart unless-stopped \
    "$NGINX_IMAGE" >/dev/null
  sleep 2
else
  log "Switching traffic: $live -> $target"
  docker exec "$NGINX_CONTAINER" switch-color "$target"
fi

log "Checking the public entry point"
for _ in $(seq 1 10); do
  body="$(docker exec "$NGINX_CONTAINER" wget -qO- http://127.0.0.1/health 2>/dev/null || true)"
  if echo "$body" | grep -Eq "\"color\": *\"$target\""; then
    log "Live traffic now served by $target: $body"
    exit 0
  fi
  sleep 1
done

if [ "$live" != "none" ]; then
  docker exec "$NGINX_CONTAINER" switch-color "$live" || true
fi
fail "$target did not answer through nginx; traffic kept on $live"

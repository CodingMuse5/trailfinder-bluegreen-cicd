#!/usr/bin/env bash
# Called by Jenkins when any stage fails.
# Makes sure users stay on the old (live) colour and removes the broken new container.
source "$(dirname "$0")/common.sh"

[ -f "$STATE_DIR/target" ] || { log "Nothing was deployed, nothing to roll back"; exit 0; }

live="$(cat "$STATE_DIR/live")"
target="$(cat "$STATE_DIR/target")"

log "ROLLBACK: keeping users on '$live', removing failed '$target'"

if [ "$live" != "none" ] && [ "$(active_color)" != "$live" ]; then
  docker exec "$NGINX_CONTAINER" switch-color "$live"
fi

# Safety net: never delete the container that is serving users.
if [ "$(active_color)" = "$target" ]; then
  fail "'$target' is still live, refusing to remove it. Check nginx manually."
fi
docker rm -f "$(app_container "$target")" >/dev/null 2>&1 || true
rm -rf "$STATE_DIR"
log "Rollback done. Live colour: $(active_color)"

#!/usr/bin/env bash
# Shows which colour is live and what's running.
source "$(dirname "$0")/common.sh"

echo "Live colour: $(active_color)"
for color in blue green; do
  name="$(app_container "$color")"
  if container_running "$name"; then
    version="$(docker exec "$name" printenv APP_VERSION 2>/dev/null || echo '?')"
    echo "  $color: running v$version"
  else
    echo "  $color: not running"
  fi
done
echo "App URL: http://localhost:$PUBLIC_PORT"

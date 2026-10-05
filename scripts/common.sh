#!/usr/bin/env bash
# Shared settings + helpers. Every other script does: source "$(dirname "$0")/common.sh"
set -euo pipefail

# Stop Git Bash on Windows from rewriting paths like /etc/nginx into C:/Program Files/Git/etc/nginx.
export MSYS_NO_PATHCONV=1

NETWORK="bg-net"
APP_IMAGE="trailfinder"
NGINX_IMAGE="trailfinder-nginx"
UITEST_IMAGE="trailfinder-uitests"
NGINX_CONTAINER="bg-nginx"
SELENIUM_CONTAINER="bg-selenium"
# Pinned on purpose: a different Chrome version can render fonts slightly differently
# and break the visual baselines.
SELENIUM_IMAGE="${SELENIUM_IMAGE:-selenium/standalone-chrome:4.25.0-20241010}"
PUBLIC_PORT="${PUBLIC_PORT:-8080}"
STATE_DIR=".deploy"

log() { printf '\n\033[1;36m==> %s\033[0m\n' "$*"; }
fail() { printf '\n\033[1;31mERROR: %s\033[0m\n' "$*" >&2; exit 1; }

app_container() { echo "bg-app-$1"; }

container_exists() { docker container inspect "$1" >/dev/null 2>&1; }

container_running() {
  [ "$(docker container inspect -f '{{.State.Running}}' "$1" 2>/dev/null)" = "true" ]
}

ensure_network() {
  docker network inspect "$NETWORK" >/dev/null 2>&1 || docker network create "$NETWORK" >/dev/null
}

# Which colour is getting user traffic right now: blue, green, or none (first ever deploy).
active_color() {
  if container_running "$NGINX_CONTAINER"; then
    docker exec "$NGINX_CONTAINER" cat /etc/nginx/active_color
  else
    echo "none"
  fi
}

other_color() { [ "$1" = "blue" ] && echo "green" || echo "blue"; }

wait_until_healthy() {
  local name="$1"
  for _ in $(seq 1 40); do
    local status
    status="$(docker container inspect -f '{{.State.Health.Status}}' "$name" 2>/dev/null || echo missing)"
    [ "$status" = "healthy" ] && return 0
    [ "$status" = "unhealthy" ] && break
    sleep 2
  done
  docker logs --tail 50 "$name" || true
  fail "$name did not become healthy"
}

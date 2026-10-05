#!/bin/sh
# Runs once when the nginx container starts (official image runs /docker-entrypoint.d/*.sh).
# Points nginx at the colour given in ACTIVE_COLOR (default: blue).
set -e

color="${ACTIVE_COLOR:-blue}"
if [ ! -f /etc/nginx/conf.d/upstream.inc ]; then
  printf 'upstream app_live { server app-%s:5000; }\n' "$color" > /etc/nginx/conf.d/upstream.inc
  echo "$color" > /etc/nginx/active_color
fi

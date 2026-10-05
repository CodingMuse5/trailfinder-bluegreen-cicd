#!/bin/sh
# Usage (inside the nginx container): switch-color blue|green
set -e

color="$1"
case "$color" in
  blue|green) ;;
  *) echo "usage: switch-color blue|green" >&2; exit 1 ;;
esac

conf=/etc/nginx/conf.d/upstream.inc
cp "$conf" "$conf.bak"
printf 'upstream app_live { server app-%s:5000; }\n' "$color" > "$conf"

# Never leave nginx with a broken config: test first, restore the old file if it fails.
if ! nginx -t 2>/dev/null; then
  echo "new config is invalid, keeping the old one" >&2
  mv "$conf.bak" "$conf"
  exit 1
fi

echo "$color" > /etc/nginx/active_color
nginx -s reload
echo "traffic now goes to $color"

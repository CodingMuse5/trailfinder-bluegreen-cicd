#!/usr/bin/env bash
# Runs the same steps as the Jenkins pipeline, from your own terminal (Git Bash).
# Handy for trying things before setting up Jenkins.
source "$(dirname "$0")/common.sh"

version="${1:-local-$(date +%H%M%S)}"
dir="$(dirname "$0")"
rm -rf "$STATE_DIR"

bash "$dir/unit-tests.sh"
bash "$dir/build.sh" "$version"
bash "$dir/deploy-idle.sh" "$version"
target="$(cat "$STATE_DIR/target")"

if bash "$dir/run-ui-tests.sh" "$target" && bash "$dir/switch-traffic.sh" "$target"; then
  log "SUCCESS: v$version is live on $target -> http://localhost:$PUBLIC_PORT"
else
  bash "$dir/rollback.sh"
  fail "Deploy of v$version failed and was rolled back"
fi

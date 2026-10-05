#!/usr/bin/env bash
# Takes fresh screenshots of the LIVE version and saves them as the new approved baselines.
# Run this when the site looks right, then commit tests/e2e/baselines/*.png.
source "$(dirname "$0")/common.sh"

live="$(active_color)"
[ "$live" != "none" ] || fail "Nothing is live yet. Run the pipeline (or scripts/local-deploy.sh) first."

UPDATE_BASELINES=1 bash "$(dirname "$0")/run-ui-tests.sh" "$live"

cp reports/ui/visual/current/*.png tests/e2e/baselines/
log "Baselines updated from '$live'. Now commit them:"
echo "  git add tests/e2e/baselines && git commit -m 'Update visual baselines'"

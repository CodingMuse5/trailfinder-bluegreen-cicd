#!/usr/bin/env bash
# Usage: build.sh <version>   -> builds trailfinder:<version>
source "$(dirname "$0")/common.sh"

version="${1:?usage: build.sh <version>}"

log "Building app image $APP_IMAGE:$version"
docker build --target runtime -t "$APP_IMAGE:$version" app

log "Building nginx image"
docker build -t "$NGINX_IMAGE" nginx

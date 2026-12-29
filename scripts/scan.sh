#!/usr/bin/env bash
set -eu
version=$1
shift
status=0
archive=$(mktemp)
trap 'rm -f "$archive"' EXIT
for image in "$@"; do
  tag="securegen-$image:$version"
  docker image inspect --format '{{.Id}}' "$tag"
  docker save "$tag" -o "$archive"
  docker run --rm -v "$archive:/image.tar:ro" -v trivy:/root/.cache/ aquasec/trivy:0.67.2 image --scanners vuln --severity CRITICAL --exit-code 1 --input /image.tar || status=1
done
exit "$status"

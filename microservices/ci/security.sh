#!/usr/bin/env bash
set -euo pipefail
tag=${1:?Provide the image tag built by this pipeline}
[[ "$tag" =~ ^[a-zA-Z0-9_.-]+$ ]] || { echo 'Invalid image tag' >&2; exit 2; }
scanner=aquasec/trivy:0.76.2
reports=microservices/reports/security
mkdir -p "$reports"
status=0
# Run sequentially: the cache DB is shared. Reports contain package findings,
# not runtime environment variables or Kubernetes Secret values.
for service in vote result worker; do
  echo "Scanning nt548/$service:$tag"
  if ! docker run --rm \
      -v /var/run/docker.sock:/var/run/docker.sock:ro \
      -v nt548-trivy-cache:/root/.cache/trivy \
      "$scanner" image --scanners vuln --image-src docker --timeout 10m \
      --format json --exit-code 0 "nt548/$service:$tag" \
      > "$reports/trivy-$service.json"; then
    echo "Scan failed for $service; deployment will be blocked." >&2
    status=1
    # Preserve stderr in Jenkins console; an invalid JSON report fails policy.
  fi
done
python3 microservices/ci/trivy-policy.py "$reports" || status=1
exit "$status"

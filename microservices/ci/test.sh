#!/usr/bin/env bash
set -euo pipefail
tag=${1:?Provide a test image tag}
mkdir -p microservices/reports
docker build --target test -t "nt548/vote-test:$tag" microservices/example-voting-app/vote \
  2>&1 | tee microservices/reports/vote-tests.txt
docker build --target test -t "nt548/result-test:$tag" microservices/example-voting-app/result \
  2>&1 | tee microservices/reports/result-tests.txt

#!/usr/bin/env bash
# Run in WSL from the repository root, after rebuilding Jenkins.
set -euo pipefail
cluster=nt548
config=microservices/k8s/kind.yaml
if ! command -v kind >/dev/null; then
  echo 'Install kind v0.33.0 in WSL before running this script.' >&2
  exit 1
fi
if ! kind get clusters | grep -qx "$cluster"; then
  kind create cluster --name "$cluster" --image kindest/node:v1.35.0 --config "$config" --wait 5m
else
  echo 'Reusing kind cluster nt548; existing port mappings must match kind.yaml.'
fi
jenkins=$(docker compose -f microservices/ci/compose.yaml ps -q jenkins)
if [[ -z "$jenkins" ]]; then
  echo 'Start the Jenkins Compose service first.' >&2
  exit 1
fi
if [[ $(docker inspect --format '{{if index .NetworkSettings.Networks "kind"}}yes{{else}}no{{end}}' "$jenkins") != yes ]]; then
  docker network connect kind "$jenkins"
fi
docker compose -f microservices/ci/compose.yaml exec -T jenkins bash -c \
  'set -eu; umask 077; mkdir -p /var/jenkins_home/.kube; kind get kubeconfig --name nt548 --internal > /var/jenkins_home/.kube/nt548; KUBECONFIG=/var/jenkins_home/.kube/nt548 kubectl get nodes'

#!/usr/bin/env bash
set -euo pipefail
tag=${1:?Provide the image tag built by this pipeline}
[[ "$tag" =~ ^[a-zA-Z0-9_.-]+$ ]] || { echo 'Invalid image tag' >&2; exit 2; }
export KUBECONFIG=/var/jenkins_home/.kube/nt548
namespace=nt548-voting
mkdir -p microservices/reports

diagnostics() {
  kubectl -n "$namespace" get pods -o wide || true
  kubectl -n "$namespace" get events --sort-by=.lastTimestamp | tail -40 || true
  for app in vote result worker db redis; do
    kubectl -n "$namespace" logs "deployment/$app" --tail=60 || true
  done
}
trap 'diagnostics' ERR

kubectl -n "$namespace" get secret voting-db -o name >/dev/null || {
  echo 'Configure the voting-db Kubernetes Secret first; see DATABASE_SECRETS.md.' >&2
  exit 1
}

kind load docker-image --name nt548 "nt548/vote:$tag" "nt548/result:$tag" "nt548/worker:$tag"
secret_version=$(kubectl -n "$namespace" get secret voting-db -o jsonpath='{.metadata.resourceVersion}')
python3 microservices/k8s/render.py "$tag" "$secret_version" > microservices/reports/deployment.json
kubectl create namespace "$namespace" --dry-run=client -o yaml | kubectl apply -f -
kubectl apply --dry-run=server -f microservices/reports/deployment.json
kubectl apply -f microservices/reports/deployment.json
for app in db redis vote result worker; do
  kubectl -n "$namespace" rollout status "deployment/$app" --timeout=300s
done

voter="ci-${tag}"
vote_pod=$(kubectl -n "$namespace" get pods -l "app=vote,nt548-build=$tag" -o json | python3 microservices/ci/select-pod.py)
db_pod=$(kubectl -n "$namespace" get pods -l app=db -o json | python3 microservices/ci/select-pod.py)
# EndpointSlice/kube-proxy updates may briefly lag behind rollout completion.
# A stable voter ID makes retrying the submission idempotent for the worker.
submitted=false
for attempt in $(seq 1 10); do
  if kubectl -n "$namespace" exec -i "$vote_pod" -- python - "$voter" \
      < microservices/ci/smoke.py > microservices/reports/http-smoke.txt 2>&1; then
    cat microservices/reports/http-smoke.txt
    submitted=true
    break
  fi
  sleep 2
done
if [[ "$submitted" != true ]]; then
  cat microservices/reports/http-smoke.txt >&2
  exit 1
fi
processed=false
for attempt in $(seq 1 60); do
  actual=$(kubectl -n "$namespace" exec "$db_pod" -- \
    psql -U postgres -d postgres -tAc "SELECT vote FROM votes WHERE id = '$voter'" 2>/dev/null || true)
  if [[ "$actual" == a ]]; then
    processed=true
    break
  fi
  sleep 2
done
if [[ "$processed" != true ]]; then
  echo 'FAIL: submitted vote did not reach PostgreSQL through Redis and worker.' >&2
  exit 1
fi
kubectl -n "$namespace" exec -i "$vote_pod" -- python - --scores < microservices/ci/smoke.py
kubectl -n "$namespace" get deployment,pods,svc -o wide | tee microservices/reports/kubernetes.txt
echo 'PASS: vote -> Redis -> worker -> PostgreSQL -> result Socket.IO scores.' | tee microservices/reports/smoke.txt
echo 'Open vote http://localhost:8083 and result http://localhost:8084'

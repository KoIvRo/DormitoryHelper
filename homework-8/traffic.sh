#!/usr/bin/env bash
set -euo pipefail
MODE="${1:-default}"
case "$MODE" in default|beta|mixed) ;; *) echo 'Usage: traffic.sh [default|beta|mixed]' >&2; exit 2;; esac
SVC="$(kubectl get svc -n envoy-gateway-system -o name | sed -n 's@^service/\(envoy-default-eg-[^ ]*\)$@\1@p' | head -1)"
[[ -n "$SVC" ]] || { echo 'Envoy Gateway service not found' >&2; exit 1; }
kubectl port-forward -n envoy-gateway-system "svc/$SVC" 18888:80 >/tmp/dh-gateway-port-forward.log 2>&1 &
PF=$!
trap 'kill "$PF" 2>/dev/null || true' EXIT
sleep 2
n=0
while true; do
  headers=()
  if [[ "$MODE" == beta ]] || { [[ "$MODE" == mixed ]] && (( n % 2 == 1 )); }; then
    headers=(-H 'x-user-group: beta')
  fi
  response="$(curl -fsS --max-time 3 "${headers[@]}" http://127.0.0.1:18888/version 2>/dev/null || printf 'REQUEST_ERROR')"
  printf '%s %s %s\n' "$(date +%H:%M:%S)" "$MODE" "$response"
  ((n+=1))
  sleep 0.1
done

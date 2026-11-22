#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
kubectl create configmap grafana-dashboard-dh-deploy \
  -n monitoring --from-file=dh-deploy.json=homework-8/dashboard.json \
  --dry-run=client -o yaml \
  | kubectl label --local -f - grafana_dashboard=1 -o yaml \
  | kubectl annotate --local -f - grafana_folder=DormitoryHelper -o yaml \
  | kubectl apply -f -

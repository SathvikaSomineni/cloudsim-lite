#!/usr/bin/env bash
# Build the image and deploy everything to the current kubectl context
# (designed for minikube; see the README for AWS/EKS notes).
set -euo pipefail
cd "$(dirname "$0")/.."

IMAGE="${IMAGE:-cloudsim-lite:latest}"

echo "Building image $IMAGE..."
docker build -t "$IMAGE" .

if command -v minikube >/dev/null 2>&1; then
  echo "Loading image into minikube..."
  minikube image load "$IMAGE"
fi

echo "Applying manifests..."
kubectl apply -f k8s/dynamodb-local.yaml
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
kubectl apply -f k8s/hpa.yaml

kubectl rollout status deployment/cloudsim-api --timeout=120s
echo "Done. Try: kubectl port-forward svc/cloudsim-api 8080:80  then  scripts/smoke_test.sh http://localhost:8080"

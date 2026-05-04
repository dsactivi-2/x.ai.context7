#!/bin/bash
set -e

NAMESPACE=${K8S_NAMESPACE:-production}
IMAGE_TAG=${DOCKER_TAG:-latest}
REGISTRY=${DOCKER_REGISTRY:-your-registry.com}
IMAGE=${DOCKER_IMAGE:-xai-telesales-agent}

echo "Deploying xAI Telesales Agent"
echo "Namespace: $NAMESPACE"
echo "Image: $REGISTRY/$IMAGE:$IMAGE_TAG"

kubectl create namespace "$NAMESPACE" --dry-run=client -o yaml | kubectl apply -f -

kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/secret.yaml
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
kubectl apply -f k8s/hpa.yaml

kubectl set image deployment/xai-telesales-agent agent="$REGISTRY/$IMAGE:$IMAGE_TAG" -n "$NAMESPACE"
kubectl rollout status deployment/xai-telesales-agent -n "$NAMESPACE" --timeout=5m

kubectl get pods -n "$NAMESPACE" -l app=xai-telesales-agent


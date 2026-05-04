#!/bin/bash
set -e

REGISTRY=${DOCKER_REGISTRY:-your-registry.com}
IMAGE=${DOCKER_IMAGE:-xai-telesales-agent}
TAG=${DOCKER_TAG:-latest}
FULL_IMAGE="$REGISTRY/$IMAGE:$TAG"

echo "Building Docker image: $FULL_IMAGE"

docker build -f docker/Dockerfile -t "$FULL_IMAGE" -t "$REGISTRY/$IMAGE:latest" .

echo "Build successful"


#!/bin/bash
set -e

REGISTRY=${DOCKER_REGISTRY:-your-registry.com}
IMAGE=${DOCKER_IMAGE:-xai-telesales-agent}
TAG=${DOCKER_TAG:-latest}
FULL_IMAGE="$REGISTRY/$IMAGE:$TAG"

echo "Pushing image: $FULL_IMAGE"

docker push "$FULL_IMAGE"
docker push "$REGISTRY/$IMAGE:latest"

echo "Push successful"


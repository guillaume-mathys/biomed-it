#!/usr/bin/env bash
# Scanne les images du docker-compose et echoue si une faille
# critique corrigeable n'est pas acceptee dans .trivyignore
set -euo pipefail

# Trivy 0.77.0
TRIVY="aquasec/trivy@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36"
images=$(docker compose config --images)
resultat=0

for image in $images; do
  echo "=== $image"
  docker run --rm \
    -v trivy-cache:/root/.cache/ \
    -v "$PWD/.trivyignore:/.trivyignore:ro" \
    "$TRIVY" image --quiet --scanners vuln \
    --severity CRITICAL --ignore-unfixed \
    --ignorefile /.trivyignore \
    --exit-code 1 --timeout 15m "$image" || resultat=1
done

exit $resultat

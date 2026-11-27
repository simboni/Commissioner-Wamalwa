#!/bin/sh
# Rebuild the site on the server without installing anything on it:
# runs the generator in a throwaway Python container, writes /srv/wamalwa/dist.
set -e
cd "$(dirname "$0")/.."
git pull --ff-only
docker run --rm -v "$PWD":/w -w /w python:3.11-slim \
  sh -c "pip install -q --root-user-action=ignore -r requirements.txt && python src/build.py"
echo "Built. Pages are in $PWD/dist"

# Run from repo/docker folder (PowerShell)
# This runs the one-shot init container to set ownership on Loki volumes, then starts the stack.

docker compose run --rm --profile init loki-init
# Start rest of stack
docker compose up -d

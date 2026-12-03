#!/usr/bin/env bash
# Build the consolidated techlib container on this workstation for linux/amd64, stream it into the
# Leaseweb VPS, and recreate the stack from the loaded image.
#
# Why not CI: GitHub is repo storage only (owner decision, 2026-11-16) — its Actions quota is
# exhausted, so `images.yml` no longer runs and ghcr.io is out of the deploy path. This is the
# mygis runbook (AGENT-PLAYBOOK §3) applied to techlib: build here, `vps load`, `vps up`.
#
# The live stack is ONE container (`techlib-app-1`) built from `deploy/docker/Dockerfile.frontend`
# and tagged `127.0.0.1:5000/hilir-techlib:latest`, exactly what `/srv/hilir/techlib` references.
# `Dockerfile.backend` is the retired split-era artifact and is not built here.
#
# Usage:
#   deploy/local-images.sh                 # build, ship, activate, gate
#   deploy/local-images.sh --build-only    # build locally, stop before the transfer
#   deploy/local-images.sh --ship-only     # transfer the image already built here
#   deploy/local-images.sh --dry-run       # print every step, touch nothing
#
# The VPS must never build this (the image bakes the corpus and warms the fastembed model);
# arm64 → amd64 emulation here is slow on a cold cache, which is the price of no registry.
#
# Rollback: the shared `vps` script records the outgoing image id but never tags it, and the agent
# cannot `docker tag` on the box (sudo is `vps *` only) — so this script banks the previous local
# image under `:rollback` and ships that tag too. After a ship the box holds
# `:latest` = new and `:rollback` = previous. Revert from here with
#   docker tag 127.0.0.1:5000/hilir-techlib:rollback 127.0.0.1:5000/hilir-techlib:latest
#   deploy/local-images.sh --ship-only
# or on the box, as the owner:
#   sudo docker tag 127.0.0.1:5000/hilir-techlib:rollback 127.0.0.1:5000/hilir-techlib:latest
#   sudo vps up techlib
set -euo pipefail

cd "$(dirname "$0")/.." || exit 1

SSH_HOST=${SSH_HOST:-agent@100.125.84.102}
SSH_KEY=${SSH_KEY:-$HOME/.ssh/agent_dsh}
STACK=${STACK:-techlib}
PLATFORM=${PLATFORM:-linux/amd64}
IMAGE=${IMAGE:-127.0.0.1:5000/hilir-techlib:latest}
ROLLBACK="${IMAGE%:latest}:rollback"

DO_BUILD=1
DO_SHIP=1
DRY_RUN=0
for arg in "$@"; do
  case "$arg" in
    --build-only) DO_SHIP=0 ;;
    --ship-only) DO_BUILD=0 ;;
    --dry-run) DRY_RUN=1 ;;
    -h|--help) sed -n '2,29p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown flag: $arg (see --help)" >&2; exit 2 ;;
  esac
done

run() {
  if [ "$DRY_RUN" = 1 ]; then
    printf 'DRY  %s\n' "$*"
  else
    printf '+ %s\n' "$*"
    "$@"
  fi
}

# Remote steps run through ssh so the local `run` helper can echo them in a dry run; the payload
# is a single quoted string because `sudo vps` is the only sudo verb allowlisted on the box.
remote() {
  local cmd=$1
  if [ "$DRY_RUN" = 1 ]; then
    printf 'DRY  ssh %s %s\n' "$SSH_HOST" "$cmd"
  else
    printf '+ ssh %s %s\n' "$SSH_HOST" "$cmd"
    ssh -i "$SSH_KEY" -o BatchMode=yes "$SSH_HOST" "$cmd"
  fi
}

say() { printf '\n=== %s\n' "$*"; }

say "preflight"
command -v docker >/dev/null || { echo "docker not found" >&2; exit 1; }
if [ "$DRY_RUN" = 0 ]; then
  docker info >/dev/null 2>&1 || { echo "docker daemon not answering" >&2; exit 1; }
  docker buildx version >/dev/null 2>&1 || { echo "buildx missing (need amd64 builds on arm64)" >&2; exit 1; }
  ssh -i "$SSH_KEY" -o BatchMode=yes -o ConnectTimeout=10 "$SSH_HOST" true \
    || { echo "cannot ssh to $SSH_HOST with $SSH_KEY" >&2; exit 1; }
  used=$(ssh -i "$SSH_KEY" -o BatchMode=yes "$SSH_HOST" "df -P / | awk 'NR==2{print \$5}'" | tr -d '%')
  printf 'VPS / used: %s%%\n' "$used"
  if [ "$used" -ge 90 ]; then
    echo "warning: VPS disk at ${used}% — free space before shipping (ask the owner for a prune list)" >&2
  fi
fi

# Bank the image currently tagged :latest as the rollback point before the build replaces it.
BANKED=0
if [ "$DO_BUILD" = 1 ]; then
  say "bank rollback point"
  if [ "$DRY_RUN" = 1 ]; then
    printf 'DRY  docker tag %s %s\n' "$IMAGE" "$ROLLBACK"
  elif docker image inspect "$IMAGE" >/dev/null 2>&1; then
    docker tag "$IMAGE" "$ROLLBACK"
    BANKED=1
    printf 'banked %s\n' "$ROLLBACK"
  else
    echo "warning: $IMAGE not built here yet — no rollback image, this ship is one-way" >&2
  fi
fi

if [ "$DO_BUILD" = 1 ]; then
  say "build (platform $PLATFORM, tag the VPS compose references)"
  # --load keeps a single-platform docker-format image in the local store so `docker save` works.
  # --provenance/--sbom off: attestation manifests break the remote `docker load`.
  run docker buildx build --platform "$PLATFORM" --provenance=false --sbom=false --load \
    -f deploy/docker/Dockerfile.frontend -t "$IMAGE" .
fi

if [ "$DO_SHIP" = 1 ]; then
  say "ship the image (and the rollback tag when banked), then recreate from local images"
  SAVE_REFS=("$IMAGE")
  if [ "$DRY_RUN" = 1 ] || [ "$BANKED" = 1 ] || docker image inspect "$ROLLBACK" >/dev/null 2>&1; then
    SAVE_REFS+=("$ROLLBACK")
  fi
  if [ "$DRY_RUN" = 1 ]; then
    printf 'DRY  docker save %s | gzip -1 | ssh %s %q\n' "${SAVE_REFS[*]}" "$SSH_HOST" 'gunzip | sudo vps load'
  else
    docker save "${SAVE_REFS[@]}" | gzip -1 \
      | ssh -i "$SSH_KEY" "$SSH_HOST" 'gunzip | sudo vps load'
  fi
  remote "sudo vps up $STACK"

  say "gate"
  remote "sudo vps status"
  remote "sudo vps health"
  remote "tail -n 6 /var/log/vps-deploy.log"

  cat <<'EOF'

Report these in the conversation:
  1. digest of what went in (from /var/log/vps-deploy.log above),
  2. `vps status`: techlib-app-1 and hilir-postgres-1 both Up (healthy),
  3. the rollback command — the box now holds :latest (new) and :rollback (previous):
       on the box, as the owner:
         sudo docker tag 127.0.0.1:5000/hilir-techlib:rollback 127.0.0.1:5000/hilir-techlib:latest
         sudo vps up techlib
       from here:
         docker tag 127.0.0.1:5000/hilir-techlib:rollback 127.0.0.1:5000/hilir-techlib:latest
         ./deploy/local-images.sh --ship-only
  4. live checks: techlib.hilir.app/ → 303, PRM → 200, POST /mcp without a token → 401.
EOF
fi

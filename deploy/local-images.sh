#!/usr/bin/env bash
# Build the consolidated techlib container on this workstation for linux/amd64, copy it into the
# Leaseweb VPS, and recreate the stack from the loaded image.
#
# Why not CI: GitHub is repo storage only (owner decision, 2026-11-16) — its Actions quota is
# exhausted, so no workflow builds images and ghcr.io is out of the deploy path. This is the
# mygis runbook (AGENT-PLAYBOOK §3) applied to techlib: build here, `vps load`, `vps up`.
#
# The live stack is ONE container (`techlib-app-1`) built from `deploy/docker/Dockerfile.frontend`
# and tagged `127.0.0.1:5000/hilir-techlib:latest`, exactly what `/srv/hilir/techlib` references.
# There is no separate backend image: the one container serves both aliases.
#
# Usage:
#   deploy/local-images.sh                 # build, ship, activate, gate
#   deploy/local-images.sh --build-only    # build locally, stop before the transfer
#   deploy/local-images.sh --ship-only     # transfer the image already built here
#   deploy/local-images.sh --dry-run       # print every step, touch nothing
#
# A build refuses a dirty worktree (`git status --porcelain`): the image bakes the whole
# repository, so an uncommitted file would ship untraceably. Commit or stash first. The
# image carries the Git SHA both as a label (org.opencontainers.image.revision) and as a
# local tag (`<repo>:<sha>`), so what was built can be traced back to one commit.
#
# The VPS must never build this (the image bakes the corpus and warms the fastembed model);
# arm64 → amd64 emulation here is slow on a cold cache, which is the price of no registry.
#
# Transfer: `docker save` to a local tar.gz, `scp` to the box, `sha256sum -c` there, then
# `sudo vps load < tar`; the local and remote copies are deleted afterwards.
#
# Rollback: `sudo vps up` on Leaseweb auto-tags the outgoing running image as `:rollback`
# before activating the new one, so the box always holds `:latest` (new) and `:rollback`
# (previous) without the workstation keeping the old image. Revert on the box, as the owner:
#   sudo docker tag 127.0.0.1:5000/hilir-techlib:rollback 127.0.0.1:5000/hilir-techlib:latest
#   sudo vps up techlib
set -euo pipefail

cd "$(dirname "$0")/.." || exit 1

SSH_HOST=${SSH_HOST:-agent@100.125.84.102}
SSH_KEY=${SSH_KEY:-$HOME/.ssh/agent_dsh}
STACK=${STACK:-techlib}
PLATFORM=${PLATFORM:-linux/amd64}
IMAGE=${IMAGE:-127.0.0.1:5000/hilir-techlib:latest}
GIT_SHA=$(git rev-parse --short=12 HEAD 2>/dev/null || echo unknown)
SHA_IMAGE="${IMAGE%:latest}:${GIT_SHA}"
TARBALL=${TARBALL:-/tmp/hilir-techlib-${GIT_SHA}.tar.gz}
REMOTE_TARBALL="/tmp/hilir-techlib-${GIT_SHA}.tar.gz"

cleanup() { rm -f "$TARBALL"; }
trap cleanup EXIT

DO_BUILD=1
DO_SHIP=1
DRY_RUN=0
for arg in "$@"; do
  case "$arg" in
    --build-only) DO_SHIP=0 ;;
    --ship-only) DO_BUILD=0 ;;
    --dry-run) DRY_RUN=1 ;;
    -h|--help) awk 'NR>1 && /^set -euo pipefail/{exit} NR>1{sub(/^# ?/,""); print}' "$0"; exit 0 ;;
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

sha256() {
  if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | awk '{print $1}'
  else shasum -a 256 "$1" | awk '{print $1}'; fi
}

say "preflight"
command -v docker >/dev/null || { echo "docker not found" >&2; exit 1; }
command -v scp >/dev/null || { echo "scp not found (needed to copy the image)" >&2; exit 1; }
if [ "$DO_BUILD" = 1 ]; then
  dirty=$(git status --porcelain)
  if [ -n "$dirty" ]; then
    if [ "$DRY_RUN" = 1 ]; then
      echo "warning: worktree is dirty; a real build would refuse:" >&2
      printf '%s\n' "$dirty" >&2
    else
      echo "refusing to build from a dirty worktree (the image bakes the repo; commit or stash first):" >&2
      printf '%s\n' "$dirty" >&2
      exit 1
    fi
  fi
fi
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

if [ "$DO_BUILD" = 1 ]; then
  say "build (platform $PLATFORM, tag the VPS compose references)"
  # Seed the gitignored model cache from the workstation's fastembed cache when present, so a
  # build is offline and cannot trip HuggingFace's anonymous rate limit (the image warms the
  # same model under /app/.cache/fastembed).
  if [ "$DRY_RUN" = 0 ] && [ -d /tmp/fastembed_cache ]; then
    mkdir -p vendor/fastembed-cache
    find vendor/fastembed-cache -mindepth 1 ! -name .keep -exec rm -rf {} +
    cp -a /tmp/fastembed_cache/. vendor/fastembed-cache/
  fi
  # --load keeps a single-platform docker-format image in the local store so `docker save` works.
  # --provenance/--sbom off: attestation manifests break the remote `docker load`.
  run docker buildx build --platform "$PLATFORM" --provenance=false --sbom=false --load \
    --label "org.opencontainers.image.revision=$GIT_SHA" \
    --label "org.opencontainers.image.source=https://github.com/tenunan-dev/hilir-tech-library" \
    -f deploy/docker/Dockerfile.frontend -t "$IMAGE" -t "$SHA_IMAGE" .
fi

if [ "$DO_SHIP" = 1 ]; then
  say "ship the image, then recreate from local images"
  if [ "$DRY_RUN" = 1 ]; then
    printf 'DRY  docker save %s | gzip -1 > %s\n' "$IMAGE" "$TARBALL"
    printf 'DRY  scp -i %s %s %s:%s\n' "$SSH_KEY" "$TARBALL" "$SSH_HOST" "$REMOTE_TARBALL"
    printf 'DRY  ssh %s printf "<sha256>  %s\\n" | sha256sum -c -\n' "$SSH_HOST" "$REMOTE_TARBALL"
    printf 'DRY  ssh %s sudo vps load < %s; rm -f %s\n' "$SSH_HOST" "$REMOTE_TARBALL" "$REMOTE_TARBALL"
  else
    docker save "$IMAGE" | gzip -1 > "$TARBALL"
    SUM=$(sha256 "$TARBALL")
    printf 'sha256 %s  %s\n' "$SUM" "$TARBALL"
    scp -i "$SSH_KEY" -o BatchMode=yes "$TARBALL" "$SSH_HOST:$REMOTE_TARBALL"
    remote "printf '%s  %s\n' '$SUM' '$REMOTE_TARBALL' | sha256sum -c -"
    remote "sudo vps load < $REMOTE_TARBALL; rc=\$?; rm -f $REMOTE_TARBALL; exit \$rc"
  fi
  remote "sudo vps up $STACK"

  say "gate"
  remote "sudo vps status"
  remote "sudo vps health"
  remote "tail -n 6 /var/log/vps-deploy.log"

  cat <<'EOF'

Report these in the conversation:
  1. the Git SHA shipped (label org.opencontainers.image.revision) and the digest of what
     went in (from /var/log/vps-deploy.log above),
  2. `vps status`: techlib-app-1 and hilir-postgres-1 both Up (healthy),
  3. the rollback command — the box now holds :latest (new) and :rollback (previous),
     auto-tagged from the running container by `vps up`; revert on the box, as the owner:
       sudo docker tag 127.0.0.1:5000/hilir-techlib:rollback 127.0.0.1:5000/hilir-techlib:latest
       sudo vps up techlib
  4. live checks: techlib.hilir.app/ → 303, PRM → 200, POST /mcp without a token → 401.
EOF
fi

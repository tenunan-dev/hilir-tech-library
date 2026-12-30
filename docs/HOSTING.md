# Hosting the Technology Library

*CURRENT STATE — 2026-12-30. This section is authoritative. Superseded pre-Phase-4 hosting
material is in git history and must not be followed. Auth rules: `docs/AUTH.md`; estate record:
`hilir-access/docs/STATUS.md`.*

## Topology (post Phase 4 + container-on-VPS)

| Piece | Where | Public route | Notes |
|---|---|---|---|
| UI Worker | `og-tech-library-ui` (`deploy/frontend`) | `techlib.hilir.app` (UI + sign-in via Access, PKCE client `techlib`) | session cookies; forwards the bearer inward |
| API Worker | `og-tech-library-api` (deploy/backend) | `techlib-api.hilir.app` — **the MCP + REST door** | `machineGate`: Access JWT (aud = registered origins) or person key (RFC 7662, client `techlib-api` `afRPzPMPgvTxROtxPODjFLeKCkbKJxEz`) |
| Consolidated container | **Leaseweb VPS `100.125.84.102`** (`leaseweb-vps`), `/srv/hilir/techlib` (`techlib-app-1`, image `127.0.0.1:5000/hilir-techlib:latest`, aliases `techlib-ui` + `techlib-api` on `hilir-edge`; compose limit `2 CPU / 2048 MiB`) | only via Workers + loopback Caddy (`techlib-origin.hilir.app`, `ORIGIN_TOKEN`) via Tunnel `hilir-leaseweb` | container re-verifies the bearer (PyJWT, EdDSA), reads roles from `library.account` on `hilir-postgres-1`, and warms one persistent local `fastembed` query model under `/app/.cache/fastembed` |
| Access | `access.hilir.app` (sibling repo) | — | identity + keys |

Header between Worker and container: `x-origin-token` (Caddy gate). The containers read
`DATABASE_URL`/`USER_STORE_URL` from their own compose env — the per-request
`x-user-store-dsn` header was retired 2026-11-07 (a credential in a request header is not an
acceptable pattern; the container has held the same value in `.env` all along). A key that
arrives in `x-api-key` is re-attached as `Authorization: Bearer` by the API Worker (Power
Automate API-Key shape).

## Public surface

- MCP: `POST https://techlib-api.hilir.app/mcp` (Streamable HTTP, stateless — one-shot
  `tools/call` works; PRM served anonymously) and the minimal 2-tool Copilot Studio profile
  `POST https://techlib-api.hilir.app/mcp/copilot` (`techlib_tools` + `techlib_call`; all 32 tools
  and complete results reachable; same bearer/`x-api-key` gate).
- REST: `/api/search`, `/api/technologies`, `/api/vendors`, `/api/equipment`, `/api/stats`, …
  (full list: `https://techlib-api.hilir.app/api/openapi.json`).
- Power Automate connector: `https://access.hilir.app/connectors/techlib.swagger.json`.
- Estate keys are **unlimited by design** (the apiKey plugin's silent 10/day default denied
  real agents after one session — fixed 2026-11-06 at Access). Headers accepted:
  `Authorization: Bearer <key>` and `x-api-key: <key>`.

## How to publish

Workers (from this laptop). **The live pair is `deploy/frontend` (`og-tech-library-ui`,
`techlib.hilir.app`) + `deploy/backend` (`og-tech-library-api`, `techlib-api.hilir.app`) —
verified live 2026-11-20.**

```bash
cd ".../hilir-tech-library/deploy/frontend" && npx wrangler deploy
cd ".../hilir-tech-library/deploy/backend"  && npx wrangler deploy
```

Containers (**Mini PC build → VPS load**, 2026-11-16; one image since 2026-11-29). GitHub is
repo storage only (owner policy, decision #48): there are no Actions workflows, and ghcr is out of
the deploy path. The consolidated image is built here for `linux/amd64` with the tag
the VPS compose references, then copied in and activated from the local image:

```bash
deploy/local-images.sh            # build → docker save | gzip → scp → sha256sum -c → sudo vps load → sudo vps up techlib → gate
```

The build is native on x86_64 and emulated on arm64; the VPS must never build it (the image bakes
the corpus and warms the fastembed model, and the container holds 2 CPU / 2048 MiB). Before building,
`deploy/local-images.sh` seeds the gitignored `vendor/fastembed-cache` from `/tmp/fastembed_cache` when
present so the model warm step is offline and cannot hit HuggingFace's anonymous rate limit. Read the
script's header for `--build-only` / `--ship-only` / `--dry-run`. Activate with `sudo vps up techlib`,
never `sudo vps deploy techlib`: `deploy` pulls `:latest` from a registry and would overwrite what was
loaded.

**VPS operations follow the owner's agent playbook**
(`~/VibeProject/VPS Control/operations/AGENT-PLAYBOOK.md`): agents connect with
`ssh -i ~/.ssh/agent_dsh agent@100.125.84.102` (Leaseweb; the OVH box `15.235.248.33` is retained
for rollback), and the only sudo verb on the box is `vps *` —

```bash
deploy/local-images.sh                     # build, load, `sudo vps up techlib`, gate
ssh -i ~/.ssh/agent_dsh agent@100.125.84.102 "sudo vps status && sudo vps health"
```

**EXPECT** `techlib-app-1` and `hilir-postgres-1` Up (healthy), then report the pulled digest (from
`/var/log/vps-deploy.log`) and the rollback command (playbook §4). The pre-playbook path (raw
`docker compose pull` over the `mygis_deploy` key) is superseded: agents are not in the docker group
and sudo is allowlisted to `vps *`.

### Image inventory and retention (updated 2026-12-30)

The app keeps exactly two tagged images: `:latest` and `:rollback`. On Leaseweb the running image is
`70aafc34eca3` — digest `sha256:70aafc34eca3fac70644ba42c8b0ff53bc5a5478b2fe87a794b223687f9a82b9`,
revision `08e7a1c619b5` (image 1.4 GB, including the persistent fastembed model cache) — and the
revert target is `:rollback` `57507de29898`. Runtime footprint figures (cgroup anon/file/peak per
container) are in [RUNTIME-USAGE.md](RUNTIME-USAGE.md); the 2026-12-09 sample predates the 2 GiB limit.

Retention rule: the Leaseweb pair is protected — `:latest` is production and `:rollback` is the
documented revert — and nothing else for this app is stored there. The two dangling local builds
are safe to delete. Since 2026-12-08 `vps up` on Leaseweb auto-tags the outgoing running image as
`:rollback`, and `deploy/local-images.sh` neither banks nor ships a rollback tag: shipping a stale
workstation `:rollback` could overwrite the box's real revert target.

Box-wide state on 2026-12-09 (`sudo vps disk`): root filesystem 44% used with 106 GB free;
Docker holds 26 images (18 active), 24.99 GB in total with 8.177 GB reclaimable, including a
3.69 GB dangling image from 5 days earlier. Earlier counts (52 images, 22.33 GB reclaimable,
55% root on 2026-12-07) are superseded. Inspect images with `sudo vps disk` (read-only:
`docker system df`, the 15 largest images, volumes, containerd layers). A full `docker images` census is not available to an agent, because
sudo on the box is allowlisted to `vps *` and the `vps` script has no image-list verb.

Data changes need none of this: `tools/build.py` → `agent/library.py build` →
`agent/embed.py --incremental` → `tools/load_postgres.py` publishes to the container over
`hilir-postgres-1` in minutes, with no deploy. The three publish paths and their gates:
[DEVELOPMENT.md](DEVELOPMENT.md) §5.

Tests for the API door: `cd deploy/backend && npm test` (runs
`deploy/backend/tests/machine-gate.test.ts` — the RFC 9728/6750 challenge shape, the
`AUDIENCE` list parse, and the container-hop header shaping: the retired DSN header and any
client `x-api-key` are dropped, a verified estate key is re-attached as Bearer. The suite
was unrunnable as committed until 2026-11-20 — its import needed an explicit `.ts`
extension under plain `node --test`).

## After deploying — the 60-second verification

```bash
curl -s -o /dev/null -w "%{http_code}\n" https://techlib-api.hilir.app/.well-known/oauth-protected-resource   # 200
curl -s -D- -o /dev/null -X POST https://techlib-api.hilir.app/mcp -H "content-type: application/json" -d '{}' | grep -i www-authenticate   # challenge, no error member
curl -s -o /dev/null -w "%{http_code}\n" -X POST https://techlib-api.hilir.app/mcp -H "authorization: Bearer wrong" -H "content-type: application/json" -d '{}'   # 401
```

Secrets on the Workers: `ORIGIN_TOKEN`, `DATABASE_URL`, `USER_STORE_URL` (frontend),
`HILIR_CLIENT_SECRET` (backend — the techlib-api introspection client; frontend — the OIDC code exchange). The container gets
`HILIR_CLIENT_ID/HILIR_CLIENT_SECRET` from `/srv/hilir/techlib/.env` (owner-written) for its
own key introspection.

Superseded hosting notes are in git history.

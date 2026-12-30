# AGENTS.md — `hilir-tech-library` (`techlib`)

Single source of truth for any AI coding agent or engineer taking over **`hilir-tech-library`**.

## 1. Overview & Live Deployment
- **Purpose:** O&G Technologies Library — searchable catalog, equipment/vendor specs, and vector RAG (Web UI + REST + MCP).
- **Live URLs:** `https://techlib.hilir.app` (Web UI) · `https://techlib-api.hilir.app` (REST/MCP)
- **GitHub Repo:** `tenunan-dev/hilir-tech-library` (branch `main`)
- **Runtime Host:** Hybrid — two live Cloudflare Workers (`og-tech-library-ui`, `og-tech-library-api`) → `techlib-origin.hilir.app` (`X-Origin-Token`) → **consolidated single container** `techlib-app-1` on Leaseweb (`100.125.84.102`) → self-hosted `hilir-postgres-1` (`pgvector/pg18`, `techlib` DB).

## 2. Current Architecture
- **Consolidated Container (`techlib-app-1`):** Built from `deploy/docker/Dockerfile.frontend` (`127.0.0.1:5000/hilir-techlib:latest`) with `LIBRARY_WEB=on`, serving both `techlib-ui` and `techlib-api` Docker aliases on `hilir-edge`.
- **Auth (`agent/auth.py`):** Delegates JWT/JWKS (multi-audience `techlib.hilir.app,techlib-api.hilir.app`) and RFC 7662 introspection to vendored `hilir_auth` wheel (`vendor/hilir_auth-0.1.0-py3-none-any.whl`, exported via `agent/export_public.py`).
- **Database (`hilir-postgres-1`, `techlib`):** `og` schema (`og_mcp_read` `SELECT`-only) + `library` schema (`library_app` RW for accounts/roles); Neon is **retired**.
- **History:** superseded plans and session logs live in git history; the working tree holds current documentation only.

## 3. Auth & Scope Contract
- **User/Agent Scope:** `catalog:read` (in `PERSON_SCOPES`).
- **App Admin Role:** Stored in `library.account.role` (`"admin"` required for `/admin` account management; Access `admin` alone does not grant techlib admin).
- **Env Vars (names only, in `/mnt/vault/secrets/techlib.env`):** `DATABASE_URL`, `USER_STORE_URL`, `HILIR_CLIENT_ID`, `HILIR_CLIENT_SECRET`, `HILIR_AUDIENCE`, `HILIR_ISSUER`.

## 4. Local Dev, Test & Deploy (Mini PC)
```bash
.venv/bin/python -m pytest tests/test_server_http.py tests/test_web.py -q
deploy/local-images.sh            # build amd64 image → scp → sha256sum -c → sudo vps load → sudo vps up techlib → gate
ssh -i ~/.ssh/agent_dsh agent@100.125.84.102 'sudo /usr/local/bin/vps status'
```
- **Data publish (no deploy):** build the index and embeddings locally, then run `tools/load_postgres.py --embeddings sqlite` with the owner DSN read transiently from the VPS vault via the `deploy` key (`ssh leaseweb-vps`); never write that DSN to disk or a commit. See `docs/DEVELOPMENT.md` §5a.
- **Verify Live:** `curl -sS -o /dev/null -w '%{http_code}\n' https://techlib.hilir.app/` (`303`), `curl -sS https://techlib-api.hilir.app/.well-known/oauth-protected-resource` (`200`), `POST https://techlib-api.hilir.app/mcp` without auth (`401`).

## 5. Multi-Agent Rules
- **No GitHub CI or deployments:** Do not configure or run anything on GitHub Actions (no CI, tests, builds, scheduled jobs, releases, or deployments). GitHub is strictly for code and docs repository storage only — all builds, tests, verification checks, and deployments run directly from the Mini PC.
- Follow guardrails `G-01`–`G-08`; never commit `catalog/.DS_Store`; every collected document's text is served (licence and reuse_level are labels, a human decides publication); see `tenunan-dev/leaseweb-vps` for Postgres & DR.

## Deployment & Tagging Hygiene (2026-12-08)
- `deploy/local-images.sh` refuses a dirty worktree, tags/labels the image with the Git SHA (`org.opencontainers.image.revision`), and ships with `scp` + `sha256sum -c` + remote `/tmp` cleanup instead of a streamed `docker save | ssh`. On Leaseweb, `vps up` auto-tags `:rollback` from the running container, so the script neither banks nor ships a rollback tag.

## Multi-Agent Handoff Protocol
- **On Start:** Read this file + `docs/CURRENT-ARCHITECTURE.md`, run `git status` and `git log -n 5 --oneline`, and verify baseline tests (plus `vps status` if touching VPS infra) before editing.
- **Before Finishing:** (1) run tests & verify live health if deployed, (2) update `AGENTS.md` / `docs/CURRENT-ARCHITECTURE.md` **in place** if architecture, env var names, scopes, or commands changed (never create dated `HANDOFF-*.md` files), (3) sync `tenunan-dev/leaseweb-vps` if compose/Caddy/tunnel/backup configs changed, (4) stage only your task files (never secrets or unrelated WIP), commit with a clear message, and `git push`, and (5) end with a 3-line summary: **Done + Commit SHA (deployed or local-only)**, **Verified**, **Next/Open**.

## Public datasheet on www.hilir.app
- `https://www.hilir.app/techlib` is this service's public page: a datasheet when signed out; signed in → straight to this service's web UI. The estate sheet at `https://www.hilir.app/` links here.
- Its facts — MCP URL, scopes, tool count, web UI, headline capabilities and stated limits — live in `tenunan-dev/hilir-landing` → `src/apps.ts` (entry `techlib`). When you change any of them here, update that entry in the same session and redeploy hilir-landing from the Mini PC (`npm run deploy`).
- **How the figures are worked out:** `docs/METHODOLOGY.md` is the public explanation of this app's methods, formulas, sources and limits, shown at `https://www.hilir.app/methods/techlib`. When a calculation, default, source or limit changes, update it in the same session (methods only: no code, tool names or server details), then run `npm run methods -- techlib` and `npm run deploy` in `hilir-landing`.

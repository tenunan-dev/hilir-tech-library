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

## 4. Local Dev, Test & Deploy (mini-pc WSL workstation)
```bash
.venv/bin/python -m pytest tests/test_server_http.py tests/test_web.py -q
docker buildx build --platform linux/amd64 --provenance=false --sbom=false --load -f deploy/docker/Dockerfile.frontend -t 127.0.0.1:5000/hilir-techlib:latest .
docker save 127.0.0.1:5000/hilir-techlib:latest | gzip -1 | ssh -i ~/.ssh/agent_dsh agent@100.125.84.102 'gunzip | sudo /usr/local/bin/vps load'
ssh -i ~/.ssh/agent_dsh agent@100.125.84.102 'sudo /usr/local/bin/vps up techlib'
```
- **Data publish (no deploy):** build the index and embeddings locally, then run `tools/load_postgres.py --embeddings sqlite` with the owner DSN read transiently from the VPS vault via the `deploy` key (`ssh leaseweb-vps`); never write that DSN to disk or a commit. See `docs/DEVELOPMENT.md` §5a.
- **Verify Live:** `curl -sS -o /dev/null -w '%{http_code}\n' https://techlib.hilir.app/` (`303`), `curl -sS https://techlib-api.hilir.app/.well-known/oauth-protected-resource` (`200`), `POST https://techlib-api.hilir.app/mcp` without auth (`401`).

## 5. Multi-Agent Rules
- Follow guardrails `G-01`–`G-08`; never commit `catalog/.DS_Store` or restricted private docs; see `tenunan-dev/leaseweb-vps` for Postgres & DR.

## Open Deployment & Tagging Hygiene (2026-12-08)
- Harden `deploy/local-images.sh`: add a clean-worktree (`git status --porcelain`) check before building, switch from streamed `docker save | gzip -1 | ssh` to `scp` + `sha256sum` + remote `/tmp` cleanup, and add Git-SHA image labels/tags. (Note: `vps up` on Leaseweb now also auto-tags `:rollback` from the running container, so `:rollback` no longer depends on the workstation still holding the previous `:latest`.)

## Multi-Agent Handoff Protocol
- **On Start:** Read this file + `docs/CURRENT-ARCHITECTURE.md`, run `git status` and `git log -n 5 --oneline`, and verify baseline tests (plus `vps status` if touching VPS infra) before editing.
- **Before Finishing:** (1) run tests & verify live health if deployed, (2) update `AGENTS.md` / `docs/CURRENT-ARCHITECTURE.md` **in place** if architecture, env var names, scopes, or commands changed (never create dated `HANDOFF-*.md` files), (3) sync `tenunan-dev/leaseweb-vps` if compose/Caddy/tunnel/backup configs changed, (4) stage only your task files (never secrets or unrelated WIP), commit with a clear message, and `git push`, and (5) end with a 3-line summary: **Done + Commit SHA (deployed or local-only)**, **Verified**, **Next/Open**.

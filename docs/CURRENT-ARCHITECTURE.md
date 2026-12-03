# Current Architecture (`2026-11-29`) — `hilir-tech-library`

- **Edge:** Two live Cloudflare Workers, `og-tech-library-ui` + `og-tech-library-api` → `techlib-origin.hilir.app` (`X-Origin-Token`). `techlib-edge` (`deploy/edge`) is **reference only, not deployed** (verified 2026-11-20).
- **App Container:** Single consolidated `techlib-app-1` (`deploy/docker/Dockerfile.frontend`, `fastembed` warmed, `agent/auth.py` using vendored `hilir-auth-py`).
- **Database:** Self-hosted `hilir-postgres-1` (`pgvector/pg18`), `techlib` DB (`og` RO via `og_mcp_read`, `library` RW via `library_app`), backed up nightly to R2.

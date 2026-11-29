# Current Architecture (`2026-11-29`) — `hilir-tech-library`

- **Edge:** Cloudflare Workers `techlib-edge`, `og-tech-library-ui`, `og-tech-library-api` → `techlib-origin.hilir.app` (`X-Origin-Token`).
- **App Container:** Single consolidated `techlib-app-1` (`deploy/docker/Dockerfile.frontend`, `fastembed` warmed, `agent/auth.py` using vendored `hilir-auth-py`).
- **Database:** Self-hosted `hilir-postgres-1` (`pgvector/pg18`), `techlib` DB (`og` RO via `og_mcp_read`, `library` RW via `library_app`), backed up nightly to R2.

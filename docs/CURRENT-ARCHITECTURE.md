# Current Architecture (`2026-12-03`) — `hilir-tech-library`

- **Edge:** Two live Cloudflare Workers, `og-tech-library-ui` + `og-tech-library-api` → `techlib-origin.hilir.app` (`X-Origin-Token`).
- **MCP:** full 32-tool `/mcp` plus the minimal 2-tool Copilot Studio profile `/mcp/copilot` (`techlib_tools` + `techlib_call`, reaching all 32 tools with complete results).
- **App Container:** Single consolidated `techlib-app-1` (`deploy/docker/Dockerfile.frontend`, persistent `fastembed` query model in `/app/.cache/fastembed`, warmed at startup, `agent/auth.py` using vendored `hilir-auth-py`). Compose limit: 2 CPU / 2048 MB RAM.
- **Database:** Self-hosted `hilir-postgres-1` (`pgvector/pg18`), `techlib` DB (`og` RO via `og_mcp_read`, `library` RW via `library_app`), backed up nightly to R2.

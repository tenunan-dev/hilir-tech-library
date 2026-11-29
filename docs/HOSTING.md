# Hosting the Technology Library

*CURRENT STATE — 2026-11-06. This section is authoritative; everything below it is historical
(pre-rebuild design: old access.hilir.app, sk-/library keys, Service Binding, container login)
and must not be followed. Auth rules: `docs/AUTH.md`; estate record: `hilir-access/docs/STATUS.md`.*

## Topology (post Phase 4 + container-on-VPS)

| Piece | Where | Public route | Notes |
|---|---|---|---|
| Edge Worker | `og-tech-library-ui`? no — `techlib-edge` (deploy/edge) | `techlib.hilir.app` (UI + sign-in via Access, PKCE client `techlib`) | session cookies; forwards the bearer inward |
| API Worker | `og-tech-library-api` (deploy/backend) | `techlib-api.hilir.app` — **the MCP + REST door** | `machineGate`: Access JWT (aud = registered origins) or person key (RFC 7662, client `techlib-api` `afRPzPMPgvTxROtxPODjFLeKCkbKJxEz`) |
| Consolidated container | **Leaseweb VPS `100.125.84.102`** (`leaseweb-vps`), `/srv/hilir/techlib` (`techlib-app-1`, image `127.0.0.1:5000/hilir-techlib:latest`, aliases `techlib-ui` + `techlib-api` on `hilir-edge`) | only via Workers + loopback Caddy (`techlib-origin.hilir.app`, `ORIGIN_TOKEN`) via Tunnel `hilir-leaseweb` | container re-verifies the bearer (PyJWT, EdDSA) and reads roles from Neon |
| Access | `access.hilir.app` (sibling repo) | — | identity + keys |

Header between Worker and container: `x-origin-token` (Caddy gate). The containers read
`DATABASE_URL`/`USER_STORE_URL` from their own compose env — the per-request
`x-user-store-dsn` header was retired 2026-11-07 (a credential in a request header is not an
acceptable pattern; the container has held the same value in `.env` all along). A key that
arrives in `x-api-key` is re-attached as `Authorization: Bearer` by the API Worker (Power
Automate API-Key shape).

## Public surface

- MCP: `POST https://techlib-api.hilir.app/mcp` (Streamable HTTP, stateless — one-shot
  `tools/call` works; PRM served anonymously).
- REST: `/api/search`, `/api/technologies`, `/api/vendors`, `/api/equipment`, `/api/stats`, …
  (full list: `https://techlib-api.hilir.app/api/openapi.json`).
- Power Automate connector: `https://access.hilir.app/connectors/techlib.swagger.json`.
- Estate keys are **unlimited by design** (the apiKey plugin's silent 10/day default denied
  real agents after one session — fixed 2026-11-06 at Access). Headers accepted:
  `Authorization: Bearer <key>` and `x-api-key: <key>`.

## How to publish

Workers (from this laptop). **The live pair is `deploy/frontend` (`og-tech-library-ui`,
`techlib.hilir.app`) + `deploy/backend` (`og-tech-library-api`, `techlib-api.hilir.app`) —
verified live 2026-11-20.** `deploy/edge` is REFERENCE ONLY: its `routes` block was removed
(so it can no longer claim both custom domains in an accidental deploy) and its `AUDIENCE`
var was corrected to the two-origin comma list. Do not deploy it unless you are deliberately
finishing the Phase-4 consolidation — see the note in its config.

```bash
cd ".../hilir-tech-library/deploy/frontend" && npx wrangler deploy
cd ".../hilir-tech-library/deploy/backend"  && npx wrangler deploy
```

Containers (**Mac build → VPS load**, 2026-11-16). GitHub is repo storage only — its Actions quota
is exhausted, so the `images` workflow no longer builds and ghcr is out of the deploy path. The two
images are built here for `linux/amd64` with the ghcr tags the VPS compose already references, then
streamed in and activated from local images:

```bash
deploy/local-images.sh            # build → docker save | gzip | ssh 'gunzip | sudo vps load' → sudo vps up techlib → gate
```

The emulated arm64→amd64 build is slow (15-30 min cold) but costs nothing; the VPS must never build
these itself (4 GB — both images bake the corpus and warm the fastembed model). Read the script's
header for `--build-only` / `--ship-only` / `--dry-run`. Activate with `sudo vps up techlib`, never
`sudo vps deploy techlib`: `deploy` pulls `:latest` from ghcr and would overwrite what was loaded.

**VPS operations follow the owner's agent playbook**
(`~/VibeProject/VPS Control/operations/AGENT-PLAYBOOK.md`): agents connect with
`ssh -i ~/.ssh/agent_dsh agent@15.235.248.33`, and the only sudo verb on the box is `vps *` —
`sudo vps up techlib` syntax-checks compose, records a rollback point, runs `up -d --wait` behind a
120 s health gate and auto-rolls back on failure:

```bash
deploy/local-images.sh                     # build both, load both, `sudo vps up techlib`, gate
ssh -i ~/.ssh/agent_dsh agent@15.235.248.33 "sudo vps status && sudo vps health"
```

**EXPECT** both containers Up, and the health gate line
`mygis 303, techlib-origin 403, tlea-origin 403` — then report the pulled digest (from
`/var/log/vps-deploy.log`), the gate line and the rollback command (playbook §4). The
pre-playbook path (raw `docker compose pull` over the `mygis_deploy` key) is superseded: agents
are not in the docker group and sudo is allowlisted to `vps *`.

Data changes need none of this: `tools/build.py` → `agent/library.py build` →
`agent/embed.py --incremental` → `tools/load_postgres.py` publishes to both containers over Neon in
minutes, with no deploy. The three publish paths and their gates: [DEVELOPMENT.md](DEVELOPMENT.md) §5.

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

<!-- CURRENT STATE — 2026-11-05 (Phase 4 cutover). The body below is HISTORICAL:
     it describes the retired design (old access.hilir.app, sk- keys, service-binding
     introspection, container login). It is kept for history and must not be followed. -->

> **Current auth for this app (verified 2026-11-05):** **Authentication is no longer `LIBRARY_API_KEY`.** Browsers sign in at **https://access.hilir.app** via `techlib-edge`; the container verifies the forwarded bearer locally (EdDSA/JWKS) and reads roles from the Neon account row. `LIBRARY_API_KEY`, `LIBRARY_USERS`, the container's own `/login` and the edge's `?classic=1` path were deleted on 2026-11-05 — the `LIBRARY_API_KEY` steps below are historical. The container's remaining config is `USER_STORE_URL`, `DATABASE_URL`, `HILIR_ISSUER`, `HILIR_AUDIENCE`.
> Authoritative record: `hilir-access/docs/STATUS.md`.

# Hosting the library for agents that connect by URL

Agents that run in the cloud (Microsoft Copilot Studio, claude.ai connectors, other hosted
agents) cannot start a local process. They connect to an MCP server by URL over streamable
HTTP. `agent/server.py --http` provides that.

## What the hosted server serves

- All catalog records (metadata and links).
- Documents whose own licence is open (`reuse_level: full-text-open` in their front matter), e.g. arXiv metadata and abstracts (CC0).
- **Not** documents from `full-text-restricted` sources (private reference copies, e.g. OSTI abstracts today). The Dockerfile leaves them out of the image entirely (`agent/export_public.py`), and the server hides them too. `--include-restricted` exists only for a server that no one but the owner can reach; do not use it for a shared agent.

Every request needs the API key, sent as header `x-api-key: <key>` or `Authorization: Bearer <key>`. The key comes from the `LIBRARY_API_KEY` environment variable (at least 24 characters) and must be stored as a secret, never in the repo or image.

## Run it locally

```
pip install -r requirements-agent.txt
python agent/library.py build
LIBRARY_API_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')" python agent/server.py --http --port 8000
# endpoint: http://localhost:8000/mcp
```

## Live deployment: Cloudflare (the split — see the next section)

> **RETIREMENT NOTE (2026-11-02):** this section describes the pre-split single-Worker deployment.
> That worker (`og-tech-library`) was **deleted** on 2026-11-02 along with its container
> application — it held no custom domain and nothing reached it. The live deployment is the
> split in the next section. To resurrect this path, deploy `deploy/cloudflare/` again (secrets
> must be re-put: LIBRARY_API_KEY, DATABASE_URL, USER_STORE_URL — all locally available), and
> move the techlib.hilir.app route as described there. Kept for reference and rollback.

The hosted server runs on Cloudflare Containers, in the Cloudflare account that holds hilir.app and tenunan.com
(Faisal.muthalib@gmail.com's account, Workers Paid plan). Endpoint: `https://techlib.hilir.app/mcp`.

- `deploy/cloudflare/src/index.ts`: a Worker that checks the API key at the edge, then forwards to one container instance (Durable Object "main"). `/health` answers without a key.
- `deploy/cloudflare/wrangler.jsonc`: builds the repo's `Dockerfile` (open-licence copy only), instance type `basic`, `max_instances` 1, custom domain route.
- The container has internet access (`enableInternet = true` in the worker) so it can reach Neon Postgres when `DATABASE_URL` is set.
- The container stops after 30 idle minutes (`sleepAfter`) and restarts on the next request, so the first call after a quiet spell takes a few seconds longer.
- The API key is the Worker secret `LIBRARY_API_KEY`. The owner's copy is in `~/.config/hilir-tech-library/api-key` on their Mac (mode 600). It is never in the repo.
- Optional Worker secret `DATABASE_URL`: the read-only Neon DSN (see docs/POSTGRES.md). It enables the three database tools (`sql_query`, `db_catalog`, `graph_neighbors`) and the `/database` web pages; without it they answer `database not configured`.
- The image is built from the repo at deploy time: **redeploy after collecting new documents** so the hosted copy matches.
- After a deploy, the running instance keeps serving the **old** image until Cloudflare cycles it (`npx wrangler containers list` shows `provisioning` with 0 live instances during the swap). The swap can take several minutes; until it completes the new UI paths answer 401 or 404 (the old image has no web routes). Verify the new build only after the swap: `curl -H "x-api-key: $KEY" https://techlib.hilir.app/api/stats` should show the current source and card counts.
- Keyword search only (no embeddings in the image).

```
cd deploy/cloudflare
npm install                      # once
npx wrangler deploy              # needs Docker running; builds ../../Dockerfile
# database tools + /database pages (optional):
tr -d '\n' < ~/.config/hilir-tech-library/db-readonly.url | npx wrangler secret put DATABASE_URL
# rotate the key:
python3 -c 'import secrets;print(secrets.token_urlsafe(32))' > ~/.config/hilir-tech-library/api-key
tr -d '\n' < ~/.config/hilir-tech-library/api-key | npx wrangler secret put LIBRARY_API_KEY
npx wrangler tail                # live logs
```

### Split deployment (decision #34, live since 2026-10-31)

The frontend/backend split keeps the web UI and the API in sync through Neon: data publishes need
no deploy, code deploys touch only one slim image (no embed step in either Dockerfile — embeddings
happen only in the publish pipeline). Owner-confirmed domains 2026-10-31 (P0.3): the web UI stays
at `https://techlib.hilir.app`, the API at `https://techlib-api.hilir.app` — **MCP endpoint:
`https://techlib-api.hilir.app/mcp`** (P2.5 re-point target).

- `deploy/frontend/` — Worker `og-tech-library-ui` on `techlib.hilir.app`: session-cookie auth
  only, forwards UI paths plus key-held `/api/stats`, `/api/version` and `/api/openapi.json`;
  container from `deploy/docker/Dockerfile.frontend` (SQLite fallback index built in-image, no
  embed; fastembed warms only for runtime query embedding). The `API_ORIGIN` var points the UI's
  footer links at the API origin (`LIBRARY_API_PUBLIC_URL` in the container).
- `deploy/backend/` — Worker `og-tech-library-api` on `techlib-api.hilir.app`: API-key edge check
  for `/api`, OAuth for `/mcp` (resource `https://techlib-api.hilir.app/mcp`); container from
  `deploy/docker/Dockerfile.backend` (`LIBRARY_WEB=off` — no UI routes there; search runs on Neon
  `hybrid_search` with the local query embedder). `/__embed` was retired (P3.1, owner call): both
  containers embed locally, nothing called the edge service.
- **Graceful degradation (R5):** every page reads Neon first and falls back to the built index
  automatically; when the configured database is unreachable, pages show a notice that the data
  may be stale (and `/api/version` reports `layer: sqlite-fallback`).
- **Domain ownership (checked 2026-11-02 via the Cloudflare workers/domains API):**
  `techlib.hilir.app` → `og-tech-library-ui`, `techlib-api.hilir.app` → `og-tech-library-api`.
  Exactly one worker may hold a custom domain, so the retired pre-split worker's config
  (`deploy/cloudflare/`, worker `og-tech-library`) no longer declares the route — a deploy of it
  can no longer hijack the UI domain. That worker was deleted on 2026-11-02 (with its container
  application); it held no domain and served nothing.
- Rollback (deliberate, manual): remove the route from `deploy/frontend/wrangler.jsonc`, re-add
  `"routes": [{ "pattern": "techlib.hilir.app", "custom_domain": true }]` to
  `deploy/cloudflare/wrangler.jsonc`, then deploy `deploy/cloudflare` and re-put its secrets
  (LIBRARY_API_KEY, DATABASE_URL, USER_STORE_URL — all locally available).

```
cd deploy/frontend && npx wrangler deploy     # builds Dockerfile.frontend (~3-5 min, no embed)
tr -d '\n' < ~/.config/hilir-tech-library/api-key | npx wrangler secret put LIBRARY_API_KEY
tr -d '\n' < ~/.config/hilir-tech-library/db-readonly.url | npx wrangler secret put DATABASE_URL
# USER_STORE_URL (same value the pre-split worker uses) and, if used, LIBRARY_USERS
cd ../backend && npx wrangler deploy          # builds Dockerfile.backend
# same LIBRARY_API_KEY / DATABASE_URL / USER_STORE_URL secrets here
```

### Web interface (agent/web.py)

The same container serves a server-rendered HTML interface at the same origin, live since 2026-10-26
(container image `affe1dfa`). `https://techlib.hilir.app/` is now the UI home page (counts, search box,
sector grid); `/health` still answers the JSON service banner.

| Path | Shows |
| --- | --- |
| `/login`, `/logout` | Sign in / sign out |
| `/search?q=...` | Ranked sources, passages and technology cards |
| `/technologies`, `/technologies/{id}` | Comparison table; one card in full: block diagram, figures (unit, year, basis, source), suppliers, reference plants, gaps, sources |
| `/register` | The ~300-technology register |
| `/sources`, `/sources/{id}`, `/documents?path=...` | Catalog records and document text |
| `/gaps` | Missing inputs on the cards |
| `/database`, `/database/sql`, `/database/search`, `/database/graph`, `/database/map` | Row counts, schema reference and example queries; read-only SQL console; hybrid keyword+vector search; interactive knowledge-graph network; the whole graph as an atlas |

- Sign-in: enter the library API key once at `/login` (the same key agents send in the `x-api-key`
  header); the server sets a session cookie (`oglib_session`, HMAC-SHA256 of the key, HttpOnly /
  Secure / SameSite=Lax) that lasts 30 days. Any page without a valid session redirects (303) to
  `/login?next=...`. Every page also accepts the usual `x-api-key` header instead of the cookie.
- **Named accounts (multiple users):** besides the key, people can sign in at `/login` with an
  email + password. Accounts live in the optional `LIBRARY_USERS` secret — `email|name|scrypt-hash`
  entries separated by `;`, with an optional trailing `|admin` role (default: `user`; agent/users.py
  documents the format). Create an entry locally and set it as a secret; the hash is salted scrypt,
  never the password:

  ```
  python agent/users.py entry alice@example.com "Alice Chen" admin   # prints alice@example.com|Alice Chen|scrypt$...|admin
  cd deploy/cloudflare && npx wrangler secret put LIBRARY_USERS  # paste the entries; no redeploy needed
  ```

  Account sessions are stateless signed cookies (`v2|payload|hmac`, 30 days) that carry the email;
  they are only valid while the account still exists (deleting it revokes access within the account
  cache window). The API key keeps working unchanged for agents and for the owner. Set the same
  variable locally for `python agent/server.py --http` runs. Failed sign-ins (key or password) sleep
  half a second to damp online guessing. The `/login` page always shows both forms and reveals
  nothing about account state, secret names or internals (owner decision 2026-10-27).

### Admin view: `/admin` (roles, accounts, login data, analytics)

The library key always has admin rights (it is the owner's credential); accounts carry a role
(`admin` or `user`, default `user`). `user` sessions get 403 on admin pages; nothing else changes
for them.

- **Accounts:** `/admin` lists every account (email, name, role, source) and can create accounts
  with a default password (email, name, role, password) and delete store-managed accounts. Created
  accounts live in the durable store below — NOT in the `LIBRARY_USERS` secret, which stays the
  owner's channel (secret entries show as `secret` and cannot be deleted from the page; edit the
  secret instead).
- **Login data and analytics:** the page shows sign-ins (who, when, success/failure, IP),
  failed-attempt counts, page views and searches per day, and the most-viewed paths (7 days).
- **API keys:** admins can mint a per-user key (`hlt_…`, raw shown once, only its sha256 stored)
  for any account from `/admin`, and revoke any key. Every signed-in person manages their own keys
  at `/account` (create with a label, revoke, see last-used). A key acts as its owning account —
  same role and rights, recorded in analytics as that account — and works on all three surfaces:
  the web UI, REST (`x-api-key` / `Authorization: Bearer`) and MCP. Keys die with their account
  (cascade) and revocation is immediate. The edge passes `hlt_` keys through to the container and
  resolves nothing itself; the master library key still bypasses the store as the owner's key.
- **Persistence:** accounts created on the page and all events live in Neon schema `library`
  (tables `library.account`, `library.event` — see `db/library.sql`; deliberately outside schema
  `og`, which the library reload truncates). The container reaches them through the least-privilege
  role `library_app` (SELECT/INSERT/UPDATE/DELETE on those two tables only; it cannot read `og`),
  whose pooled DSN is the `USER_STORE_URL` secret — set with
  `wrangler secret put USER_STORE_URL < ~/.config/hilir-tech-library/user-store.url`. Provision or
  rotate with `python tools/provision_userstore.py` (owner DSNs from `.env.local`; writes the local
  DSN copy to `~/.config/hilir-tech-library/user-store.url`, mode 600, never printed or committed).
  Without `USER_STORE_URL` the library runs env-only: accounts come from the secret, the admin page
  says account creation and analytics are unavailable, and no events are recorded.
- A test of the whole flow ran live on 2026-10-27 (create → sign-in → 403 for the user on `/admin`
  → delete → session revoked).
- Licence: the pages serve the same open-licence text as the REST API (`full-text-open` only);
  restricted sources appear as metadata-only records.
- Diagrams load Mermaid 11 from jsdelivr; if that script cannot load, the diagram shows as its plain
  code block.
- The edge worker forwards UI paths to the container **without** requiring or injecting the API key
  (the container checks the session cookie), so `UI_PREFIXES` in `deploy/cloudflare/src/index.ts` must
  stay in sync with `PREFIXES` in `agent/web.py`: a new UI path missing from `UI_PREFIXES` gets a 401
  at the edge, and one missing from `PREFIXES` gets a 404 from the container.

### Old domain retired (2026-10-27)

The only home is **https://techlib.hilir.app** (Worker routes in wrangler.jsonc: hilir.app only).
`techlibrary.tenunan.com` was removed from the Worker's custom domains on the owner's decision —
its DNS record went with it, so old links fail DNS resolution rather than redirecting. If old
links should forward after all: re-create a proxied DNS record for the hostname on the tenunan.com
zone and add a zone redirect rule to the new host (dashboard or API; not managed by wrangler).
OAuth grants are per-URL: claude.ai connectors and OAuth clients must use the new URL. API-key
clients (Copilot Studio, ChatGPT Actions, curl) only need the new base URL.

Connect a client: URL `https://techlib.hilir.app/mcp`, header `x-api-key: <key>`. For example, Claude Code:
`claude mcp add --transport http hilir-tech-library-remote https://techlib.hilir.app/mcp --header "x-api-key: <key>"`.

### Query embeddings (decision #32)

The Worker carries a Workers AI binding (`"ai": { "binding": "AI" }` in wrangler.jsonc) and exposes
`POST /__embed` (JSON `{"text": "..."}`, master library key in `x-api-key`; GET `?text=` also works).
It returns `{"model": "@cf/baai/bge-small-en-v1.5", "dim": 384, "vector": [...]}` — the model family
the index vectors were built with. The container's `agent/embed_client.py` calls it to embed search
queries (local fastembed is preferred when installed), so hosted MCP/REST/web search fuse vectors
with keywords without shipping an embedder in the image. Verify after a deploy:

    curl -s -H "x-api-key: $KEY" -d '{"text":"hot potassium carbonate"}' https://techlib.hilir.app/__embed | head -c 120

Parity (measured 2026-10-30): edge vectors are sent RAW (no BGE query instruction).
Raw-query cosine vs local fastembed query_embed is ~0.91, but top-20 neighbour overlap
against stored passage vectors is 20/20 on probe queries (the prefixed variant scores
worse, 13-16/20) — ranking equivalence is the metric that matters.

## Test the connection (run from the Mac after any deploy or client setup)

```sh
KEY=$(cat ~/.config/hilir-tech-library/api-key)
# 1. edge is alive (no key needed)
curl -s https://techlib.hilir.app/health
# 2. REST API + container answer with the current counts
curl -s -H "x-api-key: $KEY" https://techlib.hilir.app/api/stats
# 3. MCP handshake
curl -s -X POST https://techlib.hilir.app/mcp -H "x-api-key: $KEY" \
  -H "content-type: application/json" -H "accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"test","version":"0"}}}'
# 4. one real tool call
curl -s -X POST https://techlib.hilir.app/mcp -H "x-api-key: $KEY" \
  -H "content-type: application/json" -H "accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"library_stats","arguments":{}}}'
# 5. web interface: the unsigned home page redirects to /login
curl -s -o /dev/null -w '%{http_code} %{redirect_url}\n' https://techlib.hilir.app/
#    sign in once (saves the session cookie), then load the home page with it
curl -s -o /dev/null -w '%{http_code}\n' -c /tmp/oglib.cookies \
  --data-urlencode "key=$KEY" --data-urlencode "next=/" https://techlib.hilir.app/login
curl -s -o /dev/null -w '%{http_code}\n' -b /tmp/oglib.cookies https://techlib.hilir.app/
rm -f /tmp/oglib.cookies
# 6. one database tool call (needs the DATABASE_URL secret on the Worker)
curl -s -X POST https://techlib.hilir.app/mcp -H "x-api-key: $KEY" \
  -H "content-type: application/json" -H "accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"sql_query","arguments":{"sql":"SELECT count(*) AS cards FROM technology"}}}'
```

Expected: 1 answers the service banner; 2 returns the source/document/chunk/card counts; 3 returns a JSON-RPC
result with the server's capabilities; 4 returns the same counts as 2 wrapped in a tool result (`"isError":false`);
5 prints `303` with a `/login?next=...` redirect for the unsigned page, then `303` from the sign-in POST and
`200` for the signed-in home page; 6 returns the card count inside a tool result, or a `"database not configured"`
error result when `DATABASE_URL` is not set.
The server runs the MCP session statelessly (no `mcp-session-id` header) and answers `application/json`; a
`notifications/initialized` POST between 3 and 4 gets a 202 but is not required. Full walkthrough of the
first run of this test (including `tools/list` and `search`): STATUS.md, log entry 2026-10-26.

### REST API (for agents without MCP)

The same server answers plain HTTPS GET requests under `/api`, with the same `x-api-key` header and
the same licence filtering as the MCP tools (`agent/api.py`). The OpenAPI 3.1 schema is public at
`https://techlib.hilir.app/api/openapi.json` (it holds no data), so tools can import it.

| Endpoint | Returns |
| --- | --- |
| `GET /api/search?q=...&kind=&sector=&discipline=&region=&reuse_level=&limit=` | Ranked sources, passages and technology cards |
| `GET /api/sources?code=&region=&reuse_level=&source_type=` | Catalog sources, Asia Pacific first |
| `GET /api/sources/{source_id}` | One record with its documents |
| `GET /api/documents?path=...` | One document's front matter and text |
| `GET /api/technologies?sector=&maturity=&application=` | Comparison table of options |
| `GET /api/technologies/{technology_id}` | One technology card |
| `GET /api/register?code=&maturity=&q=` | The ~300-technology register |
| `GET /api/gaps?sector=&field=&reason_code=&include_no_card=` | Missing inputs and where to get them |
| `GET /api/stats` | Counts |

Examples:
- curl: `curl -H "x-api-key: $KEY" "https://techlib.hilir.app/api/search?q=LNG%20liquefaction&limit=5"`
- ChatGPT custom GPT: Configure > Actions > Import from URL `https://techlib.hilir.app/api/openapi.json`; Authentication: API key, Custom header `x-api-key`.
- LangChain, n8n, Make, Zapier or any HTTP tool: GET requests with the `x-api-key` header.

### OAuth sign-in for claude.ai and other URL-only clients

`/mcp` also accepts OAuth 2.1 access tokens (Cloudflare `workers-oauth-provider`, pinned 1.2.3, tokens in the
KV namespace `OAUTH_KV`). Clients discover it from the 401 challenge
(`/.well-known/oauth-protected-resource/mcp`, `/.well-known/oauth-authorization-server`) and register
themselves (`/register`, or a Client ID Metadata Document). The sign-in page at `/authorize` asks for the
**library API key**, so only someone holding the key (the owner) can grant access; a wrong key denies the
request. Scope `mcp:read` (read only). The REST API under `/api` stays key-only.

Add to claude.ai: Settings > Connectors > Add custom connector, URL `https://techlib.hilir.app/mcp`,
leave the OAuth client fields empty, Connect, then paste the key from `~/.config/hilir-tech-library/api-key`
on the sign-in page and Allow. The connection then works in claude.ai on web and in the mobile apps.

## Deploy to Azure Container Apps (alternative, not used: no Azure subscription)

Same cloud as Copilot Studio, scales to zero when idle (pay only for use), HTTPS by default. Uses the `Dockerfile` in the repo root. Needs the Azure CLI (`az login`) and an Azure subscription.

```
az group create -n rg-og-library -l southeastasia
az containerapp up -n hilir-tech-library -g rg-hilir-library -l southeastasia \
  --source . --ingress external --target-port 8000
az containerapp secret set -n hilir-tech-library -g rg-hilir-library \
  --secrets library-api-key="<generated key>"
az containerapp update -n hilir-tech-library -g rg-hilir-library \
  --set-env-vars LIBRARY_API_KEY=secretref:library-api-key --min-replicas 0 --max-replicas 1
az containerapp show -n hilir-tech-library -g rg-hilir-library --query properties.configuration.ingress.fqdn -o tsv
```

The server URL is `https://<fqdn>/mcp`. Re-run `az containerapp up ... --source .` after pulling new corpus documents to redeploy. Optionally set `LIBRARY_ALLOWED_HOSTS=<fqdn>` to enable Host header checks.

Any other container host (Azure App Service, Google Cloud Run, Fly.io, a VM) works the same way: build the Dockerfile, set `LIBRARY_API_KEY` as a secret, expose port 8000 over HTTPS.

## Connect Microsoft Copilot Studio

1. Open the agent in Copilot Studio, go to **Tools**, then **Add a tool > New tool > Model Context Protocol**.
2. Server name: `O&G technology library`. Server description (the orchestrator uses it to decide when to call the server): *Searches a curated library of oil, gas, petrochemical, hydrogen, CCUS and power technology sources, weighted to Asia Pacific and Southeast Asia. Returns sources and passages with url, licence and reuse level.*
3. Server URL: `https://techlib.hilir.app/mcp` (the live deployment above).
4. Authentication: **API key**, type **Header**, header name `x-api-key`. Enter the key when creating the connection.
5. Add the server's tools (`search`, `get_source`, `get_document`, `list_by_tag`, `get_technology`, `compare_technologies`, `list_technology_register`, `list_gaps`, `library_stats`, `sql_query`, `db_catalog`, `graph_neighbors`) to the agent and test in the test pane, e.g. *"Which Southeast Asian sources cover LNG liquefaction?"* or *"Compare post-combustion capture technologies with their costs."* The three database tools need the `DATABASE_URL` secret on the Worker; without it they answer `database not configured`.

Notes:
- Copilot Studio supports only the streamable HTTP transport (SSE ended in August 2025), which this server uses. Reference: https://learn.microsoft.com/microsoft-copilot-studio/mcp-add-existing-server-to-agent
- If tenant data policies block MCP connectors, import the REST schema instead: create a custom tool from the public `https://techlib.hilir.app/api/openapi.json` with the same `x-api-key` header authentication.
- If your tenant has Power Platform data policies, they apply to MCP connectors too; an admin may need to allow the connector.
- For an agent shared across an organisation, consider replacing the API key with OAuth 2.0 (Microsoft Entra ID) so each user signs in; Copilot Studio supports OAuth for MCP servers. That needs an app registration and token validation added to the server.

## Alternatives considered

| Route | Verdict |
| --- | --- |
| MCP server by URL (above) | Recommended: live search, licence fields in every result, one setup for Copilot Studio and other MCP clients |
| Custom connector or REST/OpenAPI action | Works, but needs a separate REST API and Power Platform connector to maintain; Copilot Studio's MCP support covers the same need |
| SharePoint or OneDrive knowledge source (upload `catalog/index/*.md` and open documents) | No server, but a manual copy that goes stale, no filtering by sector or region, and restricted text must be kept out by hand |

# Development guide — picking up work in this repository

For any AI agent (Claude, Codex, Gemini, Copilot, Cursor, a local model) or any person. Nothing in
this guide depends on a particular assistant, model or IDE. If a step only works in one tool, that
is a documentation bug — fix the document.

Read in this order before you change anything:

1. [AGENTS.md](../AGENTS.md) — the rules, and the "Current estate state" block.
2. This file — environment, gates, publish.
3. [AUTH.md](AUTH.md) — **before** touching sign-in, tokens, keys or sign-out.
4. The document for your task (see the routing table in §3).
5. [CURRENT-ARCHITECTURE.md](CURRENT-ARCHITECTURE.md) — the compact current map; release history is in
   [CHANGELOG.md](../CHANGELOG.md).

Repository: `tenunan-dev/hilir-tech-library` (private). `main` is the only branch. Never amend or
force-push a commit you did not write —
concurrent sessions share this tree (see §8).

---

## 1. What this system is

| Layer | Source of truth | Read by |
| --- | --- | --- |
| Catalog, cards, vendors, equipment | JSON files under `catalog/` | `tools/build.py`, `agent/library.py build` |
| Corpus | Markdown with JSON front matter under `corpus/` | same |
| Search index | `build/library.db` (generated, not committed) | `agent/library.py`, MCP, REST, web |
| Postgres layer | schema `og` on `hilir-postgres-1` (rebuilt from the files) | `agent/pg.py` → MCP tools, REST, web pages |
| Admin layer | schema `library` on `hilir-postgres-1` (`library.account`) | `agent/web.py` `/admin` |
| Estate | two Cloudflare Workers + one consolidated container on the Leaseweb VPS | browsers and machine clients |

Files are the master copy. The database is disposable: `tools/load_postgres.py` truncates and
reloads it from the files in one transaction. The only data that lives **only** in Postgres is
schema `library` (accounts, events), which the reload never touches.

Current counts are printed by `python tools/build.py` and reported by the `library_stats` tool.

## 2. Environment

Python side (all content work and the Python agent):

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt -r requirements-collect.txt \
  -r requirements-agent.txt -r requirements-postgres.txt pytest \
  vendor/hilir_auth-0.1.0-py3-none-any.whl
```

- **Always call `.venv/bin/python -m pytest`**, not a bare `pytest` — a stale shim on the owner's
  Mac shadows it.
- If `python3 -m venv .venv` leaves `.venv/bin/pip` missing (Ubuntu without `python3.12-venv`),
  seed it with virtualenv instead of installing anything system-wide:
  `python3 -m pip install --target /tmp/venv-seed virtualenv &&`
  `PYTHONPATH=/tmp/venv-seed python3 -m virtualenv .venv`. `sudo apt install python3.12-venv`
  also works and makes the plain command above work verbatim.
- `vendor/hilir_auth-0.1.0-py3-none-any.whl` is required, not optional: without it `server.py`
  raises `No module named 'hilir_auth'` and `tests/test_web.py` skips itself silently.
- `requirements-postgres.txt` is only needed for the Postgres loader and the Postgres tests.

Node side (only for the Workers and container images):

```bash
cd deploy/backend && npm install    # same in deploy/frontend
npx tsc --noEmit                    # typecheck (backend has this script)
npm test                            # backend only: node --test tests/*.test.ts
```

Secrets never live in the repo and are no longer kept in the checkout: the database DSNs are in
`/mnt/vault/secrets/techlib.env` on the VPS (readable by the `deploy` user, mode 600), the Worker
secrets are set with `wrangler secret put`, and local-only copies live under
`~/.config/hilir-tech-library/*`. If you need one you do not have, ask the owner.

## 3. Where a change goes

| Change | Files | Then |
| --- | --- | --- |
| Add or edit a source | `catalog/sources/<id>.json` | `tools/build.py`, tests |
| Add or edit a technology card | `catalog/technologies/<id>.json` | `tools/build.py`, tests |
| Add or edit a vendor | `catalog/vendors/<id>.json` | `tools/build.py`, tests |
| Add or edit an equipment class | `catalog/equipment/<id>.json` | `tools/build.py`, tests |
| Collect documents | `corpus/<source-id>/`, `corpus/manifest.jsonl` | summarise every new file, tests |
| Search / ranking | `agent/library.py`, `agent/embed.py` | rebuild index, tests |
| MCP tool | `agent/server.py` (+ the module it calls) | tests, then the publish cycle if it needs data |
| REST route | `agent/api.py` | tests |
| Web page | `agent/web.py` | tests (render parity if it reads Postgres) |
| Postgres schema or loader | `db/schema.sql`, `tools/load_postgres.py`, `agent/graph.py` | schema pre-flight, tests, Postgres reload |
| **Auth, tokens, cookies, sign-out** | `deploy/frontend`, `deploy/backend`, `agent/auth.py`, `agent/server.py` | read [AUTH.md](AUTH.md) first; **owner ask required**; run the auth verification |
| Container image | `deploy/docker/Dockerfile.frontend` | `deploy/local-images.sh` — workstation build → `vps load` → `sudo vps up techlib` |
| Docs | `docs/`, `README.md`, `AGENTS.md`, `CLAUDE.md` | update `CURRENT-ARCHITECTURE.md` and `CHANGELOG.md`; delete superseded material (git history is the archive) |

**Never hand-edit generated files:** `catalog/catalog.jsonl`, `catalog/index/*`,
`catalog/vendors.jsonl`, `catalog/equipment.jsonl`, `catalog/technologies.jsonl`, `build/*`.
They come from `tools/build.py` and `agent/library.py build`; the test suite fails when they are stale.

## 4. Gates — run before every commit

```bash
.venv/bin/python tools/build.py          # must print "N records valid, N unique ids, ..."
.venv/bin/python -m pytest -q tests      # must pass offline (Postgres tests skip without TEST_DATABASE_URL)
cd deploy/backend && npm test            # when you touched a Worker
cd deploy/backend && npx tsc --noEmit    # typecheck, when you touched TypeScript
```

What the tests protect, so you know when a failure is your fault:

| Test file | Guards |
| --- | --- |
| `test_technologies.py` | card rules, register coverage, every corpus doc has a summary |
| `test_vendors.py`, `test_equipment.py` | record shape, enum values, source links |
| `test_graph.py` | graph builds, ≤40% of cards without a catalogued citation |
| `test_pg.py`, `test_render_parity.py` | Postgres layer; parity suite needs `TEST_DATABASE_URL` (scratch DB only) |
| `test_server_http.py`, `test_api.py`, `test_web.py` | MCP/REST/web surfaces |
| `deploy/backend/tests/machine-gate.test.ts` | the API door: JWT audience, estate key, header re-attachment |

The parity suite truncates and reloads whatever `TEST_DATABASE_URL` points at, so never point it
at production. A throwaway container is enough:

```bash
docker run -d --name tl-parity -e POSTGRES_PASSWORD=parity -p 127.0.0.1:55432:5432 pgvector/pgvector:pg18
docker exec -i tl-parity psql -U postgres -d postgres -v ON_ERROR_STOP=1 -q -f - < db/schema.sql
TEST_DATABASE_URL=postgresql://postgres:parity@127.0.0.1:55432/postgres \
  .venv/bin/python -m pytest -q tests/test_render_parity.py
docker rm -f tl-parity
```

Commit the records and the regenerated files together. See §10 for the session-close checklist.

## 5. The publish pipeline

Data changes and code changes publish differently. Decide which one you have.

### 5a. Data only (cards, corpus, vendors, equipment, sources) — no deploy

From the repository root, with `DATABASE_URL` exported as the **loader** DSN. On the Mini PC,
read it transiently from the VPS vault with the `deploy` key (`ssh leaseweb-vps`); never
write the DSN to a file or a commit. On `hilir-postgres-1` the load runs as **`postgres`** (the
table and sequence owner) using `POSTGRES_PASSWORD` from `/mnt/vault/secrets/postgres.env`; the
container's `techlib.env` is the read-only DSN and `techlib_owner` cannot advance the sequences.
Before the load, terminate any `og_mcp_read` session left `idle in transaction` — it holds an
`AccessShareLock` on every `og` table and blocks the truncate (the SQL is in
[POSTGRES.md](POSTGRES.md) §Load it).

```bash
python tools/build.py
python agent/library.py build
python agent/embed.py --incremental          # vectors cached by (kind, ref) + text hash
python tools/load_postgres.py --embeddings sqlite
```

The same sequence, with the DSN read and dropped inside one process and row counts printed after the
load, is one line: `tools/publish_data.sh` (it prints no secret; the operator runs it, since it reads the
vault).

Expect a few minutes, not a deploy. The container reads `hilir-postgres-1` live, so the change is
visible on the UI and the API as soon as the load commits. This is the normal path and the reason
the database exists (decision #34). Verify with a search on both doors **and a row count** —
`/api/version` alone does not prove the data landed.

**Never add `--include-restricted` for the shared database.** The flag is for a database nobody else
can read (decision 24); the hosted layer serves open-licence text only. A load with the flag put 46
restricted documents and 13,192 chunks into the shared database on 2026-11-26.

**A data publish has no rollback artefact.** The loader truncates and refills in one transaction:
there is no image tag and no snapshot to revert to, and the load is destructive by design. Recovery is
re-running it from an older checkout — take a `pg_dump` first when the publish is risky.

**Prove whether the runtime actually moved** (a data publish must leave the container alone):

```bash
ssh -i ~/.ssh/agent_dsh agent@100.125.84.102 'sudo vps status; grep techlib /var/log/vps-deploy.log | tail -2'
```

`vps status` gives the container uptimes; the deploy log is world-readable and records `id=… digest=…`
per ship, so a data publish adds no line and the last line names the image actually running.

`--incremental` matters: a full embed is ~12 minutes and a full reload is unnecessary. It also writes
the model name to `info('model')`, so the server's query embedder and `library_stats().embedding_model`
keep working after a rebuild.

### 5b. Code only (Python agent, Worker) — deploy the changed piece

```bash
cd deploy/frontend && npx wrangler deploy
cd deploy/backend  && npx wrangler deploy
```

Deploy only the Worker you changed. A Worker deploy takes seconds and does **not** rebuild the
container image.

### 5c. Container code (anything under `agent/`, `deploy/docker/`, `catalog` baked into the image)

```bash
deploy/local-images.sh            # build one image for linux/amd64 → load → sudo vps up techlib → gate
```

The script builds `deploy/docker/Dockerfile.frontend` with the tag `/srv/hilir/techlib` references
(`127.0.0.1:5000/hilir-techlib:latest`), also tags it with the Git SHA and bakes that SHA as a label,
saves it to a local tar.gz, copies it with `scp`, verifies it with `sha256sum -c` on the box, loads it
with `sudo vps load`, then activates with `sudo vps up techlib` (health-gated, digest logged). The
image keeps one persistent local `fastembed` query model under `/app/.cache/fastembed` (runtime user
owns it; 2 ONNX threads) warmed at build/startup; the script seeds the gitignored
`vendor/fastembed-cache` from `/tmp/fastembed_cache` when present so the warm step is offline. A build
refuses a dirty worktree because the image bakes the repository. **Never `sudo vps deploy techlib`
after it** — that pulls `:latest` from a registry and overwrites what was just loaded. `--build-only`,
`--ship-only` and `--dry-run` are documented in its header.

**Rollback is tagged on the box.** `sudo vps up` auto-tags the outgoing running image as `:rollback`
before activating the new one, so after a ship the box holds `:latest` (new) and `:rollback`
(previous). The script neither banks nor ships a rollback tag: a stale workstation `:rollback` could
overwrite the box's real revert target. Revert on the box, as the owner:

```bash
sudo docker tag 127.0.0.1:5000/hilir-techlib:rollback 127.0.0.1:5000/hilir-techlib:latest && sudo vps up techlib
```

GitHub is repo storage only (decision #39): no workflow builds or ships, so nothing here waits on a
push. The emulated build is one image; expect a few minutes on a warm cache, not tens.

Expect `techlib-app-1` and `hilir-postgres-1` both `Up (healthy)`. Keep traffic low for a minute
after the swap: a single-instance container needs the old instance to sleep and cycle.

## 6. Verification after a deploy — the 60-second check

From [HOSTING.md](HOSTING.md), the API door:

```bash
curl -s -o /dev/null -w "%{http_code}\n" https://techlib-api.hilir.app/.well-known/oauth-protected-resource   # 200
curl -s -D- -o /dev/null -X POST https://techlib-api.hilir.app/mcp -H "content-type: application/json" -d '{}' | grep -i www-authenticate   # challenge, no error member
curl -s -o /dev/null -w "%{http_code}\n" -X POST https://techlib-api.hilir.app/mcp -H "authorization: Bearer wrong" -H "content-type: application/json" -d '{}'   # 401
```

From [AUTH.md](AUTH.md), the UI door: `/` 303 → `/login`, `/health` 200, unauthenticated
`/api/stats` 401, `/login` redirects to the authorize URL **with `resource=`**, `/logout` redirects
to the end-session URL with `client_id` and `post_logout_redirect_uri`.

Then, in a browser: sign in → open a page → Sign out → land signed out with no error page. An agent
that cannot drive a browser should say so rather than claim this step passed.

Report the HTTP status codes you actually saw. "Deployed" is not "verified".

## 7. Auth — the short version (full rules in [AUTH.md](AUTH.md))

- Browsers sign in at `https://access.hilir.app`; this repo is an OIDC client.
- The API door accepts an Access **JWT** (`aud` = a registered resource origin) or a person's
  **estate key** (RFC 7662 introspection with the `techlib-api` client); the container re-verifies.
- Never reintroduce a library key, `LIBRARY_USERS`, a container login, a header identity, an
  audience of `techlib`, a body-form client secret, or cookie-only sign-out. Each broke production.
- **Never widen a scope to make something work.** Gate the specific route and update the matrix in
  AUTH.md in the same pass. Auth/DNS changes need an explicit owner ask.

## 8. Working safely in a shared tree

- Concurrent sessions may commit at any time. `git fetch` before pushing; never amend; diff and
  stage only the files you changed.
- The Mimosa security gate runs in warn mode on the owner's Mac. It flags parameterised SQL and
  the documented false positives; treat it as a review prompt, not a blocker. Prefer single-line
  SQL literals in `agent/pg.py` to keep the output quiet.
- `.DS_Store` files are tracked by accident of history; do not add more, do not stage them.

## 9. Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| `pytest: command not found` or the wrong interpreter | Use `.venv/bin/python -m pytest` |
| `wrangler` says "Login failed with code: 1" | A stale certificate: `security delete-internet-password -s registry.cloudflare.com`, then retry |
| Generated files look stale (tests fail, `git diff` shows churn) | You changed records but did not run `tools/build.py`; run it and commit the output. Nothing catches this for you now — the push-time `validate` workflow is manual-only (decision #39) |
| `/api/version` numbers do not match the repo | The Postgres reload did not run, or it ran before `tools/build.py`; rerun §5a in order |
| Web page shows the "fallback index" notice | `hilir-postgres-1` unreachable from the container; check `DATABASE_URL` in `/srv/hilir/techlib/.env` and the database health |
| Search returns no chunks for a source you just collected | `agent/library.py build` was not rerun, or the document lacks a `summary` (tests fail) |
| Card rejected by `build.py` | Name/alias must match a register entry; `sector` must be in the enum; a `source_id` must exist; a USD cost needs a `year` |
| `load_postgres.py` fails mid-schema | A SQL comment containing `;` breaks the statement splitter; keep comments out of statement bodies |

## 10. Closing a session — the handoff checklist

Anyone picking this up has only the files. Do all of these:

1. `tools/build.py` and `pytest` green; Worker tests green if you touched TypeScript.
2. [CURRENT-ARCHITECTURE.md](CURRENT-ARCHITECTURE.md): update the map and counts. The [CHANGELOG.md](../CHANGELOG.md)
   carries the release entry; detailed session history lives in git history.
3. [CHANGELOG.md](../CHANGELOG.md): an entry under today's version (`YYYY.MM.DD`, or `.N` if the
   day already has a release).
4. [DECISIONS.md](DECISIONS.md): a new numbered row for any owner decision or new rule (never edit
   a past decision; supersede it).
5. Superseded documents: delete them. Git history is the archive; do not keep dead copies in the
   working tree.
6. Commit the records with the regenerated files, and push.

## 11. Where to start right now

Open items live in [ROADMAP.md](ROADMAP.md) and in the `Next/Open` line of the latest `AGENTS.md`
handoff. The standing main
effort is source discovery ([SOURCE_DISCOVERY_PLAN.md](SOURCE_DISCOVERY_PLAN.md), decision #30);
equipment families beyond the first eight wait on the owner (decision #33). Owner-only items are
marked as such — do not guess at them; ask.

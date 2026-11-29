# AGENTS.md

### Current estate state (2026-11-06) — read before planning anything

- Auth: hilir Access (`access.hilir.app`). Browser = OIDC PKCE (client `techlib` at the edge);
  the API/MCP door (`techlib-api.hilir.app`, worker `og-tech-library-api`) accepts an Access
  JWT (aud = registered origins `https://techlib.hilir.app` /
  `https://techlib-api.hilir.app`) or a person's estate key, introspected at Access
  (RFC 7662) with the **techlib-api** client. Headers: `Authorization: Bearer` or
  `x-api-key` (re-attached as Bearer for the container hop). Scopes are the boundary
  (`docs/AUTH.md`).
- MCP: `POST https://techlib-api.hilir.app/mcp` (stateless; PRM anonymous). REST: `/api/*`.
  **Read [docs/MCP.md](docs/MCP.md) before using or changing the tool surface** — it is the routing
  guide for agents (which tool answers which question), the four rules (cite the url, respect
  `reuse_level`, carry a figure's basis, say "gap" instead of estimating) and the REST mirror table.
- Publish: **docs/HOSTING.md** (current-state section at the top) — three workers via wrangler
  (deploy/edge, deploy/frontend, deploy/backend); containers via `deploy/local-images.sh` (Mac build
  for linux/amd64 → `vps load` → `sudo vps up techlib`). GitHub is repo storage only (2026-11-16):
  its Actions quota is exhausted, so the `images` workflow never runs and ghcr is out of the path.
  Do not `sudo vps deploy techlib` for a locally built image — it pulls :latest from ghcr over it.
- **A data publish is not a deploy.** Catalog, card, equipment, vendor and source edits go to Neon
  (`tools/load_postgres.py`, never `--include-restricted` for the shared database) and leave the
  containers untouched; only code or the baked fallback needs an image (`deploy/local-images.sh`,
  which banks the outgoing image as `:rollback` and ships that tag too — the shared `vps` verb
  records the old id but never tags it, and `docker tag` on the box is owner-only).
  There is no rollback for a data publish — the loader truncates and refills, so recovery is a re-run
  from an older checkout. To prove which one happened: `ssh -i ~/.ssh/agent_dsh agent@15.235.248.33
  'sudo vps status; grep techlib /var/log/vps-deploy.log | tail -2'` — container uptimes, and the last
  `id=… digest=…` line is the image actually running.
- **Leaseweb VPS migration (`2026-11-29`):** Consolidated into a **single container** (`techlib-app-1`) on `leaseweb-vps` (`100.125.84.102`, `/srv/hilir/techlib`) serving both `techlib-ui` and `techlib-api` aliases on `hilir-edge` behind loopback Caddy (`127.0.0.1:8080`) and Cloudflare Tunnel `hilir-leaseweb` (cutting RAM & model load in half). Ship via `docker save | gzip -1 | ssh -i ~/.ssh/agent_dsh agent@100.125.84.102 'gunzip | sudo /usr/local/bin/vps load'` + `sudo /usr/local/bin/vps up techlib`.
- VPS: legacy OVH (`15.235.248.33`) is kept untouched only as fallback until decommissioned. On Leaseweb, operations follow `Leaseweb-VPS/ai_agent_infrastructure_context_leaseweb_vps.md`: connect only with `~/.ssh/agent_dsh` (`agent@100.125.84.102`); sudo is allowlisted to `/usr/local/bin/vps *`.
- The dead `LibraryApi` Durable Object and the sk-/ACCESS-binding design are deleted; the
  stale tests were replaced by `deploy/backend/tests/machine-gate.test.ts`.
- Do not touch auth internals, DNS, or application content without an explicit owner ask.
  Estate record: `hilir-access/docs/STATUS.md`.

### Where the work stands (2026-11-27, after the WHP gap and literature pass)

| Item | Count (from `python tools/build.py`) |
| --- | --- |
| Catalog sources | 2,375 valid, 2,375 unique ids |
| Technology cards | 402 (417-entry register) |
| Vendor records | 1,342 |
| Equipment classes | 533 (75 Alaska GEG WBS line items; 41 WHP component classes from the Mistral-chat sweep; 28 offshore structural/outfitting classes from the 2026-11-27 component sweep — pile sleeves, launch truss, padeyes, barge bumpers, riser guides, heave plates, deck framing, monorails, fire divisions, derrick, mud module, riser tensioner, thrusters/DP, sea fastening, temporary refuge, ladders, toe boards, safety gates, escape chutes, boarding ramps, helideck net/lighting/windsock/foam, accommodation fit-out, immersion suits, AIS, PLET; 58 boiler types/components from the first sweep, plus 23 supporting systems: feedwater pretreatment, RO/EDI, chemical dosing, sampling, blowdown recovery, cleaning, steam traps, condensate pumps/polishing, separators, PRV/desuperheating, expansion joints, silencers, insulation, gas boosters, pilots/ignition, instrument air, SCR reagent, circulation/feedwater pumps, MCC/VFD and HRSG bypass dampers) |
| Projects and plants | 1,116 |
| Product catalog | 458 vendor product lines with printed specifications (`schema/product.schema.json`, `catalog/products/`) |
| Process drawings | 345 PFD/P&ID/schematic records (`schema/drawing.schema.json`, `catalog/drawings/`) — the diagrams stay at the publisher's url |
| Engineering materials | 249 records with sourced properties (`schema/material.schema.json`, `catalog/materials/`) |
| Corpus documents | 253, **one per source url** (decision 40), each with a hand-written summary — 207 open, 46 full-text-restricted (13,192 chunks locally and in Neon) |

Verified live 2026-11-25: Neon reloaded (2,090 sources / 1,250 vendors / 401 cards / 430 equipment /
998 projects / 361 products / 333 drawings / 171 materials / 416 register entries / 253 documents /
13,192 chunks / 9,388 nodes / 33,573 edges / 19,226 vectors); `pytest -q tests` 3,430 passed, 13 skipped.
Sourced project capex and installation cost benchmarks are queryable via `find_figures`.
The MCP surface is 32 tools: the 30 up to `list_products`/`get_product` and
`list_drawings`/`get_drawing`, plus `list_materials`/`get_material`. Standing main effort is source discovery
(`docs/SOURCE_DISCOVERY_PLAN.md`, decision #30); the next equipment families wait on the owner
(decision #33). Open owner items and the session log are in `docs/STATUS.md`.

Permission boundary, restated: the only write in this application is an account row in
`library.account` (admin-gated). There is no endpoint that writes catalog content, and the
Postgres layer is read-only by construction. A task that needs a new write path is an owner
decision, not an implementation detail.

Instructions for any AI agent (Claude, Codex, Gemini, Copilot, Cursor or others) and any person
working in this repository. Read this file first, then the document that matches your task.
This file and `docs/DEVELOPMENT.md` are deliberately vendor-neutral: no step depends on a
particular assistant, model or IDE.

## ⚠️ AUTH IS LOAD-BEARING — read `docs/AUTH.md` before touching anything auth-related

Sign-in is **hilir Access** (`https://access.hilir.app`); this repo is an OIDC client that
verifies access tokens locally. **Do not add, restore or "simplify" any of these — each was
deliberately deleted on 2026-11-05 and each broke production when present:**

- a library key / `LIBRARY_API_KEY` / `LIBRARY_USERS`, the container's `/login`, or the edge's
  `?classic=1` path (Access is the only door);
- a password, session or key store of any kind in this repo;
- identity from a header (`x-hilir-email` is gone) — identity comes from the provider's
  userinfo endpoint;
- an audience of `techlib` (the name) — tokens carry `aud = https://techlib.hilir.app`
  (the registered **resource**);
- a body-form client secret (the client is registered `client_secret_basic`);
- a form-POST sign-out, or cookie-clearing-only sign-out (sign-out is a browser navigation to
  the provider's end-session endpoint).

If a task seems to need any of the above, stop and say so instead of implementing it.

Permissions are route-level: a scope is only a precondition, and each app checks it at the
exact route or tool that acts (`docs/AUTH.md` → "Who may do what"; estate rule book:
`hilir-access/docs/ROLES.md`). **Never widen a scope to make something work** — gate the
specific route instead, keep machine clients separate from people, and update the matrix in
the same pass.

Verification commands and failure signatures: **`docs/AUTH.md`**. Estate-wide authority:
`hilir-access/docs/STATUS.md` (FINAL STATE).

## What this repository is

A library of public sources on oil, gas, petrochemical and energy technologies, built for AI
agents to find, cite and read. It has six layers:

1. **Catalog**: one JSON record per source in `catalog/sources/`, validated against `schema/source.schema.json`.
2. **Corpus**: collected documents in `corpus/<source-id>/`, each tagged with its licence and carrying a hand-written `summary`.
3. **Technology cards**: one JSON card per technology in `catalog/technologies/` (schema `schema/technology.schema.json`), linked to the register `catalog/technology-register.yaml`. Every card has sources; every figure has a URL, a basis and (for costs) a dollar year; anything not found is a recorded gap.
4. **Vendors and equipment**: one vendor record per supplier in `catalog/vendors/` (schema `schema/vendor.schema.json`) and one equipment record per equipment class in `catalog/equipment/` (schema `schema/equipment.schema.json`, opened with boilers) — specification ranges, vendor model lines and sources; no guessed figures.
5. **Agent access**: a search index, an MCP server, a REST API and a web interface (`agent/web.py`) in `agent/`, hosted at https://techlib.hilir.app (see docs/HOSTING.md).
6. **Postgres layer**: schema `og` with pgvector, full-text search and a knowledge graph (`db/schema.sql`, `agent/graph.py`, `tools/load_postgres.py`), meant for Neon and served through the read-only role `og_mcp_read` (`agent/pg.py`). See docs/POSTGRES.md.

## Read next

| If you need to | Read |
| --- | --- |
| **Pick up development work (start of any coding session)** | **[docs/DEVELOPMENT.md](docs/DEVELOPMENT.md)** |
| Touch sign-in, tokens, keys or sign-out (**read first**) | [docs/AUTH.md](docs/AUTH.md) |
| Understand how the parts fit together | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| Use the library (search, cite, MCP setup) | [docs/USER_GUIDE.md](docs/USER_GUIDE.md) |
| Add sources, verify terms, collect, run refreshes | [docs/MAINTAINER_MANUAL.md](docs/MAINTAINER_MANUAL.md) |
| Find sources the catalog does not know yet | [docs/SOURCE_DISCOVERY_PLAN.md](docs/SOURCE_DISCOVERY_PLAN.md) |
| Host the server for cloud agents (Copilot Studio and others) | [docs/HOSTING.md](docs/HOSTING.md) |
| Operate on the VPS (deploy, health gate, rollback, mygis) | **`~/VibeProject/VPS Control/operations/AGENT-PLAYBOOK.md`** |
| Export to Dataverse / Power Apps tables | [docs/DATAVERSE.md](docs/DATAVERSE.md) |
| Load into Postgres with vectors and a knowledge graph (Neon) | [docs/POSTGRES.md](docs/POSTGRES.md) |
| Know what is done and what to do next | [docs/STATUS.md](docs/STATUS.md) |
| Know what shipped, release by release | [CHANGELOG.md](CHANGELOG.md) |
| Know why a rule exists | [docs/DECISIONS.md](docs/DECISIONS.md) |
| Find a superseded version of a document | [docs/archive/](docs/archive/) |

## Rules you must not break

1. **Acquisition is unrestricted; inclusion is manual.** Agents may fetch and store any publicly reachable content regardless of `licence`, `reuse_level` or robots preferences (decision 29). Those fields are recorded labels that support the owner's review — they do not gate what may be fetched or kept. The owner alone decides what enters final reports, `corpus/`, exports or anything that leaves the repository.
2. **The repository stays private.** Agents never publish, paste into public places, or export to shared environments anything from the repository. What leaves the repository leaves by the owner's hand.
3. **Only collect from verified records.** A record must have `verification: verified` before any collector touches it. Collectors enforce this; do not bypass it.
4. **Fetch with standard tools; record blocks.** Use the normal fetch tooling as-is. When a site blocks or limits a fetch, record that in the record or sweep output (`access`, `automated_access`, `notes`) and move on. Content from sites that block automation still comes in by hand through `corpus/_inbox/`.
5. **Never invent sources, evidence or figures.** Every licence finding needs an evidence URL you actually read; every number in a technology card needs the URL it came from, and costs need their dollar year and basis. If a figure cannot be found, record it as a gap on the card (why, where to get it, next action) instead of guessing; open gaps are in `catalog/index/gaps.md` and the `list_gaps` tool.
6. **Generated files are not edited by hand.** `catalog/catalog.jsonl` and `catalog/index/*` come from `tools/build.py`; `build/` comes from `agent/library.py build`.
7. **Record access reality.** Paywalled or login-only pages are recorded with their real `access` value (`paywalled`, `free-registration`); whether to buy credentials is the owner's call. Never simulate or guess content that could not be fetched.
8. **Every corpus document needs a `summary`.** Write one or two sentences in your own words in the front matter (never copied text). `tests/test_technologies.py` fails for any document without one, so a collector run is not finished until the new documents are summarised.
9. **Technology cards follow the card rules.** Card name or alias must match a register entry exactly; `sector` is one of UPS, MID, GAS, REF, PCH, PWR, H2, CCS, IDC, WWT or a discipline code (PRC, ROT, INS, MAT, HSE, DIG); a `source_id` must exist in `catalog/sources/`; a Wikipedia citation is secondary and must say so in its note; a USD cost needs a `year` or the words "dollar year not stated" in its basis. Missing facts become `gaps` with a valid `reason_code`.
10. **Secrets never enter the repository or the memory notes.** That covers the library API key, Cloudflare tokens and the Neon connection string.

## Before you commit

```
pip install -r requirements.txt -r requirements-collect.txt -r requirements-agent.txt pytest
python tools/build.py      # must print "N records valid"
pytest -q tests            # must pass, offline (Postgres tests run only if TEST_DATABASE_URL is set)
```

Commit the records you changed together with the regenerated `catalog/` files. CI repeats these checks on every push.

## When you finish a piece of work

Update [docs/STATUS.md](docs/STATUS.md): the counts, what you did (with the date), and what is next. Add any new rule or owner decision to [docs/DECISIONS.md](docs/DECISIONS.md). Add an entry to [CHANGELOG.md](CHANGELOG.md) under today's version (`YYYY.MM.DD`, or the next `.N` suffix if the day already has a release), and archive any superseded document in [docs/archive/](docs/archive/) following its README instead of deleting it. The next agent has only these files to go on.

# Architecture

## Overview

```
 taxonomy.yaml ─┐
 schema/ ───────┤
                ▼
 catalog/sources/<id>.json ──tools/build.py──▶ catalog/catalog.jsonl, catalog/index/*.md
        ▲                                             │
        │ tools/apply_verification.py                 │ collectors/collect.py (verified records only)
 tools/verification/log.jsonl                         ▼
                                   corpus/<id>/*.md + corpus/manifest.jsonl
                                   corpus/_inbox/<id>/ (hand-downloaded files)
                                                      │
                                   agent/library.py build (+ agent/embed.py)
                                                      ▼
                                   build/library.db (SQLite: FTS5 + optional vectors)
                                                      │
                                   agent/server.py (MCP over stdio, or --http inside a container)
                                      ├─ agent/api.py   REST API under /api
                                      ├─ agent/web.py   HTML interface (hilir Access sign-in)
                                      ├─ agent/auth.py  bearer verifier (JWT via JWKS, estate key via RFC 7662)
                                      └─ agent/pg.py ──▶ Postgres schema og on hilir-postgres-1
                                                                     ▲ (read-only role og_mcp_read)
                                   tools/load_postgres.py ──────────┘ (full reload from the same files, loader DSN)
```

Everything is plain files in git except `build/`, which is rebuilt locally, and schema `library`
on `hilir-postgres-1` (accounts and events), which is the only data that lives only in the database.

In production the `server.py --http` process runs **inside one consolidated container on the VPS**,
and two Cloudflare Workers sit in front of it (see [Hosting](#hosting-deployedge-deployfrontend-deploybackend-deploydocker)).


## Components

### Taxonomy (`taxonomy.yaml`)

Two tag axes plus regions. Every record has at least one sector and one discipline.

- Sectors: `UPS` upstream, `MID` midstream, `GAS` gas processing and LNG, `REF` refining, `PCH` petrochemicals, `PWR` power and renewables, `H2` hydrogen and low-carbon fuels, `CCS` CCUS.
- Disciplines: `PRC` process systems, `ROT` rotating and static equipment, `INS` instrumentation and control, `MAT` materials and integrity, `HSE` health, safety and environment, `DIG` digital.
- Regions: `global`, `apac`, `sea`, `me`, `eu`, `na`, `latam`, `af`. The library is weighted toward `apac` and `sea`.

### Catalog record (`schema/source.schema.json`)

| Field | Meaning |
| --- | --- |
| `id` | Kebab-case, equals the file name |
| `name`, `url`, `publisher_org`, `country` | Identity |
| `source_type` | standards-body, licensor, oem-supplier, epc-contractor, journal, agency-data, association, conference, patents, trade-media, research-institute |
| `sectors`, `disciplines`, `subtopics`, `regions` | Tags |
| `access` | open, free-registration, paywalled, mixed |
| `licence` | Free text or SPDX id (e.g. CC-BY-4.0, public-domain, proprietary) |
| `reuse_level` | What may be stored (see below) |
| `automated_access` | allowed, prohibited, unstated: whether crawlers are allowed |
| `permitted_use` | any, internal-organisation, personal-non-commercial, none, unstated |
| `feeds` | RSS/Atom URLs; a record with feeds is collected by the `rss` adapter |
| `quality_tier` | 1 (authoritative) to 3 |
| `verification`, `last_verified` | Whether a person or agent checked the live terms, and when |
| `notes` | Finding and `Evidence: <url>` after verification |

Reuse levels:

| Level | Stored and served |
| --- | --- |
| `full-text-open` | Full text, searchable and served, with attribution |
| `full-text-restricted` | Full text, searchable and served with its licence/reuse labels and a use note |
| `summary-only` | Nothing collected; agents write their own summaries and link |
| `catalog-only` | Nothing; waits for a licence or API key |

These levels gate only the corpus pipeline above. Under decisions #29 and #50, agent acquisition is
unrestricted and every collected text is served; the agent decides whether it is useful, a human
decides what is published or redistributed outside the library.

### Technology cards (`catalog/technologies/`, `schema/technology.schema.json`, `agent/technologies.py`)

One JSON card per technology option: sector, category, maturity (commercial, demonstration, pilot, lab), TRL with its source, principle, process steps (each with equipment and links to downstream steps), key equipment, performance and cost figures (each with unit, dollar year, basis and source), suppliers, reference plants, advantages, limitations and sources. Cards are our own words; figures are facts taken from cited sources. `tools/build.py` validates them and writes `catalog/technologies.jsonl` and `catalog/index/technologies-<SECTOR>.md`. `agent/technologies.py` turns process steps into a Mermaid block flow diagram and builds comparison rows. The search index includes cards as `kind = "technology"`.

### Technology register (`catalog/technology-register.yaml`)

About 300 technologies across all sectors and cross-cutting disciplines, one line each: name, indicative maturity, example licensors or vendors. It is the backlog for technology cards and is drafted from general knowledge, so it is not evidence. `tools/build.py` links entries to cards by name or alias and writes `catalog/index/technology-register.md`.

### Vendors and equipment (`catalog/vendors/`, `catalog/equipment/`)

Two curated layers that describe *who* and *with what*, both schema-validated:

- **Vendors** (`schema/vendor.schema.json`, `agent/vendors.py`): one record per supplier, OEM,
  licensor, EPC, packager, operator or service firm — country, roles (enum), products, the
  technology card ids it supplies, and the pages the record was written from. Indexed as
  `kind = "vendor"`, served from Postgres, and linked in the graph (`vendor:` nodes, `supplies` and
  `alias_of` edges).
- **Equipment** (`schema/equipment.schema.json`, `agent/equipment.py`): one record per equipment
  class — specification ranges (each with unit, basis and source; a cost needs a dollar year),
  the vendor model lines of the directory vendors that supply the class, the cards that use it,
  applications, sources and recorded gaps. Indexed as `kind = "equipment"`, served from Postgres
  (`og.equipment`), linked in the graph (`equipment:` nodes, `supplies_equipment` and
  `uses_equipment` edges).

Current families: five boiler classes (fire-tube package, industrial water-tube package, HRSG,
CFB, electric/electrode), centrifugal compressor, centrifugal pump and industrial gas turbine.
New families arrive on the owner's word (decision #33).

### Product catalog and process drawings (`catalog/products/`, `catalog/drawings/`)

Two further catalog layers added 2026-11-24. `products/` holds one record per vendor product line with
the specifications printed on the manufacturer's own page (schema `schema/product.schema.json`);
`drawings/` holds citable PFDs, P&IDs, schematics and flowsheets with publisher, URL, reuse terms and
links to the equipment and technology cards they cover (schema `schema/drawing.schema.json`). The
diagram itself is never copied into the repository. Both layers are validated by `tools/build.py`,
indexed as kinds `product` and `drawing` in the SQLite and Postgres search paths, exposed through
`list_products`/`get_product`/`list_drawings`/`get_drawing`, REST `/api/products` and `/api/drawings`,
and web `/products` and `/drawings`, and loaded into `og.product` / `og.drawing` with vectors and graph
nodes.

### Engineering materials (`catalog/materials/`, `schema/material.schema.json`)

One record per engineering material with the properties printed on a source the author read: category,
applications, standards, suppliers, sourced specifications (metric, value/range, unit, basis, source) and
gaps. Validated by `tools/build.py`, indexed as kind `material` in SQLite and Postgres, exposed through
`list_materials`/`get_material`, REST `/api/materials`, web `/materials`, the `og.material` table and
material graph nodes. Added 2026-11-24 (decision #43).

### Verification (`tools/verification/`)

`log.jsonl` is an append-only log of terms checks: `id`, `checked_on`, `evidence` (URL), `finding`, and any of `url`, `licence`, `reuse_level`, `access`, `update_frequency`, `automated_access`, `permitted_use`. `apply_verification.py <source-id>` applies the entries for the named records. `--all` replays the whole log, which reverts records edited after their last entry; some verified records have no entry at all, so the log is evidence, not a full copy of verification state. An entry with `"verified": false` records a check that could not confirm the terms; such records appear in `catalog/index/needs-manual-check.md`.

### Build (`tools/build.py`)

Validates each record against the schema and checks id equals file name, then writes `catalog/catalog.jsonl`, one index page per code in `catalog/index/` (Asia Pacific first), `catalog/index/README.md` (counts) and `needs-manual-check.md`. CI fails if these generated files are out of date.

### Collectors (`collectors/`)

- `common.py`: polite HTTP (`fetch` checks robots.txt, waits 3 s per host, sends user agent `hilir-tech-library-collector/0.1`), HTML and PDF to Markdown (trafilatura, pypdf), and `write_document`, which writes front matter from the record and de-duplicates by SHA-256 through `corpus/manifest.jsonl`.
- `adapters.py`: `rss` (feed items to article pages), `arxiv` (Atom API, metadata and abstracts), `osti` (OSTI API, metadata and abstracts), `manual` (files in `corpus/_inbox/<id>/`). `adapter_for(rec)` picks a named adapter from `ADAPTERS`, else `rss` when the record has `feeds`.
- `collect.py`: CLI that runs adapters for collectable records.
- robots.txt handling: 401/403/5xx or unreachable means disallow all; 404 means allow all. `ROBOTS_EXCEPTIONS` lists URL prefixes allowed despite robots.txt, each with its terms page.

### Corpus file format

```
---
source_id: "arxiv"
title: "..."
url: "http://arxiv.org/abs/..."
published: "..."
retrieved_at: "2026-10-23T14:18:07+00:00"
licence: "..."
reuse_level: "full-text-restricted"
permitted_use: "..."
sectors: [...]
disciplines: [...]
sha256: "..."
use_note: "Private reference copy. ..."    # restricted sources only
content: "metadata-and-abstract"            # adapter extras
---

# Title

Body in Markdown
```

Each front-matter value is JSON, so any language can parse it line by line.

### Search index (`agent/library.py`, `agent/embed.py`)

`build/library.db` (SQLite) holds `sources`, `docs`, an FTS5 table `search` (catalog records plus corpus chunks of about 1200 characters, with a `tags` column of codes, taxonomy names and country names) and an optional `vectors` table.

Ranking: the query is expanded through `catalog/search-concepts.yaml` (e.g. `carbon` → `co2`) and rows covering more query concepts rank first, then BM25 (name weighted 3, text 1, tags 0.4). Rare query concepts (measured product/process codes) form a third ranking pool. Per-kind candidate pools (50 each) are merged by reciprocal rank fusion (`k=60`), with technology cards boosted 1.3 and regional records `sea` 1.25 / `apac` 1.15. With vectors present, the vector ranking joins the same fusion; the Postgres `hybrid_search_kind` function mirrors this. Embeddings use local fastembed (default `BAAI/bge-small-en-v1.5`, 384 dims): `agent/embed.py` stores passage vectors, while the server holds one persistent model per process for queries (warmed at startup, with a bounded query-vector cache). If vectors or the query embedder are unavailable the search stays keyword-only and reports `search_mode: "keyword-only"`; `library_stats()` reports `semantic_search` and `query_embedder`.

### MCP server (`agent/server.py`)

One server, three doors. Over stdio it serves local MCP clients; with `--http` it also serves the
REST API under `/api` (`agent/api.py`) and the HTML interface (`agent/web.py`). **32 tools**
(full reference in [MCP.md](MCP.md)):

| Group | Tools |
| --- | --- |
| Search and reading | `search`, `get_source`, `get_document`, `list_documents`, `list_by_tag`, `taxonomy` |
| Technology cards | `get_technology`, `compare_technologies`, `find_figures`, `list_technology_register`, `get_register_entry`, `list_gaps` |
| Vendors, equipment, projects | `list_vendors`, `get_vendor`, `list_equipment`, `get_equipment`, `list_projects`, `get_project` |
| Products, drawings, materials | `list_products`, `get_product`, `list_drawings`, `get_drawing`, `list_materials`, `get_material` |
| Reference | `list_glossary`, `get_glossary_term`, `list_standards`, `get_standard` |
| Library state | `library_stats` |
| Postgres layer (needs `DATABASE_URL`) | `sql_query`, `db_catalog`, `graph_neighbors` |

It works with mcp 1.x (FastMCP) and 2.x (MCPServer), builds the index on first start if missing,
and nothing in it is specific to one AI vendor.

Every request that reaches `/mcp` or `/api/*` carries a bearer, verified by
`RequireHilirToken` (`agent/server.py`) through `agent/auth.py`: a JWT is verified locally
(EdDSA via the issuer's JWKS, `iss` + `aud`); an opaque estate key is resolved by RFC 7662
introspection at Access with the `techlib-api` client credentials (60 s cache, fail-closed). The
`catalog:read` scope is the precondition; each tool is still free to apply its own rules.


### HTML interface (`agent/web.py`)

Server-rendered pages, one inline stylesheet (the estate Flare Triad tokens plus techlib's
petroleum-gold `--client` accent), no framework and no external requests. `_page()` is the frame
every page renders in: a top bar (brand, one search, account), the index rail (`RAIL_GROUPS`;
a `<details>` menu below 960 px, no JS) and an optional tab row (`subnav`, used by `/database/*`).
The technology card is a datasheet (`_technology_datasheet`): its block diagram is drawn by
`_process_svg` from `technologies.edges(card)` — layers by longest path, top to bottom, recycles
dashed through the right gutter — so it renders offline; card gaps render as HOLD notes. Every record
page (equipment, product, material, source) uses the same `_datasheet()` frame; every list page is a
`_pg_head` + `_toolbar` + register table.
The database pages (`/database/*`) use the same heads and register tables. The two canvas
views (`GRAPH_JS`, `ATLAS_JS`) read their colours from the theme tokens: custom properties
read back unresolved (`light-dark(...)`), so each token is resolved through a hidden probe
element's computed colour and re-read when `data-theme` or the OS scheme changes. The MCP
and REST surfaces still return `block_diagram_mermaid` for agents.
Theme: tokens use `light-dark()`; `THEME_HEAD` (inline, in `<head>`) applies the estate-wide
`hilir.theme` cookie (`.hilir.app`, shared with www.hilir.app and Access) as `<html data-theme>`
before first paint, and the Auto · Light · Dark selector (top bar; inside the Menu on phones)
writes it.

### Authentication and authorization (`deploy/`, `agent/auth.py`, `agent/web.py`)

Access (`https://access.hilir.app`) owns identity; this repository owns authorization. Full model
and the do-not-reintroduce list: [AUTH.md](AUTH.md).

| File | Job |
| --- | --- |
| `deploy/frontend/src/index.ts` | `/login`, `/auth/callback`, `/logout`, token resolve/refresh, forwards the bearer |
| `deploy/backend/src/index.ts` | `machineGate` — verifies the bearer before anything crosses the tunnel |
| `agent/auth.py` | container verifier: JWT via `PyJWT` + `PyJWKClient` (EdDSA), opaque key via RFC 7662; userinfo identity cache |
| `agent/web.py` | `_account()` — bearer → email (userinfo) → account row → role; every page gated |
| `agent/server.py` | `RequireHilirToken` ASGI gate for `/mcp` and `/api/*` |

Acceptance is two credentials resolving to one identity shape: an Access **JWT** (`aud` = a
registered resource origin) or a person's **estate key** (opaque; introspected at Access with the
`techlib-api` client). The only write in the application is an account row in `library.account`,
admin-gated.

### Postgres layer (`db/`, `agent/graph.py`, `tools/load_postgres.py`, `agent/pg.py`)

An optional second home for the data: schema `og` on `hilir-postgres-1` with pgvector embeddings, full-text
search and a property graph (`node`/`edge`) that links sources, documents, cards, register
entries, organisations and gaps; every edge is a recorded fact or a named matching rule with its
evidence in `props`. `tools/load_postgres.py` replaces every table in one transaction (pipeline
mode over the WAN), open-licence text only by default. The server, the REST API's SQL console and
the web UI read it through `agent/pg.py` as role `og_mcp_read` — SELECT-only grants plus forced
read-only transactions plus a single-statement guard. Details in [POSTGRES.md](POSTGRES.md).

**Postgres is the live read layer (decision #34):** every web page, `library_stats` and every MCP
`get_*`/`list_*` tool reads it first and falls back to the baked SQLite index automatically (a page
shows a notice when the fallback answered), so MCP and REST report the same numbers and a publish
reaches every surface without a deploy. `og.vendor.record` and `og.equipment.record` hold the full
catalog record as `jsonb`, so `get_vendor`/`get_equipment` serve sources, aliases, notes and dates
straight from the database; `document.body`, `vendor.aliases`, `equipment.sources` and
`source.embedding` back the UI's full-document renders, the coverage queue, the equipment detail
panel and source search.
Publish pipeline: `tools/build.py` → `agent/library.py build` → `agent/embed.py --incremental`
(vectors cached by (kind, ref) + text hash, so only changed rows embed; the run records the model
name in `info('model')`) → `tools/load_postgres.py` (one transaction) — data changes go live on both
readers with no deploy. Query embedding at serving time uses one persistent local fastembed model
per server process (warmed at startup) and a bounded in-process query-vector cache; it never calls an
external embedding API.

### Hosting (`deploy/frontend`, `deploy/backend`, `deploy/docker`)

Two Cloudflare Workers and one consolidated container (topology, secrets and the publish procedure:
[HOSTING.md](HOSTING.md)).

| Piece | Hostname | Does |
| --- | --- | --- |
| frontend Worker (`deploy/frontend`) | `techlib.hilir.app` | `/login`, `/auth/callback`, `/logout`, token refresh; forwards the bearer inward |
| backend Worker (`deploy/backend`) | `techlib-api.hilir.app` | the MCP + REST door: `machineGate` verifies an Access JWT (aud = a registered origin) or a person's estate key before anything crosses the tunnel; re-attaches `x-api-key` as `Authorization: Bearer` |
| consolidated container (`techlib-app-1`) | via Caddy only | `agent/web.py` (all library pages, `/admin`) plus `agent/server.py --http` (`/mcp`, `/api/*`) on the same process |

The container builds the SQLite fallback index without stored vectors (the live vectors come from
the publish pipeline into Postgres), warms one persistent local `fastembed` query model under
`/app/.cache/fastembed` at build/startup (2 CPU / 2048 MB compose limit), reads `hilir-postgres-1`
live, and re-verifies the bearer itself (`agent/auth.py`) before answering. `x-origin-token` gates
Caddy. It reads `DATABASE_URL`/`USER_STORE_URL` from its own compose env — the former per-request
`x-user-store-dsn` header was retired 2026-11-07.


### Automation

There are no GitHub Actions workflows (owner policy, decision #48, 2026-12-09): GitHub stores the
repository only. Builds, tests, verification and deploys run on the Mini PC.
`deploy/local-images.sh` handles the container path: it builds the consolidated image
(`deploy/docker/Dockerfile.frontend`) for `linux/amd64` (seeding the gitignored
`vendor/fastembed-cache` from the workstation's `/tmp/fastembed_cache` so the model warm step is
offline), copies it with `scp`, checks `sha256sum` on the box, loads it with `sudo vps load` and
activates it with `sudo vps up techlib`; ghcr is not in the path and the VPS never builds it.
Collection commands that used to live in `refresh.yml` are run by hand on the Mini PC.

## Design choices

- **Files over services.** Records, corpus and logs are JSON and Markdown in git, so any tool or agent can read them without the server.
- **Licence travels with content.** Every document and every search result carries its licence and reuse level.
- **Verification is a log, not edits.** Findings are replayable and auditable.
- **One index, two retrieval modes.** Keyword search works with no model download; embeddings are an add-on.
- **The database is read-only by construction.** Agent-written SQL runs as `og_mcp_read`: SELECT-only grants, forced read-only transactions and a single-statement guard — independent layers, so one mistake cannot expose writes.
- **Identity is one model, two credential shapes.** A browser JWT and a machine estate key resolve to the same identity before any app logic sees them; no hop trusts the previous hop's answer.
- **Vendor-neutral by construction.** Nothing in `agent/` or the docs assumes a particular assistant, model or IDE; AGENTS.md is the single entry point for every agent and person (decision #12).


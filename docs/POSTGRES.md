# Postgres, vectors and the knowledge graph

> **Current state (2026-12-03):** the live database is self-hosted **`hilir-postgres-1`**
> (`pgvector/pgvector:pg18`, database `techlib`) on Leaseweb `100.125.84.102`, not Neon. The
> container reads it through `DATABASE_URL` (role `og_mcp_read`, SELECT-only); `USER_STORE_URL`
> (role `library_app`) reads and writes schema `library`. Neon is **retired** (decisions #46–#47).
> Character-for-character the schema and loader are unchanged; only the host moved.

An optional second home for the library: one Postgres database that holds the catalog, the
corpus passages, the technology cards, embeddings for semantic search (pgvector) and a graph that links every
entry to the others. The files in the repository stay the master copy; the database is rebuilt from them.

## What is in it

Schema `og`, defined in [db/schema.sql](../db/schema.sql):

| Table | Holds |
| --- | --- |
| `source`, `source_tag` | One row per catalog record; sector, discipline and region tags; an embedding and a full-text index |
| `document`, `chunk` | Corpus documents and their passages. `document.body` and `chunk.body` hold every collected document's text (licence and reuse_level are recorded labels). `chunk.embedding` is a 384-dimension vector; `chunk.tsv` is the full-text index |
| `technology` and its children | Cards: `technology_alias`, `technology_source`, `technology_figure` (performance and cost figures with unit, year, basis, source URL), `technology_supplier`, `technology_gap` (what is missing, why, where to look) |
| `vendor` | The vendor directory: one row per curated record with aliases, roles, products, the card ids it supplies, an embedding and a full-text index |
| `equipment` | The equipment catalog: one row per equipment class (boilers first) with `specifications` (range/basis/source jsonb), `vendor_models`, `vendors[]`, `technologies[]`, `gaps`, the record's `sources`, an embedding and a full-text index |
| `product`, `drawing` | Product-catalog records with printed specifications, and citable PFD/P&ID/schematic records; both carry `record jsonb`, `search_text`, embeddings and weighted `tsv`, and are searchable as kinds `product` and `drawing` |
| `material` | Engineering material records with `record jsonb`, `search_text`, embeddings, full-text search and category/supplier arrays; searchable as kind `material` |
| `register_entry` | The register of about 300 technologies, linked to a card where one exists |
| `node`, `edge` | The knowledge graph (below) |

Separate from `og`, schema `library` ([db/library.sql](../db/library.sql)) holds the admin layer's
durable data: `library.account` (the identity link — email, name, `role` `user`|`admin`) and
`library.event` (sign-ins, page views and searches). It is deliberately outside `og` — the library
reload truncates and reloads `og`, and must not wipe accounts or analytics. The container writes
through the least-privilege role `library_app` (SELECT/INSERT/UPDATE/DELETE on those two tables
only), whose DSN is the `USER_STORE_URL` secret; the role is provisioned from
[db/library.sql](../db/library.sql). Library reloads do not touch schema `library`.

**Since the estate migration (2026-11-06, decision #35)** identity comes from hilir Access, so
`library.account` no longer holds credentials: the `hash` column and `library.api_key` are
vestigial — no application code reads them, and keys are issued and revoked at Access, not here.
The account row only decides this app's role and is matched by the email the userinfo endpoint
returns.

Views and functions: `v_gap`, `v_technology_co_citation`, `graph_neighbors(start, depth, rels)`,
`hybrid_search(q, qvec, k, sector, discipline, region, reuse_level)` (full-text and vector ranks
fused over chunks, cards, vendor records, equipment classes and catalog sources; every argument
after `q` is optional, and `discipline`/`region` filter sources and passages only, while
`reuse_level` compares the source's level), `refresh_similarity(k, min_sim)`.

`hybrid_search` ranks the keyword pool by **concept coverage, then density**: the query is expanded
through `og.search_concept` (seeded by the loader from `catalog/search-concepts.yaml`, the same file
the SQLite path reads) and a record covering more of the query's concepts outranks one that repeats
a single word. Each kind contributes up to 50 candidates to the fusion, so 15,000 passages cannot
crowd out the curated records. The four curated tables carry a `search_text` column — the exact
string the SQLite index holds (`technologies.search_text`, `library.vendor_text` /
`equipment_text` / `project_text`) — and a `tsv` generated as
`setweight(name,'A') || setweight(search_text,'B')`, so both paths index the same words and a name
match weighs more than a body match.

`hybrid_search_kind(q, qvec, k, sector, discipline, region, reuse_level, kind_filter)` is the same
search with the kind applied **inside** the ranking — the MCP `search` tool passes it, because
filtering a global top-k afterwards returned nothing for equipment, projects and passages (the
curated kinds outscore them). `hybrid_search` is a wrapper that calls it with no kind filter, so a
schema apply never breaks a running client. A query with no words returns no rows.

A third pool fuses in records that carry a **rare** query concept. `og.search_term` holds the
document frequency of every lexeme (filled by the loader with `ts_stat`, one pass over the chunk and
curated `tsv`s); a concept whose rarest term appears in at most 1% of records (floor 8) is treated as
a qualifier — a product or process code — and records carrying it enter the fusion with their own
rank. That is what makes `KS-1 solvent` return the amine card first instead of the solvent cards a
common word happens to favour: production frequencies put codes at 0.03–0.8% and ordinary domain
words at 3–27%. An empty or unfilled `search_term` simply produces no rare pool, so the behaviour
degrades to coverage-and-density, never to an error.


## The graph

Every node id is `<kind>:<key>`: `source:netl`, `document:corpus/...md`, `technology:ccs-cryogenic`,
`register:CCS/...`, `org:honeywell-uop`, `vendor:wartsila`, `equipment:boiler-hrsg`, `sector:CCS`, `discipline:PRC`,
`region:sea`, `country:MY`, `gap:<card>:<n>`.

| Relation | From, to | Where it comes from |
| --- | --- | --- |
| `published_by` | source, org | catalog `publisher_org` |
| `in_sector`, `covers_discipline`, `in_region`, `in_country` | source, document, technology, register entry to a code | catalog tags; document sectors as the index computes them |
| `from_source` | document, source | document front matter |
| `cites` | technology, source | the card's `sources[].source_id` |
| `cites_document` | technology, document | a card source URL that equals a collected document's URL |
| `supplied_by` | technology, product or material to org/vendor | the card's `suppliers`; a product's manufacturer; a material's suppliers |
| `supplies` | vendor, technology | the vendor record's `technologies` list |
| `supplies_equipment` | equipment, vendor | the equipment record's `vendors` |
| `uses_equipment` | technology, equipment | the equipment record's `technologies` |
| `used_in` | material, equipment | the material record's `equipment` |
| `depicts` | drawing, equipment or technology | the drawing record's `equipment` / `technologies` |
| `documents` | product, equipment | the product record's `equipment` |
| `uses_technology` | project, technology | the project record's `technologies` |
| `built_by`, `offtaker_of` | project, vendor | the project's owners/contractors and offtakers (`vendor_id`) |
| `has_source` | org, source | a card supplier that names a catalogued `source_id` |
| `alias_of` | org, vendor | a card supplier name matching a vendor record's name or aliases |
| `realised_by` | register entry, technology | the register name matches a card name or alias |
| `example_supplier` | register entry, org | the register's examples column; not verified |
| `alternative_to` | technology, technology | same sector and a shared category head or shared applications; weight explains it |
| `mentions` | document, technology | the card name or an alias appears in the document at least 3 times or in its title; the matched terms are stored in `props` |
| `has_gap`, `look_in` | technology to gap; gap to source | the card's `gaps` |
| `similar_to` | technology, technology | cosine similarity of embeddings, from `refresh_similarity()` |

Every edge except `similar_to` is a recorded fact or a named matching rule with its evidence in `props`; the
graph adds nothing that is not in the catalog, cards, register or documents. `python tools/load_postgres.py
--dump-graph build/graph` writes the same graph as `nodes.jsonl` and `edges.jsonl` for any other graph tool.

## Load it

```
pip install -r requirements-postgres.txt
export DATABASE_URL='postgresql://user:password@host/dbname?sslmode=require'   # never commit this
psql "$DATABASE_URL" -f db/schema.sql    # once; idempotent (IF NOT EXISTS / OR REPLACE throughout)
python tools/load_postgres.py
```

Against the self-hosted instance, load with the **loader** DSN; the read-only DSN is for the
server afterwards (see the next section). The load replaces every table in one transaction and runs
inside a psycopg pipeline, which batches the round trips: it finishes in about half a minute, where
per-row round trips took 13+ minutes and the connection usually died first.

Two operational rules on `hilir-postgres-1`:

- **Run the load as the role that owns the tables and sequences.** The live tables are owned by
  `postgres`; `techlib_owner` can read and write rows but cannot advance `technology_gap_id_seq`
  (the loader fails with `must be owner of sequence ...`). Use the `postgres` password from
  `/mnt/vault/secrets/postgres.env`, not the container's `techlib.env`.
- **Clear idle read transactions first.** A connection left `idle in transaction` as `og_mcp_read`
  holds `AccessShareLock` on every `og` table and blocks `TRUNCATE` indefinitely. Run this as
  `postgres` before the load:

  ```sql
  SELECT pg_terminate_backend(pid)
  FROM pg_stat_activity
  WHERE datname = 'techlib' AND usename = 'og_mcp_read' AND state = 'idle in transaction';
  ```

  The app reconnects on the next request; the terminated session is a leaked transaction, not
  application data. The role also carries `idle_in_transaction_session_timeout = 5min`, so a future
  leak is reaped automatically without waiting for the next publish.
The schema itself is applied once with `psql -f db/schema.sql` (idempotent — safe to re-run); the
loader only truncates and refills. Rules the load keeps:

- Every collected document's text is loaded (`reuse_level` is a recorded label, not a serving gate), so search covers all passages. A human decides what is published or redistributed outside the library; the old `--include-restricted` flag is accepted as a no-op for compatibility.
- Embeddings come from the local index `build/library.db` when it has them — run `python agent/library.py build && python agent/embed.py` **before** the load (on the Mini PC, where fastembed is installed). `--embeddings fastembed` computes them during the load instead. Without either, the database still works with keyword search and the graph; load again once embeddings exist. At serving time the container embeds queries with one persistent local `fastembed` model (warmed at startup; `/app/.cache/fastembed`) and caches recent query vectors in-process; no external embedding API is called. If the query embedder is unavailable, `hybrid_search_kind` still runs with `qvec = NULL` (keyword + rare-term pools) and `search` marks rows `search_mode: "keyword-only"`.
- No secrets in the repository: the connection string stays in `DATABASE_URL` or a password manager.

## Read-only access for the MCP server and the web UI

The server never connects as the owner. Run these once, against the **owner** DSN, to create the
read-only role from [db/readonly.sql](../db/readonly.sql) and print the DSNs to use with it:

```
export DATABASE_URL='postgresql://owner:password@host/dbname?sslmode=require'   # owner DSN
psql "$DATABASE_URL" -f db/readonly.sql   # once; idempotent (role, grants, DO-block CONNECT grant)
export OG_READONLY_PASSWORD='<at least 16 characters>'
python tools/load_postgres.py --grant-readonly   # binds the password, prints the DSNs
```

The role and its grants (including `GRANT CONNECT`, resolved server-side by the DO block) come from
db/readonly.sql; `--grant-readonly` binds only the password (through psycopg's `%s` quoting, so no
secret is in the file, the repository or shell history). It is idempotent. The printed read-only DSN
is the one the server uses: keep it at `~/.config/hilir-tech-library/db-readonly.url` (mode 600,
never in the repo) and put it in the container env as `DATABASE_URL` in
`/srv/hilir/techlib/.env` (see docs/HOSTING.md).

Three layers protect the database:

| Layer | What it enforces |
| --- | --- |
| Role grants | `og_mcp_read` gets `USAGE` on schema `og` and `SELECT` on all its tables, current and future (default privileges); no INSERT, UPDATE, DELETE or DDL |
| Role settings | `ALTER ROLE og_mcp_read SET default_transaction_read_only = on` and `statement_timeout = '15s'`, so even a future grant mistake cannot write or hang |
| `agent/pg.py` | Every statement is one comment-free `SELECT`/`WITH` (banned keywords rejected), run in its own `READ ONLY` transaction that starts with `SET LOCAL statement_timeout` and `SET LOCAL search_path` (the only SET forms the pooler cannot lose); at most 500 rows and 2,000 characters per cell |

Who uses the role: the MCP tools `sql_query`, `db_catalog` and `graph_neighbors` (they answer
`database not configured` when `DATABASE_URL` is unset), and the web pages under `/database` — row
counts, the SQL console, hybrid search and the graph browser.

The live database is `hilir-postgres-1` (`pgvector/pgvector:pg18`, database `techlib`) on the
Leaseweb VPS; the container's `DATABASE_URL` and `USER_STORE_URL` come from `/srv/hilir/techlib/.env`.
Neon is retired (decision #46).

## Example queries

```sql
SET search_path = og, public;

-- Cards that cite the same sources as one card
SELECT * FROM v_technology_co_citation WHERE a = 'ccs-cryogenic' OR b = 'ccs-cryogenic';

-- Everything within two hops of CO2-EOR through citations and suppliers
SELECT * FROM graph_neighbors('technology:ups-co2-eor', 2, ARRAY['cites', 'supplied_by', 'mentions']);

-- Keyword search (pass a query vector as the second argument for semantic ranking)
SELECT * FROM hybrid_search('CO2 storage Malay Basin', NULL, 10);

-- What is still missing for upstream cards, and why
SELECT name, field, item, reason_code, action FROM v_gap WHERE sector = 'UPS' ORDER BY name;

-- Semantic neighbours of a card
SELECT dst, weight FROM edge WHERE src = 'technology:h2-lohc' AND rel = 'similar_to' ORDER BY weight DESC;
```

## Tests

`python -m pytest -q tests/test_graph.py` checks the graph without a database. Set `TEST_DATABASE_URL` to a
scratch Postgres with pgvector to also run the load test (it truncates schema `og`).

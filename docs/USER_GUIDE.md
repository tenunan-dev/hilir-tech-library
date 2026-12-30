# User guide

For people and AI agents who want to use the library, not change it.

## 1. Ways in

| Way | Best for | Needs |
| --- | --- | --- |
| Read the files | Quick look, any tool, any agent | Nothing |
| MCP server (local) | AI assistants that support MCP (Claude Desktop, Claude Code, Cursor, VS Code, others) | Python 3.10+ |
| Python module | Scripts and pipelines | Python 3.10+ |
| Hosted MCP/REST by URL | Cloud agents such as Microsoft Copilot Studio, claude.ai connectors | A hilir Access account: an Access access token or your estate key, see [AUTH.md](AUTH.md) |
| Web interface | Browsing in a browser | A hilir Access account, at https://techlib.hilir.app |

### Read the files

- `catalog/index/README.md`: counts by sector, region and reuse level.
- `catalog/index/<CODE>.md`: sources per sector or discipline, Asia Pacific and Southeast Asia first. Example: `catalog/index/H2.md` for hydrogen.
- `catalog/catalog.jsonl`: every record, one JSON object per line. Load it into a dataframe, a vector store or an agent's context.
- `corpus/<source-id>/*.md`: collected documents. The front matter says the licence.

### MCP server

```
git clone https://github.com/tenunan-dev/hilir-tech-library.git
cd hilir-tech-library
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-agent.txt
python agent/library.py build
pip install fastembed && python agent/embed.py      # optional for local search: same vectors as Postgres
```

The hosted service already carries stored vectors in Postgres and a persistent local query model;
the local checkout needs `embed.py` only to add vectors to its own SQLite fallback index.

Register it with your MCP client, using absolute paths:

- Claude Desktop: in `claude_desktop_config.json`, under `mcpServers`, add `"hilir-tech-library": {"command": "<repo>/.venv/bin/python", "args": ["<repo>/agent/server.py"]}`, then restart the app.
- Claude Code: `claude mcp add -s user hilir-tech-library -- "<repo>/.venv/bin/python" "<repo>/agent/server.py"`.
- Other clients (Cursor, VS Code, Windsurf, Gemini CLI, Codex CLI and so on): add a stdio server with the same command and argument in that client's MCP settings.

Tools (32):

| Tool | Use it to |
| --- | --- |
| `search(query, kind, sector, discipline, region, reuse_level, limit)` | Find sources (`kind="source"`), passages from documents (`kind="chunk"`), technology cards (`kind="technology"`), vendor records (`kind="vendor"`), equipment classes (`kind="equipment"`), or all of them |
| `get_source(source_id)` | Read a source's full record and list its documents |
| `get_document(path)` | Read a document in full, using the `path` from a search result |
| `list_by_tag(code, region, reuse_level, source_type)` | Browse, e.g. all `ROT` sources in `sea` |
| `compare_technologies(sector, maturity, application)` | Compare technology options (e.g. all CCS routes for cement), commercial first |
| `list_vendors(role, sector, query)` and `get_vendor(vendor_id)` | The curated vendor directory: who supplies a technology, with roles, products and the pages each record was written from |
| `list_equipment(type, query)` and `get_equipment(equipment_id)` | The equipment catalog: specification ranges with basis and source, vendor model lines, the cards that use the class, and its gaps |
| `list_technology_register(code, maturity, query)` | The register of about 300 technologies across all sectors (indicative); entries with a card link to `get_technology` |
| `list_gaps(sector, field, reason_code, include_no_card)` | What the cards still lack (costs, TRL, performance, plants, status), why, where to get it and the next action; tell users when the library cannot answer yet |
| `get_technology(technology_id)` | One technology card: principle, process steps and equipment, a Mermaid block flow diagram, costs with basis, suppliers, reference plants, sources |
| `library_stats()` | Check what is indexed and whether semantic search is on |
| `db_catalog()` | The Postgres layer's tables, views and functions — read this before writing `sql_query` statements |
| `sql_query(sql, max_rows=100)` | Run one read-only `SELECT`/`WITH` against schema `og` (needs `DATABASE_URL`; on the hosted server it is already set) |
| `graph_neighbors(node, depth, rels)` | Walk the knowledge graph from a node such as `technology:ccs-cryogenic`, `vendor:wartsila`, `equipment:boiler-hrsg` or `source:netl` |

Example questions for an assistant with the server connected:

- "Which Southeast Asian sources cover LNG liquefaction technology?"
- "Find recent papers on PEM electrolyzer degradation and summarise them with citations."
- "List open-licence sources for carbon capture."
- "What CCS options exist for a cement plant, on the market and in the lab, with block diagrams, equipment and costs?" The assistant should call `compare_technologies(sector="CCS", application="cement")`, then `get_technology` for each, and render the Mermaid diagrams.

- "Which technology cards cite the same sources as amine capture?" The assistant can call `sql_query` with `SELECT * FROM v_technology_co_citation WHERE a = 'ccs-amine-post-combustion' OR b = 'ccs-amine-post-combustion'` (after `db_catalog`).

Technology cards are also readable without the server: `catalog/index/technologies-CCS.md` (comparison table and diagrams) and `catalog/technologies.jsonl`. Costs are only comparable when their basis matches: check the dollar year, plant type, capture rate and scope given with each figure.

### Python module

```python
import sys; sys.path.insert(0, "agent")
import library
library.build()
for hit in library.search("hydrogen compressor", region="apac", limit=5):
    print(hit["title"], hit["url"], hit["reuse_level"])
```

Command line: `python agent/library.py search hydrogen compressor`.

### Connect from a cloud agent (by URL)

The hosted doors are behind **hilir Access**, the estate's identity provider. There is no library
API key; the model is in [AUTH.md](AUTH.md).

| Door | URL | Auth |
| --- | --- | --- |
| MCP (Streamable HTTP, stateless) | `https://techlib-api.hilir.app/mcp` | `Authorization: Bearer <Access access token>` (aud = `https://techlib-api.hilir.app`), **or** your estate key as `Authorization: Bearer <key>` / `x-api-key: <key>` |
| MCP — Copilot Studio profile (2 tools) | `https://techlib-api.hilir.app/mcp/copilot` | Same auth. `techlib_tools` + `techlib_call` reach all 32 tools with complete results |
| REST | `https://techlib-api.hilir.app/api/...` | same; the full route list is at `/api/openapi.json` |
| Web UI | `https://techlib.hilir.app` | browser sign-in at `https://access.hilir.app` |

Agents that cannot do a browser flow use a key: issue one at `https://access.hilir.app` and send it
in either header. One-shot `tools/call` works because the transport is stateless. The server
advertises its requirements at
`https://techlib-api.hilir.app/.well-known/oauth-protected-resource` (served anonymously).

### Browse in a browser

The hosted server also serves an HTML interface at https://techlib.hilir.app. Click **Sign in** and
you are redirected to `https://access.hilir.app`; sign in there and you come back. A session cookie
keeps you signed in; **Sign out** visits Access's end-session endpoint. Any page without a valid
session redirects to sign-in. Your role (which only decides whether you can manage account rows on
`/admin`) comes from your row in `library.account`.

Every page has the same frame: a top bar with one search box, and an index rail on the left that
groups the library the way an engineer looks for things — **Technologies** (cards, compare,
register, gaps), **Supply chain** (vendors, equipment, products, materials), **Evidence** (sources,
documents, standards, drawings, glossary), **Deployment** (projects) and **Database**. On a phone
the rail folds into the **Menu** button. The **Auto · Light · Dark** switch in the top bar (in the Menu on a phone)
sets the colour theme; Auto follows your system, and a choice made here also applies on
www.hilir.app and hilir Access.

| Page | Shows |
| --- | --- |
| `/` | One search box, card counts by sector and by discipline, cards by maturity, and the library's holdings |
| `/search?q=...` | Results grouped by kind as register tables — technology cards, vendors, equipment, projects, products, drawings, materials, sources — then matching passages, with jump links between the groups |
| `/technologies`, `/technologies/{id}` | Comparison table; one card as a datasheet: a numbered section index, the process drawn as a block diagram (SVG built from the card's own steps, no external script), the figures schedule (value, year, basis and source for every performance and cost figure), reference plants, suppliers, advantages and limitations, **holds** (the card's gaps: what the sources could not confirm, why, and what would close it) and sources |
| `/vendors` | The vendor directory as one table (vendor, country, roles, the cards it supplies, website and graph links); the coverage queue stays empty unless a new card names a supplier the directory lacks, and generic card descriptions are listed as notes |
| `/equipment`, `/equipment?id=…` | The equipment catalog as a table (type and counts of specifications, vendors, cards and holds); one class opens as a datasheet: description, specifications schedule with basis and source, vendor model lines, the cards that use it, holds, sources |
| `/products`, `/products?id=…` | Vendor product lines as a table; one product opens as a datasheet with the specifications printed on the manufacturer's page, each with its source, plus the equipment classes it serves |
| `/materials`, `/materials?id=…` | Engineering materials as a table; one material opens as a datasheet with its sourced properties |
| `/drawings` | Citable PFDs, P&IDs and schematics as a table: what each shows, publisher, reuse terms, and a link to the publisher's copy |
| `/register`, `/sources`, `/sources/{id}`, `/documents`, `/documents?path=...`, `/gaps`, `/projects`, `/standards`, `/glossary` | Each list is one filterable table; a source record opens as a datasheet (coverage, licence and use, verification, collected documents); document text; missing inputs grouped by card |
| `/database` | Row counts with plain names, then the tables, views, functions and example queries as tables (each example opens and runs in the SQL console) |
| `/database/sql` | Read-only SQL console; results as a table with a sticky header, `null` shown as such |
| `/database/search` | Hybrid keyword + vector search over passages, cards and vendor records |
| `/database/map` | The atlas: the whole knowledge graph as a constellation of node kinds, with live node and edge counts |
| `/database/graph` | The knowledge graph as an interactive network: search a node, filter relations (folded under **Relations**), click for details, double-click to expand. Network and atlas follow the Auto / Light / Dark theme |
| `/admin` | Admin only: account rows and roles, sign-ins and searches |

SQL console rules: one `SELECT` or `WITH` statement against schema `og`, no semicolons and no
comments, at most 500 rows (default 100). The statement runs as a read-only role with a 15 second
statement timeout, so it cannot change anything.

`/database/search` fuses keyword and vector ranking when the server can embed the query. The hosted
copy keeps one persistent local `fastembed` query model under `/app/.cache/fastembed` (warmed at
startup, no external embedding API) and caches query vectors, so it shows "semantic" whenever the
query embedding succeeds; a local server with fastembed installed and the index embedded behaves the
same way. When the embedder or its model is unavailable, search degrades to keyword-only ranking —
`library_stats()` reports `semantic_search` and `query_embedder`, and rows carry
`"search_mode": "keyword-only"`. Run `SELECT * FROM hybrid_search('CO2 storage', NULL, 10)` in the
console for keyword ranking anywhere.

The graph browser takes node ids of the form `<kind>:<key>`, for example `technology:ccs-cryogenic`,
`source:netl`, `org:honeywell-uop`, `vendor:wartsila`, `region:sea` or `register:CCS/<name>`. The
atlas at `/database/map` shows every node kind as a bubble sized by its live count with the relations
between them; clicking a bubble opens the network view at that kind's most connected node. The full
node id and relation list is in [POSTGRES.md](POSTGRES.md).

## 2. Using results responsibly

Every result carries `licence`, `reuse_level` and `permitted_use`. These are recorded labels, not a
serving gate: every stored text can be read and used to answer, and the agent decides whether it is
useful. A human decides what is published or redistributed outside the library.

| reuse_level | Meaning |
| --- | --- |
| `full-text-open` | Open licence; collected text is searchable and served, with attribution under the stated licence |
| `full-text-restricted` | No open licence; collected text is searchable and served with labels and a use note — read it, cite the url, and let a human decide what to publish or share |
| `summary-only` | Our own summary and extracted facts, with a link; no stored text |
| `catalog-only` | Catalog record and link only |

Always cite the `url`. Records marked `unverified` have not had their terms checked yet; treat their `reuse_level` as provisional.

## 3. What is in it

See `catalog/index/README.md` for current numbers and [CURRENT-ARCHITECTURE.md](CURRENT-ARCHITECTURE.md) for the live map. The corpus currently holds metadata and abstracts from OSTI and arXiv; most catalog sources are reference links.

### Starter searches by project

| Project | Searches that work |
| --- | --- |
| CCUS | `carbon capture amine`, `CO2 compression`, `saline aquifer storage`, `Boundary Dam` |
| Urea | `ammonia urea`, `urea CO2 stripping`, `Stamicarbon`, `urea plant Indonesia` |
| LNG | `C3MR mixed refrigerant`, `boil-off gas reliquefaction`, `Air Products`, `PFLNG Dua` |
| Biomass | `biomass gasification`, `BECCS`, `anaerobic digestion`, `Valmet` |
| Power | `combined cycle HRSG`, `heavy-duty gas turbine`, `GE Vernova`, `Kimanis` |

Use the expansion rather than the acronym where possible. The glossary now resolves `CCUS`,
`C3MR`, `MRV`, `BECCS`, `904L`, `AP-X` and `UASB`, but a bare `CCUS` search still ranks
sources/documents before the capture cards, so search `carbon capture` with `sector=CCS`.
The detailed search limits and coverage gaps are in [MCP.md](MCP.md) §4.

## 4. Keeping your copy current

```
git pull
python agent/library.py build && python agent/embed.py   # rebuild after each pull
```

GitHub is repo storage only (decision #39): the refresh and link-check recipes are manual. Run them by hand, or run the same commands locally.

## 5. Troubleshooting

| Symptom | Fix |
| --- | --- |
| MCP client shows no tools | Use absolute paths; restart the client fully; run the command by hand to see errors |
| `library_stats` shows 0 vectors | Run `python agent/embed.py` after `library.py build` |
| Search misses new documents | Rebuild the index after `git pull` |
| Path contains `&` or spaces | Quote it in shell commands; JSON configs need no escaping |

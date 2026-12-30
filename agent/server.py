"""MCP server exposing the library to agents (Claude Desktop, Claude Code, any MCP client).

    pip install -r requirements-agent.txt
    python agent/library.py build
    python agent/server.py                      # stdio, for agents on this machine
    python agent/server.py --http --port 8000   # streamable HTTP at /mcp, for hosted agents
                                                # (Copilot Studio, claude.ai connectors, others),
                                                # plus a REST API under /api (see agent/api.py)
An HTML web interface (cards, catalog, gaps, database console) is served under / — see agent/web.py; set DATABASE_URL (a read-only DSN) to enable the Postgres-backed tools.

HTTP mode requires a hilir Access bearer token (Authorization: Bearer <access
token>, forwarded by the edge, verified here against the issuer's JWKS).
All collected text is served; licence and reuse_level are recorded labels, and a human
decides what is published or redistributed outside the library.
LIBRARY_ALLOWED_HOSTS (comma-separated) enables Host header checks behind a known hostname.

Every result carries the source's licence, reuse_level and permitted_use. Agents must cite
the url.
"""
import argparse
import json
import os
import pathlib
import sys
from contextlib import asynccontextmanager

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import api  # noqa: E402
import auth as hilir_auth  # noqa: E402 — hilir Access token verification
import embed  # noqa: E402
import library  # noqa: E402
import pg  # noqa: E402
import technologies  # noqa: E402
import userstore  # noqa: E402
import web  # noqa: E402

# The PUBLIC origin of this API (RFC 9728 metadata must name it, not the Caddy
# tunnel upstream that appears in the proxied Host header).
MCP_PUBLIC_ORIGIN = os.environ.get("LIBRARY_MCP_ORIGIN", "https://techlib-api.hilir.app")

try:
    from mcp.server.mcpserver import MCPServer as Server
    try:
        from mcp.server.mcpserver.exceptions import ToolError as _ToolError
    except ImportError:  # pragma: no cover - older mcp 2.x
        _ToolError = ValueError
except ImportError:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP as Server
    _ToolError = ValueError

INSTRUCTIONS = """A curated library of public sources, technology cards, vendors, projects and figures for oil,
gas, petrochemical, power, hydrogen, CCUS, data-centre, water and industrial-decarbonisation work,
weighted toward Asia Pacific and Southeast Asia. Everything here is evidence-linked: a card, vendor,
project or figure is only recorded because a page was read, and each carries the page it came from.

TERMINOLOGY: a "card" is a technology card (one technology, with principle, process steps, suppliers,
figures, reference plants, gaps). "Sector codes" are UPS, MID, GAS, REF, PCH, PWR, H2, CCS, IDC, WWT.
"Discipline codes" are PRC, ROT, ELE, CIV, INS, MAT, HSE, DIG. Call taxonomy() when you need the exact
code list with names and subtopics rather than guessing.

ROUTING — pick the tool by the question being asked:
- "What are the options for X?" -> compare_technologies, then get_technology on the interesting ids.
  To compare cards you already know, pass technology_ids (they are returned in the order given);
  the sector/maturity/application filters are then ignored.
- "How much does X cost / how efficient is X?" -> find_figures (returns every recorded figure with
  its basis, dollar year and source url). Use get_technology when you want the whole card.
- "Who supplies X / what does vendor Y make?" -> list_vendors, then get_vendor.
- "What equipment classes exist and what are their limits?" -> list_equipment, then get_equipment.
- "Which plants or projects use X, or what is built in country Z?" -> list_projects (filter by
  status, sector or country), get_project.
- "What products / model lines supply X, and what do their spec sheets say?" -> list_products
  (filter by product_type, manufacturer or text), then get_product for the printed specifications.
- "What material should be used / what are its properties?" -> list_materials (filter by material_category),
  then get_material for the property values, basis and sources.
- "Is there a PFD or P&ID for this process or equipment?" -> list_drawings (filter by diagram_type,
  sector or text), then get_drawing for its scope, publisher, url and reuse terms. The diagram itself
  is not copied here; open the url and respect its licence.
- "What does this acronym mean?" -> get_glossary_term (or list_glossary to browse).
- "Which standard applies?" -> list_standards / get_standard (designation, title, scope, url).
- "Find me sources or text about X" -> search (kind: all/source/chunk/technology/vendor/equipment/
  project/product/drawing), then list_documents for a source's documents, get_source for the record, and
  get_document for the text.
- "What does the library not know yet?" -> list_gaps (per-card missing inputs with reason and next
  action; narrow with sector/field/reason_code — it is a few hundred rows), and
  list_technology_register for the indicative register including entries with no card. Both return
  rows that get_register_entry can then fetch individually ("code/slug-of-name").
- "How are these things connected?" -> graph_neighbors (technology, vendor, project, source nodes).
- "Give me counts / is the data current?" -> library_stats.
- Anything the tools above do not express -> sql_query against the read-only Postgres layer; call
  db_catalog first for tables, views and columns.

HOW SEARCH RANKS, so you phrase a query well: search is concept-aware, not literal. The query is
expanded through the library's concept groups (carbon = carbon + co2) and a record covering more of
the query's concepts outranks one that repeats a single word; a term that is rare in the library (a
product or process code such as KS-1, MDEA, Sulfinol) acts as a qualifier, so records carrying it
lead. `kind` narrows inside the ranking. Query the concepts you want answered rather than a phrase
you hope appears verbatim, and a query with no searchable words returns nothing.

READING TEXT: get_document pages in characters (`offset`/`limit`, default 20,000, cap 100,000) —
read `total_chars` first and page; some corpus documents exceed 2M characters. Every collected
document's stored text is served; licence and reuse_level are labels you can cite to a human.

THE CORPUS HOLDS ONE DOCUMENT PER SOURCE URL. A source page appears once, so `list_documents` and
`search` never return the same document twice and a `path` is a stable handle: re-extractions,
scheme/www variants and arXiv version suffixes (`abs/ID` and `abs/IDv3`) are the same document, and
where a metadata-only record and the full paper both existed, the full text was kept. If you cannot
find a document you expect, it is not stored or it is under the url its source publishes — not
"stored under another copy".

RULES THAT MATTER:
1. Cite the url (source_url, url, or the source note) for every factual claim you take from here.
2. licence and reuse_level are recorded labels, not a serving gate: every stored text may be read
   and used to answer, and the agent decides whether it is useful. A human decides what is
   published or redistributed outside the library. summary-only and catalog-only sources have no
   stored text.
3. A figure without its basis is not usable. Prefer figures whose basis names the scope (installed vs
   overnight vs LCOE, per kW vs per kWh, dollar year). If a card records no figure, say so and point
   at the gap rather than estimating.
4. Cards record gaps deliberately; when a gap exists, tell the user what is missing instead of filling
   it yourself.
5. Maturity and register entries are indicative unless a card exists (cards are the verified layer)."""

server = Server("hilir-tech-library", instructions=INSTRUCTIONS)
_db = None
_embedder = None
_EMBED_READY = None


def db():
    global _db, _embedder
    if _db is None:
        if not library.DB_PATH.exists():
            library.build()
        _db = library.connect()
        _embedder = embed.load_embedder(_db)
    return _db


def _warm_embedder() -> bool:
    """Load the persistent query model once at boot so the first search is not a cold start."""
    global _EMBED_READY
    try:
        import embed as embed_module
        database = db()
        name = embed_module.model_name(database)
        embed_module.embedder_for(name)(["warmup"])
        _EMBED_READY = True
    except Exception:
        _EMBED_READY = False
    return _EMBED_READY


def _query_embedder_ok() -> bool:
    """Whether a local query embedder is installed (the boot warm result when available)."""
    if _EMBED_READY is not None:
        return _EMBED_READY
    try:
        import fastembed  # noqa: F401
        return True
    except Exception:
        return False


# The last Postgres failure a tool swallowed on its way to the baked index. Reported by
# library_stats (finding F4, 2026-11-26: a client saw `vectors: 0` with no explanation and read
# the keyword-only result as "the library has nothing"), never raised.
_FALLBACK = {"reason": None}


def _record_fallback(exc: BaseException | None = None, reason: str | None = None):
    if reason:
        _FALLBACK["reason"] = reason
    elif exc is not None:
        _FALLBACK["reason"] = f"{type(exc).__name__}: {exc}"[:300]


def _semantic_backend() -> bool:
    """Does the backend serving this call hold embeddings? False ⇒ search is keyword-only."""
    if pg.configured():
        try:
            return pg.has_vectors()
        except (pg.NotConfigured, pg.DatabaseError) as exc:
            _record_fallback(exc)
    try:
        return bool(db().execute("SELECT 1 FROM vectors LIMIT 1").fetchone())
    except Exception:
        return False


def _with_db(pg_call, fallback):
    """Decision #34: Postgres is the live data layer — a publish shows up in the tools without a
    deploy. The baked SQLite index is the automatic fallback (no database configured, or the
    database unreachable); the reason is kept for library_stats so a degraded answer is never
    silent."""
    if pg.configured():
        try:
            return pg_call()
        except (pg.NotConfigured, pg.DatabaseError) as exc:
            _record_fallback(exc)
    else:
        _record_fallback(reason="DATABASE_URL is not configured")
    return fallback()


@server.tool()
def search(query: str, kind: str = "all", sector: str | None = None, discipline: str | None = None,
           region: str | None = None, reuse_level: str | None = None, limit: int = 10) -> list[dict]:
    """Hybrid keyword + vector search over everything the library holds: catalog sources, collected
    document passages, technology cards, vendor records, equipment classes and projects.

    kind: "all", "source" (catalog records), "chunk" (passages from collected documents),
    "technology" (cards), "vendor" (vendor directory records), "equipment" (equipment classes),
    "product" (vendor product catalogs) or "project" (named projects and operating plants).
    Anything else returns empty — the kind list is exact, not a free-text filter. Equipment and
    product hits carry source_urls (original OEM datasheets/catalogues); open those as primary
    sources and follow get_product / get_equipment for every parameter and its basis. Passages come
    from one document per source url, so the same text is never returned twice under two paths.
    sector / discipline: a taxonomy code such as H2 or ROT — call taxonomy() first; a wrong code
    silently returns empty. region: e.g. sea, apac, global. limit: rows returned, capped at 50.
    NOTE: a discipline (or region) filter keeps only sources and their passages — technology
    cards, vendors, equipment and projects carry no such tags and are silently excluded on both
    the database and the baked-index path.

    Ranking is concept-aware, not literal. The query is expanded through the library's concept
    groups (catalog/search-concepts.yaml — carbon = carbon + co2), and a record covering MORE of
    the query's concepts outranks one that repeats a single word often. "carbon capture amine"
    therefore returns the amine post-combustion card first even though that card is written in
    CO2 and never says "carbon". A term that is rare in the library — a product or process code
    such as KS-1, MDEA or Sulfinol — acts as a qualifier: records carrying it rank above records
    that merely share the common words, so `KS-1 solvent` returns the amine card first. Query the
    concepts you want answered; a phrasing the catalogue does not use still works, but covering
    fewer concepts means a lower rank.

    Rows are lean summaries whose extra fields vary by kind (vendors carry roles, projects carry
    status and capacities; a "gaps" count or "stub": true marks a recorded data gap — see
    get_* / list_gaps); an empty result can mean a wrong code or a real gap — follow the get_*
    tools for the full record, and do not read one empty page as "nothing exists". A row carrying
    `"search_mode": "keyword-only"` means the index serving you holds no embeddings — the ranking
    is literal keywords for that call, not the usual concept-aware hybrid; library_stats() says
    which backend answered and why.
    """
    # Decision #34: with a database configured, search runs on Postgres (single source of truth —
    # a publish shows up here without a deploy); the SQLite index is the fallback. All filters
    # are honoured on both paths, and every collected document's passages are searchable.
    if pg.configured():
        try:
            database = db()
            embedder = embed.load_embedder(database)
            qvec = list(embedder([query])[0]) if embedder else _query_vector(query)
            rows = pg.search_library(query, kind, sector, min(limit, 50), qvec, discipline, region,
                                     reuse_level)
            return _mark_search_mode(rows, has_query_vector=qvec is not None)
        except (pg.NotConfigured, pg.DatabaseError) as exc:
            _record_fallback(exc)
    database = db()
    # Local fastembed first (_embedder, already a persistent model); the fallback
    # passes the database so a normalised query vector is cached for this index.
    qvec = None
    if _embedder:
        try:
            qvec = list(_embedder([query])[0])
        except Exception:
            qvec = None
    else:
        try:
            import embed_client
            qvec = embed_client.query_vector(query, database)
        except Exception:
            qvec = None
    rows = library.search(query, kind, sector, discipline, region, reuse_level, min(limit, 50), database,
                          _embedder or None, query_vector=qvec)
    return _mark_search_mode(rows, has_query_vector=qvec is not None)


def _mark_search_mode(rows: list[dict], has_query_vector: bool | None = None) -> list[dict]:
    """Say plainly when the ranking was keyword-only (finding F4, 2026-11-26)."""
    if not rows or (has_query_vector is not False and _semantic_backend()):
        return rows
    for row in rows:
        row["search_mode"] = "keyword-only"
    return rows


def _query_vector(query: str):
    """Unit query vector from the persistent local model, with the bounded query cache.

    The model name comes from the baked index when it records one, else the default
    model (the hosted container's fallback index carries no vectors/model row, but the
    Postgres layer it reads does carry vectors embedded by that default model).
    """
    try:
        import embed as embed_module
        import embed_client
        database = db()
        return embed_client.query_vector(query, db=database,
                                         model_name=embed_module.model_name(database))
    except Exception:
        return None


@server.tool()
def get_source(source_id: str) -> dict | None:
    """Full catalog record for one source, with the list of its collected documents: url, publisher,
    licence, reuse_level, permitted_use, verification state, sectors/disciplines/regions and notes.
    Returns null for an unknown id."""
    return _with_db(lambda: pg.source_row(source_id),
                    lambda: library.get_source(source_id, db()))


@server.tool()
def get_document(path: str, offset: int = 0, limit: int = 20000) -> dict | None:
    """Front matter and text of one collected document, by the path a search result gave. Every
    collected document's stored text is served; licence and reuse_level are recorded labels.

    One document per source url: a page is stored once, so a path names exactly one document and
    there is no second copy to look for. Metadata-only records (for example an arXiv abstract) are
    not kept beside the full text of the same paper.

    offset/limit page through the text in characters (default limit 20,000, hard cap 100,000);
    the response carries total_chars, so call again with offset += limit until you have the
    part you need — the corpus holds documents over 2M characters."""
    return _with_db(lambda: pg.document_row(path, offset, limit),
                    lambda: library.get_document(path, db(), offset=offset, limit=limit))


@server.tool()
def list_documents(source_id: str | None = None, sector: str | None = None, limit: int = 50) -> list[dict]:
    """The collected documents index: one row per source document with its path (the handle
    get_document takes), title, source, url, reuse_level, the sectors it is tagged with and
    text_included. Every collected document's stored text is served. A source url appears once:
    the corpus stores one document per source, so a row is a distinct document rather than a
    copy. source_id narrows to one catalog source (the id get_source gives); sector narrows to a
    taxonomy code. Rows are capped at 500."""
    return _with_db(lambda: pg.document_rows(source_id, sector, limit),
                    lambda: library.list_documents(source_id, sector, limit, db()))


@server.tool()
def list_by_tag(code: str | None = None, region: str | None = None, reuse_level: str | None = None,
                source_type: str | None = None) -> list[dict]:
    """Inventory of catalog sources by tag: sector or discipline code, region, reuse level or
    source type (agency-data, licensor, journal, association, ...). Returns one summary row per
    source (title, publisher, url, licence, reuse_level). The right tool for "what sources do we
    hold on X" — cheaper than search when you want the inventory rather than passages; use search
    for text."""
    return _with_db(lambda: pg.source_rows(code, region, reuse_level, source_type),
                    lambda: library.list_by_tag(code, region, reuse_level, source_type, db()))


@server.tool()
def get_technology(technology_id: str) -> dict | None:
    """One technology card: principle, process steps with equipment, block flow diagram (Mermaid),
    key equipment, performance and cost figures with their basis and source, suppliers, reference plants."""
    def live():
        card = pg.tech_card(technology_id)
        if card is not None:
            card["block_diagram_mermaid"] = technologies.mermaid(card)
            card["licence"] = library.TECHNOLOGY_LICENCE
        return card
    return _with_db(live, lambda: library.get_technology(technology_id, db()))


@server.tool()
def compare_technologies(sector: str | None = None, maturity: str | None = None,
                         application: str | None = None, technology_ids: list[str] | None = None) -> list[dict]:
    """Comparison table of technology options, commercial first. sector: e.g. CCS.
    maturity: commercial, demonstration, pilot or lab. application: e.g. cement, power, hydrogen.
    technology_ids: compare these named cards side by side in the order given (e.g.
    ["ccs-amine-post-combustion", "ccs-polymeric-membrane"]) — when given, the filters do not
    apply; unknown ids are skipped."""
    return _with_db(lambda: technologies.compare(pg.tech_cards(), sector, maturity, application, technology_ids),
                    lambda: library.compare_technologies(sector, maturity, application, db(), technology_ids))


@server.tool()
def find_figures(kind: str = "both", sector: str | None = None, technology_id: str | None = None,
                 query: str | None = None, unit: str | None = None, limit: int = 50) -> list[dict]:
    """Every cost or performance figure recorded on the cards, one row per figure.

    Use this for numbers questions ("installed cost per kW of a heavy-duty gas turbine", "round-trip
    efficiency of liquid air storage", "energy per tonne of captured CO2"). Each row carries the
    metric, low/high, unit, dollar or publication year, the basis (scope: installed vs overnight,
    per kW vs per kWh, feed conditions) and the source url — quote the basis with the number.
    kind: "cost", "performance" or "both". sector: a taxonomy code. technology_id: one card.
    query: substring over metric, basis and card name. unit: substring of the unit, e.g. "USD/kW",
    "GJ/t", "kWh/t", "%". limit: rows returned (max 200). Empty results mean the cards record no
    figure for that question — check list_gaps rather than estimating."""
    if kind not in ("cost", "performance", "both"):
        raise ValueError('kind must be "cost", "performance" or "both"')
    return _with_db(lambda: pg.figure_rows(kind, sector, technology_id, query, unit, limit),
                    lambda: library.find_figures(kind, sector, technology_id, query, unit, limit, db()))


@server.tool()
def list_vendors(role: str | None = None, sector: str | None = None, query: str | None = None) -> list[dict]:
    """The vendor directory: curated records for suppliers, OEMs, licensors and packagers, each citing
    the pages it was written from. role: oem, licensor, packager, epc, developer, operator, rental,
    service, supplier or integrator. sector: a taxonomy code such as PWR or CCS. query: text over
    name, products and description. A brand named on a card may be an alias of a parent company
    (Veolia carries ADI Systems; Schneider Electric owns Motivair) — match on aliases too, and
    prefer get_vendor on the parent."""
    return _with_db(lambda: pg.vendor_rows(role, sector, query),
                    lambda: library.list_vendors(role, sector, query, db()))


@server.tool()
def get_vendor(vendor_id: str) -> dict | None:
    """One vendor record: country, roles, products, the technology cards it supplies, and the sources behind it."""
    return _with_db(lambda: pg.vendor_row(vendor_id),
                    lambda: library.get_vendor(vendor_id, db()))


@server.tool()
def list_equipment(equipment_type: str | None = None, query: str | None = None) -> list[dict]:
    """The equipment catalog: one curated record per equipment class — boilers, compressors, pumps
    and turbines, data-centre electrical, wastewater treatment, ammonia/urea plant classes, and the
    offshore platform components (offshore-structural: pile sleeves, launch truss, padeyes, barge
    bumpers, riser guides, deck framing, fire divisions, derrick, riser tensioner, thrusters;
    offshore-outfitting: ladders, toe boards, safety gates, escape chutes, boarding ramps, helideck
    net/lighting/windsock/foam, accommodation fit-out, immersion suits, AIS) — each with specification
    ranges, per-vendor model lines, the vendors that supply it and the pages behind every figure.
    Every row includes source_urls: the original OEM datasheets to open and cite as primary sources.
    equipment_type: e.g. boiler, compressor, urea-reactor, offshore-outfitting — call with no
    arguments first to see the classes that exist. A class may carry specifications: [] and a gap
    instead of a borrowed number. query: text."""
    return _with_db(lambda: pg.equipment_rows(equipment_type, query),
                    lambda: library.list_equipment(equipment_type, query, db()))


@server.tool()
def get_equipment(equipment_id: str) -> dict | None:
    """One equipment record: specification ranges with basis and source URLs (the original
    datasheet/catalogue page for each figure), vendor model lines, source_urls and the gaps."""
    return _with_db(lambda: pg.equipment_row(equipment_id),
                    lambda: library.get_equipment(equipment_id, db()))


@server.tool()
def list_projects(status: str | None = None, sector: str | None = None, country: str | None = None,
                  query: str | None = None) -> list[dict]:
    """Named projects and operating plants: one curated record each with status, location, capacities,
    owners and the technology cards it deploys. Rows are summaries — call get_project for capex,
    milestones, contractors and the record's own sources.
    status: proposed, FID, under-construction, commissioning, operating, suspended or decommissioned.
    sector: a taxonomy code such as H2, CCS or IDC. country: full name or two-letter code, e.g.
    "US" (matches "United States"), "Canada", "NL". query: text."""
    return _with_db(lambda: pg.project_rows(status, sector, country, query),
                    lambda: library.list_projects(status, sector, country, query, db=db()))


@server.tool()
def get_project(project_id: str) -> dict | None:
    """One project record: capacities and capex each with their dollar year and source, milestones
    (each dated and sourced), owners, contractors, offtakers, the technology cards it deploys, and
    recorded gaps. Returns null for an unknown id."""
    return _with_db(lambda: pg.project_row(project_id),
                    lambda: library.get_project(project_id, db()))


@server.tool()
def list_products(product_type: str | None = None, manufacturer: str | None = None, query: str | None = None) -> list[dict]:
    """Vendor product catalog: one record per product line with every parameter printed on the
    vendor's own catalogue/datasheet page. Each row returns url (the primary OEM catalogue link)
    and source_urls (all original datasheets cited by its specifications) — open these as primary
    sources and quote the figure's basis. product_type is an equipment type (e.g. boiler, burner,
    valve-train); manufacturer is a vendor id; query is text. Call with no arguments to see types."""
    return _with_db(lambda: pg.product_rows(product_type, manufacturer, query),
                    lambda: library.list_products(product_type, manufacturer, query, db()))


@server.tool()
def get_product(product_id: str) -> dict | None:
    """One product line: every printed parameter (metric, value/range, unit, exact basis) with its
    source_url pointing to the original OEM catalogue or datasheet; the description ends with
    'Primary source: <url>'. Open that URL as the primary source and quote the printed basis.
    Returns null for an unknown id."""
    return _with_db(lambda: pg.product_row(product_id),
                    lambda: library.get_product(product_id, db()))


@server.tool()
def list_drawings(diagram_type: str | None = None, sector: str | None = None, query: str | None = None) -> list[dict]:
    """Citable process drawings: PFDs, P&IDs, schematics and flowsheets for processes, technologies
    and equipment, each with publisher, url and what it shows. diagram_type: PFD, P&ID, schematic,
    flowsheet or block-diagram. sector is a taxonomy code; query is text."""
    return _with_db(lambda: pg.drawing_rows(diagram_type, sector, query),
                    lambda: library.list_drawings(diagram_type, sector, query, db()))


@server.tool()
def get_drawing(drawing_id: str) -> dict | None:
    """One drawing record: what the diagram shows, its publisher and url, which equipment and
    technology cards it covers, and the recorded reuse terms. Returns null for an unknown id."""
    return _with_db(lambda: pg.drawing_row(drawing_id),
                    lambda: library.get_drawing(drawing_id, db()))


@server.tool()
def list_materials(material_category: str | None = None, query: str | None = None) -> list[dict]:
    """Engineering materials with sourced properties: concrete, steel, coatings, fenders, anodes and
    more for civil, jetty, terminal and nearshore work. material_category groups them (call with no
    arguments to see the categories); query is text."""
    return _with_db(lambda: pg.material_rows(material_category, query),
                    lambda: library.list_materials(material_category, query, db()))


@server.tool()
def get_material(material_id: str) -> dict | None:
    """One material: property values with their basis and source URL, applications, standards, suppliers and gaps."""
    return _with_db(lambda: pg.material_row(material_id),
                    lambda: library.get_material(material_id, db()))


@server.tool()
def list_technology_register(code: str | None = None, maturity: str | None = None, query: str | None = None) -> list[dict]:
    """The full technology register (400+ entries across all sectors — call taxonomy() for the exact
    code list). Maturity and examples are indicative and unverified; entries with a "card" id have
    a verified technology card (use get_technology). Use it to find technologies the library has
    not written a card for yet."""
    return _with_db(lambda: pg.register_rows(code, maturity, query),
                    lambda: library.list_register(code, maturity, query))


@server.tool()
def get_register_entry(entry_id: str) -> dict | None:
    """One register entry by its id, which list_technology_register rows carry ("code/slug-of-name",
    e.g. "CCS/amine-solvent-post-combustion-capture"). Maturity and examples are indicative
    and unverified. Returns null for an unknown id."""
    return _with_db(lambda: pg.register_row(entry_id),
                    lambda: library.get_register_entry(entry_id))


@server.tool()
def list_gaps(sector: str | None = None, field: str | None = None, reason_code: str | None = None,
              include_no_card: bool = False, limit: int = 100) -> list[dict]:
    """Inputs the technology cards still lack, each with why it is missing (reason_code: not_in_sources_read,
    source_unreachable, source_not_collected, paid_source, status_unchecked, conflicting_sources,
    general_knowledge_only), where to get it, the next action and any blocker. field: trl, performance, costs,
    reference_plants, suppliers, status, process, other. include_no_card adds register technologies with no card.
    Use it to tell users what the library cannot answer yet, or to pick the next collection task.
    limit: rows returned (default 100, capped at 1000) — the full set is several hundred rows, most
    of them one per card, so narrow with sector/field/reason_code rather than raising it blindly."""
    rows = _with_db(lambda: pg.gap_rows(sector, field, reason_code, include_no_card),
                    lambda: library.list_gaps(sector, field, reason_code, include_no_card, db()))
    return rows[:max(1, min(int(limit), 1000))]


@server.tool()
def taxonomy() -> dict:
    """The library's two tag axes with names and subtopics, plus region codes.

    Call this before filtering anything by sector, discipline or region so you use real codes
    (sectors: UPS, MID, GAS, REF, PCH, PWR, H2, CCS, IDC, WWT; disciplines: PRC, ROT, ELE, CIV,
    INS, MAT, HSE, DIG). Cheaper and more reliable than guessing a code and getting zero results."""
    return library.taxonomy()


@server.tool()
def list_glossary(query: str | None = None) -> list[dict]:
    """The library's glossary: terms and abbreviations with their expansion and a short note.

    Use it to resolve acronyms an agent or user may not know (PUE, WUE, TRL, SRU, SMR, DLE,
    HRSG...). query filters term, expansion and note by substring."""
    return library.list_glossary(query)


@server.tool()
def get_glossary_term(term: str) -> dict | None:
    """One glossary entry by term or expansion; falls back to a substring match, returns null if absent."""
    return library.get_glossary_term(term)


@server.tool()
def list_standards(org: str | None = None, query: str | None = None) -> list[dict]:
    """Standards, codes and specifications referenced across the library, with designation, title,
    scope and url. org filters the issuing body (e.g. API, ISO, IEC, ASME, ASCE, CEN, NFPA, UL).
    query matches designation, title and scope. Use get_standard for one entry."""
    return library.list_standards(org, query)


@server.tool()
def get_standard(ref: str) -> dict | None:
    """One standard by id or designation (e.g. "API 610", "IEC 61511", "API RP 2218")."""
    return library.get_standard(ref)


@server.tool()
def library_stats() -> dict:
    """Counts of sources, documents, chunks, vectors, technology cards, vendors, equipment classes
    and projects — the freshness check: compare against what you expect after a publish. `documents`
    counts distinct source documents (one per source url, so no copies). On a Postgres-backed server
    the numbers are live; on the baked-index fallback vectors may be absent. `backend` says which one
    answered ("postgres" or "sqlite-fallback"), `semantic_search` is false when that backend holds no
    embeddings (search is keyword-only), `query_embedder` says whether the local query model is
    available, and on the fallback a `note` and `fallback_reason` say why — a zero `vectors` is never
    left unexplained.
    """
    # Postgres first (decision #34): the container's baked index is the offline fallback and holds
    # no embeddings, so without this the MCP number disagreed with REST /api/stats.
    if pg.configured():
        try:
            out = pg.library_stats()
            out["backend"] = "postgres"
            out["semantic_search"] = _semantic_backend()
            out["query_embedder"] = _query_embedder_ok()
            return out
        except (pg.NotConfigured, pg.DatabaseError) as exc:
            _record_fallback(exc)
    else:
        _record_fallback(reason="DATABASE_URL is not configured")
    out = library.stats(db())
    out["backend"] = "sqlite-fallback"
    out["semantic_search"] = bool(out.get("vectors"))
    out["query_embedder"] = _query_embedder_ok()
    if out["semantic_search"]:
        out["note"] = ("Postgres did not answer, so these counts come from the baked index, which can "
                       "lag the live catalogue. Retry before treating a zero as real.")
    else:
        out["note"] = ("Postgres did not answer, so these counts come from the baked index, which "
                       "holds no embeddings — search is keyword-only. The numbers can lag the live "
                       "catalogue; retry before treating a zero as real.")
    if _FALLBACK["reason"]:
        out["fallback_reason"] = _FALLBACK["reason"]
    return out


@server.tool()
def sql_query(sql: str, max_rows: int = 100) -> dict:
    """Run ONE read-only SQL statement against the library's Postgres layer (schema og: catalog
    sources, documents and passages with vectors, technology cards, the register, the knowledge
    graph). Read db_catalog first for the table reference. One SELECT or WITH statement only —
    no semicolon, no comments. Read-only role, 15 s statement timeout, at most 500 rows."""
    try:
        return pg.run_sql(sql, max_rows)
    except pg.NotConfigured:
        return {"error": "database not configured: set DATABASE_URL (read-only DSN) and reload"}
    except (pg.BadSql, pg.DatabaseError) as e:
        return {"error": str(e)}


@server.tool()
def db_catalog() -> dict:
    """Reference for the Postgres layer — tables and their columns, views, and the
    graph_neighbors / hybrid_search functions. Read this before writing sql_query statements."""
    try:
        return pg.tables_doc()
    except pg.NotConfigured:
        return {"error": "database not configured: set DATABASE_URL (read-only DSN) and reload"}


@server.tool()
def graph_neighbors(node: str, depth: int = 1, rels: list[str] | None = None) -> list[dict] | dict:
    """Walk the knowledge graph from one node (ids like technology:ccs-cryogenic, source:netl,
    org:honeywell-uop, sector:CCS). depth 1-3; rels limits relations (cites, supplied_by,
    similar_to, mentions, ...; None follows all)."""
    try:
        return pg.graph_neighbors(node, depth, rels)
    except pg.NotConfigured:
        return {"error": "database not configured: set DATABASE_URL (read-only DSN) and reload"}
    except (pg.BadSql, pg.DatabaseError) as e:
        return {"error": str(e)}


COPILOT_PROFILE_TOOLS = ("techlib_tools", "techlib_call")
COPILOT_INSTRUCTIONS = (
    "HILIR Technology Library: curated sources, technology cards, vendors, equipment, projects, "
    "products, drawings, materials, standards, glossary and figures for oil, gas, petrochemical, "
    "power, hydrogen, CCUS, data-centre and water work.\n"
    "This minimal Copilot Studio profile exposes TWO tools. `techlib_tools` is the catalogue of "
    "every techlib tool (name, title, description, parameters; pass tool:<name> for its full input "
    "schema; compact:true for names/titles only). `techlib_call({tool, arguments_json})` runs any "
    "listed tool with JSON arguments, validates them with that tool's own schema, and returns its "
    "complete, untruncated result. All 32 tools and every data layer remain reachable — nothing is "
    "omitted.\n"
    "Start with techlib_tools when you need a tool name, then techlib_call. Prefer search with "
    "filters and get_* reads; avoid unfiltered list_* calls (they return 100-700 KB). Cite url / "
    "source_url for every factual claim; licence and reuse_level are recorded labels, and a human "
    "decides what is published outside the library. A figure without its basis is not usable; "
    "recorded gaps are answers."
)
copilot_server = Server("hilir-tech-library-copilot", instructions=COPILOT_INSTRUCTIONS)


def _schema_type(prop):
    typ = prop.get("type") if isinstance(prop, dict) else None
    if not typ and isinstance(prop, dict) and isinstance(prop.get("anyOf"), list):
        types = [x.get("type") for x in prop["anyOf"] if isinstance(x, dict) and x.get("type")]
        typ = "|".join(dict.fromkeys(types)) if types else None
    return typ


def _param_summary(schema):
    schema = schema or {}
    required = set(schema.get("required") or [])
    out = []
    for name, prop in (schema.get("properties") or {}).items():
        row = {"name": name, "required": name in required}
        typ = _schema_type(prop)
        if typ:
            row["type"] = typ
        out.append(row)
    return out


@copilot_server.tool(name="techlib_tools", description=(
    "Complete catalogue of every techlib tool available (all 32 tools): name, title, full "
    "description and parameter summaries. Pass tool:<name> for that tool's full input schema; "
    "pass compact:true for names/titles only. Use techlib_call to run any listed tool and get its "
    "complete result."
))
async def techlib_tools(tool: str = "", compact: bool = False) -> dict:
    tools = await server.list_tools()
    if tool:
        match = next((t for t in tools if t.name == tool), None)
        if match is None:
            raise _ToolError(f'Unknown or unavailable tool "{tool}". Use techlib_tools to list the tools this server exposes.')
        return {"name": match.name, "title": match.title or match.name,
                "description": match.description or "", "input_schema": match.input_schema or {}}
    rows = []
    for t in tools:
        row = {"name": t.name, "title": t.title or t.name}
        if not compact:
            row["description"] = t.description or ""
            row["parameters"] = _param_summary(t.input_schema)
        rows.append(row)
    return {
        "count": len(rows),
        "profile_tools": list(COPILOT_PROFILE_TOOLS),
        "note": ("This is the minimal 2-tool Copilot profile. Call any tool in this catalogue "
                 "through techlib_call({tool, arguments_json}); its original schema is validated "
                 "and its complete, untruncated result is returned. Nothing is omitted."),
        "tools": rows,
    }


@copilot_server.tool(name="techlib_call", description=(
    "Call any of the 32 techlib tools by name with JSON arguments (use techlib_tools to discover "
    "names and parameters). Arguments are validated with the tool's own schema and the complete, "
    "untruncated result is returned. No data or capability is skipped."
))
async def techlib_call(tool: str, arguments_json: str = "{}") -> object:
    tools = await server.list_tools()
    if tool not in {t.name for t in tools}:
        raise _ToolError(f'Unknown or unavailable tool "{tool}". Call techlib_tools to list the tools this server exposes.')
    raw = {}
    if arguments_json and arguments_json.strip():
        try:
            raw = json.loads(arguments_json)
        except (TypeError, ValueError) as exc:
            raise _ToolError(f"arguments_json is not valid JSON: {exc}") from exc
    if not isinstance(raw, dict):
        raise _ToolError("arguments_json must be a JSON object.")
    try:
        result = await server.call_tool(tool, raw)
    except Exception as exc:
        raise _ToolError(f"{tool} failed: {exc}") from exc
    content = getattr(result, "content", None) or []
    texts = [getattr(c, "text", "") for c in content if getattr(c, "type", None) == "text"]
    if getattr(result, "is_error", False) or getattr(result, "isError", False):
        raise _ToolError(f"{tool} failed: {' '.join(texts)[:500] or 'tool returned an error'}")
    if texts:
        payloads = []
        for text in texts:
            try:
                payloads.append(json.loads(text))
            except ValueError:
                payloads.append(text)
        payload = payloads[0] if len(payloads) == 1 else payloads
    else:
        payload = getattr(result, "structured_content", None)
        if payload is None:
            payload = getattr(result, "structuredContent", None)
    # Return one JSON text block: FastMCP splits a Python list into one content block per
    # row, but Copilot Studio expects a single complete result payload per tool call.
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


class RequireHilirToken:
    """ASGI middleware: reject requests without a hilir Access bearer token.

    The edge verifies the browser session and forwards
    ``Authorization: Bearer <access token>``; this gate confirms the token
    locally (signature, issuer, audience — agent/auth.py). web=True exempts
    the UI paths (web.py's own gates do the same verification per page and add
    role resolution); a backend-only container (LIBRARY_WEB=off) exempts
    nothing. There is no other credential (step 3): no library key, no
    per-user keys."""

    def __init__(self, app, web=True):
        self.app, self.web = app, web

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["path"] not in api.PUBLIC_PATHS \
                and not (self.web and web.is_web_path(scope["path"])):
            headers = dict(scope["headers"])
            raw = headers.get(b"authorization", b"").removeprefix(b"Bearer ").strip()
            token = raw.decode("utf-8", "replace")
            # verify() accepts BOTH credentials: a JWT (local JWKS check) and
            # a person's opaque key (RFC 7662 introspection at Access).
            if hilir_auth is None or hilir_auth.verify(token) is None:
                # A plain realm challenge, with RFC 6750 §3.1's error member
                # only when a bearer was presented. It deliberately does not
                # name resource_metadata (RFC 9728 §5.1): access.hilir.app
                # offers no dynamic client registration and no client-id
                # metadata documents, so advertising the flow only produces
                # "Incompatible auth server" in a spec-following MCP client.
                # The PRM route stays served for clients registered out of band.
                presented = bool(raw)
                challenge = ", ".join([
                    'Bearer realm="techlib"',
                    *(['error="invalid_token"'] if presented else []),
                ])
                await send({"type": "http.response.start", "status": 401,
                            "headers": [(b"content-type", b"application/json"),
                                        (b"www-authenticate", challenge.encode())]})
                await send({"type": "http.response.body", "body": b'{"error": "missing or invalid token"}'})
                return
        await self.app(scope, receive, send)


def http_app(with_web=True):
    hosts = [h.strip() for h in os.environ.get("LIBRARY_ALLOWED_HOSTS", "").split(",") if h.strip()]
    try:
        from mcp.server.transport_security import TransportSecuritySettings
        security = TransportSecuritySettings(enable_dns_rebinding_protection=bool(hosts), allowed_hosts=hosts)
        app = server.streamable_http_app(stateless_http=True, json_response=True, transport_security=security,
                                          host="0.0.0.0", streamable_http_path="/mcp")
        copilot_app = copilot_server.streamable_http_app(stateless_http=True, json_response=True,
                                                          transport_security=security, host="0.0.0.0",
                                                          streamable_http_path="/mcp/copilot")
    except TypeError:  # mcp 1.x takes these as server settings
        server.settings.stateless_http = True
        server.settings.json_response = True
        app = server.streamable_http_app()
        copilot_server.settings.stateless_http = True
        copilot_server.settings.json_response = True
        copilot_app = copilot_server.streamable_http_app()
    # Both MCP profiles share the same auth gate, REST API and lifespan.
    main_lifespan = app.router.lifespan_context
    copilot_lifespan = copilot_app.router.lifespan_context

    @asynccontextmanager
    async def combined_lifespan(starlette_app):
        async with main_lifespan(starlette_app):
            async with copilot_lifespan(copilot_app):
                yield

    app.router.lifespan_context = combined_lifespan
    app.router.routes.extend(copilot_app.router.routes)
    app.router.routes.extend(api.routes(sys.modules[__name__]))  # REST API for agents without MCP
    if with_web:
        app.router.routes.extend(web.routes(sys.modules[__name__]))
    return RequireHilirToken(app, with_web)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--http", action="store_true", help="serve streamable HTTP at /mcp instead of stdio")
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", 8000)))
    ap.add_argument("--include-restricted", action="store_true", help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    if not args.http:
        db()
        _warm_embedder()
        server.run()
        return 0
    web_on = os.environ.get("LIBRARY_WEB", "on").lower() not in ("off", "0", "false", "no")
    if web_on:
        # Loud at boot: a missing account store leaves every verified identity
        # without a role row, so no page opens (fail-closed, by design).
        if not userstore.configured():
            print(
                "WARNING: the account store is not configured — USER_STORE_URL is empty. "
                "Verified hilir Access identities have no role row and every gated page "
                "will refuse them until the edge supplies a store DSN.",
                file=sys.stderr,
            )
    db()
    _warm_embedder()
    import uvicorn
    uvicorn.run(http_app(with_web=web_on), host=args.host, port=args.port)
    return 0


if __name__ == "__main__":
    sys.exit(main())

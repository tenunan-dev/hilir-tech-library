"""Server-rendered HTML interface for the library: browse technology cards, vendors, the catalog, the register,
gaps and, when DATABASE_URL is set, the Postgres layer — including its knowledge graph as an interactive
network and an atlas view of the whole database.

    python agent/server.py --http --port 8000
    # /                home: library stats, search, sector links
    # /search /technologies /vendors /register /sources /documents /gaps
    # /database        row counts, schema reference, SQL console, semantic search, graph, atlas
    #                  (the last four only when the environment carries a read-only DATABASE_URL)

Sign-in happens at hilir Access (the edge runs the OIDC flow and forwards
``Authorization: Bearer <access token>``); this container verifies that token
locally (agent/auth.py, EdDSA via JWKS) and the account row in the user store
decides the role. The container holds no passwords, no keys and no login form
(step 3, AUTH-REBUILD §4.3): the bearer token is the only credential.
Mounted by server.http_app() next to /mcp and /api at the same origin; the edge
mirrors PREFIXES to keep these paths on the UI handler.

Every data value reaches the HTML through esc(); licence and reuse_level are recorded labels, and
all collected text is served.
"""
import contextvars
import html
import json
import os
import pathlib
import re
import sys
import time
import urllib.parse
from hashlib import sha256

from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from starlette.routing import Route

import equipment as equipment_records
try:  # Phase 4: optional so a slim image without PyJWT still starts
    import auth as hilir_auth  # agent/auth.py — token verification
except Exception:  # noqa: BLE001 — absence only disables token auth
    hilir_auth = None
import library
import pg
import products as product_records
import materials as material_records
import technologies as technology_records
import userstore
import vendors as vendor_records

# keep in sync with the edge: deploy/frontend/src/index.ts (UI_PREFIXES)
PREFIXES = ("/search", "/technologies", "/compare", "/export", "/database", "/glossary", "/standards", "/vendors", "/equipment", "/projects", "/products", "/drawings", "/materials", "/register", "/sources", "/documents", "/gaps", "/admin", "/account")
SECTORS, DISCIPLINES, REGIONS = library.taxonomy_axes()
SECTOR_SELECT = list(SECTORS)
DISCIPLINE_SELECT = list(DISCIPLINES)
REGION_SELECT = list(REGIONS)
MATURITIES = ["commercial", "demonstration", "pilot", "lab"]
REUSE_LEVELS = ["full-text-open", "full-text-restricted", "summary-only", "catalog-only"]
GAP_FIELDS = ["trl", "performance", "costs", "reference_plants", "suppliers", "status", "process", "other", "card"]
SECTOR_COLORS = {"UPS": "#8a6d3b", "MID": "#5e8f5e", "GAS": "#b0703a", "REF": "#7d6ba8", "PCH": "#4f8fa8",
                 "PWR": "#c8963e", "H2": "#3e8fc8", "CCS": "#5aa08a", "IDC": "#9a86c8",
                 "WWT": "#4aa3a8"}
COLOR_FALLBACK = "#5a6b7b"
# Second-level tabs shown on every /database page (keep in step with the routes below).
DATABASE_TABS = (("Overview", "/database"), ("SQL console", "/database/sql"), ("Semantic search", "/database/search"),
                 ("Network", "/database/graph"), ("Atlas", "/database/map"), ("API reference", "/database/api"))
HOME_SECTORS = (("UPS", "upstream"), ("MID", "midstream"), ("GAS", "gas processing & LNG"), ("REF", "refining"),
                ("PCH", "petrochemicals"), ("PWR", "power"), ("H2", "hydrogen"), ("CCS", "carbon capture"),
                ("IDC", "data centres"), ("WWT", "wastewater & water reuse"))
RELS = ["published_by", "in_sector", "covers_discipline", "in_region", "in_country", "from_source", "cites",
        "cites_document", "supplied_by", "realised_by", "example_supplier", "alternative_to", "mentions",
        "has_gap", "look_in", "supplies", "supplies_equipment", "uses_equipment", "alias_of", "similar_to"]
GRAPH_NODE_DEFAULT = "technology:ccs-cryogenic"
# Knowledge-graph node kinds and their colours in the network and atlas views.
KIND_COLORS = {"technology": "#4f9ad6", "source": "#d6a44f", "org": "#a8875e", "vendor": "#d6739b",
               "register": "#9a86c8", "document": "#5aa08a", "gap": "#cf6a66", "sector": "#2f6bab",
               "discipline": "#7d8a97", "region": "#6da86d", "country": "#c8963e",
               "project": "#c0574f", "equipment": "#3f9fa8", "product": "#8f6cc8", "material": "#9c8b3a",
               "drawing": "#5f7fbf"}
REL_COLORS = {"supplied_by": "#c2803d", "supplies": "#c2803d", "similar_to": "#8f6cc8", "alternative_to": "#8f6cc8",
              "cites": "#5e8f5e", "cites_document": "#5e8f5e", "mentions": "#5e8f5e", "in_sector": "#4a7fb5",
              "published_by": "#7d8a97", "has_gap": "#cf6a66", "look_in": "#cf6a66", "example_supplier": "#c2803d",
              "realised_by": "#8f6cc8", "alias_of": "#d6739b", "in_region": "#6da86d", "in_country": "#c8963e",
              "covers_discipline": "#7d8a97", "from_source": "#5aa08a"}
REL_COLOR_CYCLE = ["#5e8f5e", "#4a7fb5", "#c2803d", "#8f6cc8", "#cf6a66", "#5aa08a", "#c8963e", "#d6739b"]
# Plain names for the Postgres row counts on /database.
DB_COUNT_LABELS = {"register_entry": "Register entries", "document": "Documents", "vendor": "Vendors",
                   "technology": "Technology cards", "source": "Sources", "equipment": "Equipment classes",
                   "node": "Graph nodes", "edge": "Graph edges", "chunk": "Passages"}
SQL_EXAMPLES = (
    ("UPS gaps", "SELECT * FROM v_gap WHERE sector = 'UPS' ORDER BY name LIMIT 50"),
    ("cards citing the same sources",
     "SELECT * FROM v_technology_co_citation WHERE a = 'ccs-cryogenic' OR b = 'ccs-cryogenic' LIMIT 20"),
    ("graph neighbourhood",
     "SELECT node_id, kind, label, depth FROM graph_neighbors('technology:ups-co2-eor', 2, ARRAY['cites','supplied_by','mentions'])"),
    ("hybrid search", "SELECT kind, ref, title, score FROM hybrid_search('CO2 storage Malay Basin', NULL, 10)"),
)
# After the split (decision #34) MCP and the REST API live on their own origin; the frontend
# container's Worker passes it as LIBRARY_API_PUBLIC_URL so the footer links point there.
# Unset (single-container mode), the relative same-origin links work as before.
API_PUBLIC_BASE = os.environ.get("LIBRARY_API_PUBLIC_URL", "").rstrip("/")
CSS = """
/* Flare Triad tokens (estate-canonical: hilir-access src/v2/pages.ts CSS, landing docs/design.md)
   Three hues, three fixed jobs — --action ember = human controls, --info teal = information,
   --machine violet = machine surfaces only. --client (petroleum gold) is the techlib identity
   accent: brand mark, headline emphasis and the active-page underline — never buttons/links.
   Light and dark via light-dark(); auto follows the OS, the selector can pin either. No external assets. */
:root { color-scheme: light dark;
  --bg:light-dark(#f2f4f5,#0f1115); --panel:light-dark(#e9edef,#131519); --card:light-dark(#ffffff,#1b1e24);
  --inset:light-dark(#f7f9fa,#0f1115); --border:light-dark(#d9dfe3,#2a2e36); --border2:light-dark(#c3ccd2,#34383f);
  --text:light-dark(#16283a,#e8e6e3); --muted:light-dark(#4f5d66,#8f959d); --action:#c2410c;
  --action-line:light-dark(#b23a0a,#e5672f); --action-ink:#ffffff; --client:light-dark(#a16207,#e3b341);
  --info:light-dark(#0b6d82,#2dd4bf); --info-bg:light-dark(rgba(11,109,130,.10),rgba(45,212,191,.10)); --machine:light-dark(#6d4fc4,#a78bfa);
  --machine-bg:light-dark(rgba(109,79,196,.10),rgba(167,139,250,.12)); --machine-line:light-dark(rgba(109,79,196,.35),rgba(167,139,250,.35)); --warn:light-dark(#a16207,#e3b341);
  --warn-bg:light-dark(rgba(161,98,7,.10),rgba(227,179,65,.12)); --ok:light-dark(#15803d,#4ade80); --danger:light-dark(#dc2626,#f87171);
}
/* theme: auto follows the OS; the estate-wide hilir.theme cookie (.hilir.app) pins light or dark —
   THEME_HEAD sets the root element's data-theme before first paint, the selector writes the cookie */
:root[data-theme="light"] { color-scheme: light; }
:root[data-theme="dark"] { color-scheme: dark; }
@media print { :root, :root[data-theme] { color-scheme: light; } .theme { display: none; } }
.theme { display: inline-flex; align-items: center; gap: 2px; padding: 2px; height: 32px;
         background: color-mix(in srgb, var(--border2) 38%, var(--bg));
         border: 1px solid var(--border2); border-radius: 9px; flex: none; }
.theme button { display: inline-flex; align-items: center; gap: 4px; height: 26px; padding: 0 8px;
                border: 0; border-radius: 6px; background: transparent; color: var(--muted);
                font-size: 12px; font-weight: 600; line-height: 1; cursor: pointer;
                transition: color .14s ease, background-color .14s ease, box-shadow .14s ease; }
.theme button svg { flex: none; opacity: .82; }
.theme button:hover { color: var(--text); background: color-mix(in srgb, var(--card) 55%, transparent); filter: none; }
.theme button[aria-pressed="true"] { background: var(--card); color: var(--text);
                                      box-shadow: 0 1px 2px rgba(0,0,0,.14), 0 0 0 1px var(--border2); }
.theme button[aria-pressed="true"] svg { color: var(--info); opacity: 1; }
.rail .theme { margin: 6px 6px 0; max-width: calc(100% - 12px); }
.rail .theme button { padding: 0 5px; gap: 3px; font-size: 11px; flex: 1 1 0; justify-content: center; }
.rail .theme button svg { width: 11px; height: 11px; }
@media (max-width: 720px) { .theme button span { display: none; } .theme button { padding: 0 7px; } }
* { box-sizing: border-box; }
[hidden] { display: none !important; }
body { margin: 0; font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
       background: var(--bg); color: var(--text); line-height: 1.5; font-size: 14px;
       -webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale;
       -webkit-text-size-adjust: 100%; -webkit-tap-highlight-color: transparent; }
a { color: var(--info); text-decoration: none; }
a:hover { text-decoration: underline; }
h1 { font-size: 19px; letter-spacing: -.2px; margin: 0 0 .5rem; }
h2 { font-size: 11.5px; text-transform: uppercase; letter-spacing: .14em; color: var(--muted); margin: 0 0 .7rem; }
h3 { font-size: .95rem; margin: .9rem 0 .4rem; }
.card.mach { border-color: var(--machine-line); }
.card.mach h2 { color: var(--machine); }
.card.error { background: transparent; border-color: var(--danger); }
/* ---- shell: a document set — top bar (brand, one search, account) + index rail + sheet ---- */
.top { position: sticky; top: 0; z-index: 6; background: var(--panel); border-bottom: 1px solid var(--border); }
.top .in { display: flex; align-items: center; gap: 14px; padding: 8px 20px; min-height: 54px; }
.top a { text-decoration: none; }
.brand { display: flex; align-items: center; gap: 9px; font-weight: 700; font-size: 15.5px; color: var(--text); flex: none; }
.brand .mark { width: 26px; height: 26px; border-radius: 7px; background: var(--client); display: grid; place-items: center; flex: none; }
.brand .brandsub { color: var(--info); }
.top form { display: flex; gap: 8px; flex: 1 1 auto; max-width: 38rem; }
.top input[type=search] { flex: 1; min-width: 6rem; }
.top .acct { margin-left: auto; display: flex; align-items: center; gap: 14px; font-size: 13px; flex: none; }
.top .acct a.plain { color: var(--muted); font-weight: 600; }
.top .acct a.plain:hover, .top .acct a.plain.on { color: var(--text); }
.shell { display: grid; grid-template-columns: 14.5rem minmax(0, 1fr); align-items: start; }
.rail { position: sticky; top: 54px; height: calc(100vh - 54px); overflow-y: auto; border-right: 1px solid var(--border);
        padding: 14px 12px 28px 16px; }
.rail h4 { margin: 13px 8px 3px; font-size: 10.5px; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; color: var(--muted); }
.rail h4:first-child { margin-top: 4px; }
.rail a { display: block; padding: 4px 9px; border-radius: 6px; color: var(--text); font-size: 13.5px; text-decoration: none; }
.rail a:hover { background: var(--card); }
.rail a.on { background: var(--card); box-shadow: inset 2px 0 0 var(--client); font-weight: 650; }
.menu { display: none; position: relative; flex: none; margin-left: auto; }
.shell > .rail .s-only { display: none; }
.menu > summary { list-style: none; color: var(--text); border: 1px solid var(--border2); border-radius: 8px; height: 38px;
                  padding: 0 12px; display: flex; align-items: center; font-size: 13.5px; }
.menu > summary::-webkit-details-marker { display: none; }
.menu[open] > .rail { display: block; position: fixed; left: 0; right: 0; top: 54px; height: auto; max-height: calc(100vh - 54px);
                      background: var(--panel); border-right: 0; border-bottom: 1px solid var(--border); z-index: 7; }
.container { max-width: 76rem; padding: 22px 28px 28px; min-width: 0; }
.tabs { display: flex; flex-wrap: wrap; gap: 2px; border-bottom: 1px solid var(--border); margin: -6px 0 18px; }
.tabs a { color: var(--muted); font-size: 13px; font-weight: 600; padding: 8px 12px; text-decoration: none; }
.tabs a:hover { color: var(--text); }
.tabs a.on { color: var(--text); box-shadow: inset 0 -2px 0 var(--client); }
@media (max-width: 960px) {
  .shell { display: block; }
  .shell > .rail { display: none; }
  .menu { display: block; }
  .top .in { flex-wrap: wrap; padding: 8px 14px; gap: 8px 10px; }
  .top form { order: 3; flex-basis: 100%; max-width: none; }
  .top .acct { display: none; }
  .ds-meta { grid-template-columns: 1fr 1fr; }
  .ds-meta > div { border-left: 0; border-top: 1px solid var(--border); }
  .ds-meta > div:nth-child(-n+2) { border-top: 0; }
  .ds-meta > div:nth-child(even) { border-left: 1px solid var(--border); }
  .container { padding: 16px 14px 24px; }
}
.card { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 20px; margin: 0 0 1rem; }
.narrow { max-width: 26rem; margin: 2.5rem auto; }
/* stat strip: numbers, not boxes (home + database overview) */
.stats { display: flex; flex-wrap: wrap; gap: .5rem 2rem; }
.container > .stats { margin: 0 0 1.1rem; }
.stat { font-size: 11px; text-transform: uppercase; letter-spacing: .6px; color: var(--muted); font-weight: 600; }
.stat b { display: block; font-size: 1.5rem; font-weight: 500; color: var(--client); letter-spacing: 0; }
/* home hero */
.hero { background: var(--panel); border: 1px solid var(--border); border-radius: 12px;
        padding: 26px 24px; margin: 0 0 1rem; }
.hero h1 { margin: 0 0 14px; }
.hero h1 em { font-style: normal; color: var(--client); }
.hero form { display: flex; gap: 10px; max-width: 40rem; }
.hero input { flex: 1; min-height: 46px; }
.hero button { height: 46px; padding: 0 22px; }
.hero .sub { font-size: 12.5px; color: var(--muted); margin: 10px 0 0; }
.twocol { display: grid; grid-template-columns: 1.25fr 1fr; gap: 1rem; align-items: start; }
/* estate rows (home Library/Database boards) */
.arow { display: flex; align-items: center; gap: 10px; padding: 10px 4px;
        border-top: 1px solid var(--border); color: var(--text); text-decoration: none; }
.arow:first-of-type { border-top: 0; padding-top: 0; }
.arow .t { font-weight: 600; font-size: 13.5px; }
.arow:hover { background: var(--inset); text-decoration: none; }
.arow .sp { flex: 1; }
.arow .arr { color: var(--info); }
/* sector + database-view chip grids */
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(9.5rem, 1fr)); gap: .5rem; }
.grid a { display: flex; align-items: center; gap: .5rem; background: var(--inset); border: 1px solid var(--border);
          border-radius: 8px; padding: 9px 12px; color: var(--text); text-decoration: none; font-size: 13px; }
.grid a:hover { border-color: var(--border2); text-decoration: none; }
.dot { width: .7rem; height: .7rem; border-radius: 50%; display: inline-block; flex: none; }
.scroll { overflow-x: auto; }
.scroll.tall { max-height: calc(100vh - 15rem); overflow: auto; }
table { border-collapse: collapse; width: 100%; font-size: 13px; }
th { color: var(--muted); text-align: left; font-weight: 600; font-size: 11px; text-transform: uppercase;
     letter-spacing: .5px; padding: 0 8px 8px; border-bottom: 1px solid var(--border); }
td { padding: 9px 8px; border-bottom: 1px solid var(--border); text-align: left; vertical-align: top; }
tbody tr:hover td { background: var(--inset); }
.scroll.tall th { position: sticky; top: 0; background: var(--card); z-index: 1; }
td.wrap { white-space: pre-wrap; }
pre, code { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
code { background: var(--inset); border: 1px solid var(--border); border-radius: 4px; padding: .05rem .3rem; font-size: .88em; }
pre { background: var(--inset); border: 1px solid var(--border); border-radius: 8px; padding: .75rem; overflow-x: auto; font-size: .82rem; }
pre code { background: none; border: 0; padding: 0; }
pre.doc { font-size: .8rem; white-space: pre-wrap; }
/* chips: filled = data colours (sector badges), outlined = meta, teal = info, violet = machine chips */
.badge { display: inline-block; color: #fff; border-radius: 999px; padding: 2px 10px; font-size: 11px;
         font-weight: 600; vertical-align: middle; white-space: nowrap; }
.pill { display: inline-block; border: 1px solid var(--border2); color: var(--muted); background: transparent;
        border-radius: 999px; padding: 1px 10px; font-size: 11px; font-weight: 600; vertical-align: middle; white-space: nowrap; }
.pill.info { border-color: transparent; background: var(--info-bg); color: var(--info); }
.pill.mach { border-color: transparent; background: var(--machine-bg); color: var(--machine); }
.pill.warn { border-color: transparent; background: var(--warn-bg); color: var(--warn); }
.mchip { display: inline-block; border: 1px solid var(--border2); color: var(--muted); background: transparent;
         border-radius: 999px; padding: 1px 10px; font-size: 11px; font-weight: 600; vertical-align: middle; white-space: nowrap; }
.mchip.m-commercial { border-color: var(--ok); color: var(--ok); }
.mchip.m-demonstration { border-color: var(--info); color: var(--info); }
.mchip.m-pilot { border-color: var(--action-line); color: var(--action-line); }
.mchip.m-lab { color: var(--muted); }
.muted { color: var(--muted); }
.small { font-size: .8rem; }
.snippet { font-size: .85rem; color: var(--muted); margin: .15rem 0 .1rem; }
.gap { margin: .7rem 0; padding-top: .6rem; border-top: 1px solid var(--border); }
ul { margin: .3rem 0; padding-left: 1.2rem; }
.hits li { margin: .4rem 0; }
form.filters { display: flex; flex-wrap: wrap; gap: .6rem; align-items: center; margin-bottom: .9rem; }
/* control scale (estate): 38px inputs/buttons, teal focus, native checkboxes keep accent-color */
input, select, textarea, button { font: inherit; }
button, select, textarea { -webkit-appearance: none; appearance: none; }
input:not([type="checkbox"]) { -webkit-appearance: none; appearance: none; }
input, select, textarea { min-height: 38px; padding: 8px 12px; background: var(--inset); color: var(--text);
                          border: 1px solid var(--border); border-radius: 8px; }
select { padding-right: 30px;
  background-image: linear-gradient(45deg, transparent 50%, var(--muted) 50%),
                    linear-gradient(-45deg, transparent 50%, var(--muted) 50%);
  background-position: calc(100% - 15px) calc(50% + 2px), calc(100% - 10px) calc(50% + 2px);
  background-size: 5px 5px; background-repeat: no-repeat; }
textarea { width: 100%; min-height: 0; resize: vertical; font-family: ui-monospace, Menlo, monospace; font-size: .85rem; }
input:focus, select:focus, textarea:focus { outline: 2px solid var(--info); outline-offset: 1px; }
input[type="checkbox"] { min-height: 0; width: auto; accent-color: var(--action); }
button { border: 0; border-radius: 8px; height: 38px; padding: 0 16px; font-weight: 600; line-height: 1;
         cursor: pointer; display: inline-flex; align-items: center; justify-content: center; gap: 7px;
         background: var(--action); color: var(--action-ink); }
button:hover { filter: brightness(1.08); }
button:focus-visible, a:focus-visible, summary:focus-visible { outline: 2px solid var(--info); outline-offset: 1px; }
button.small { height: 30px; padding: 0 10px; font-size: 12.5px; }
button.ghost, a.ghost { background: transparent; color: var(--info); border: 1px solid var(--border2); border-radius: 8px;
                        height: 38px; padding: 0 14px; font-weight: 600; display: inline-flex; align-items: center; }
a.ghost { text-decoration: none; }
button.example { background: transparent; color: var(--muted); border: 1px solid var(--border2); border-radius: 999px;
                 height: auto; padding: 4px 12px; font-size: 12px; font-weight: 600; }
button.example:hover { color: var(--text); border-color: var(--muted); }
label.check { display: inline-flex; gap: .25rem; align-items: center; font-size: .8rem; margin-right: .6rem; }
details { margin: .25rem 0; }
summary { cursor: pointer; color: var(--info); font-weight: 600; font-size: 13px; }
/* footer: licence line + violet machine chips for the API surfaces */
footer { margin: 28px 0 0; padding: 14px 0 6px; border-top: 1px solid var(--border); color: var(--muted);
         font-size: 12.5px; display: flex; flex-wrap: wrap; gap: .5rem 1rem; align-items: center; }
footer .sp { flex: 1; }
footer .fchip { display: inline-block; background: var(--machine-bg); color: var(--machine); border-radius: 999px;
                padding: 3px 12px; font-size: 11px; font-weight: 600; }
footer .fchip:hover { text-decoration: none; filter: brightness(1.08); }
/* canvas graph views (network explorer, atlas): on the theme tokens, like the rest of the page */
.canvasbox { position: relative; background: var(--card); border: 1px solid var(--border2); border-radius: 8px; overflow: hidden; }
.canvasbox canvas { display: block; width: 100%; height: 100%; cursor: grab; }
.canvasbox canvas.dragging { cursor: grabbing; }
.netwrap { height: min(40rem, calc(100vh - 12rem)); min-height: 24rem; margin: 0 0 1rem; }
.mapwrap { height: min(36rem, calc(100vh - 12rem)); min-height: 22rem; }
.netbar { display: flex; flex-wrap: wrap; gap: 8px 10px; align-items: center; margin: 0 0 10px; }
.netbar label { display: inline-flex; align-items: center; gap: 6px; color: var(--muted); font-size: 13px; }
.netbar label.grow { flex: 1 1 18rem; }
.netbar label.grow input { flex: 1; min-width: 0; }
details.rels { margin: 0 0 12px; }
details.rels .relgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(12rem, 1fr)); gap: 2px 14px; margin-top: 8px; }
details.rels label.check { font-size: 12.5px; margin: 0; }
.chip { display: inline-block; border: 1px solid var(--border2); background: transparent; color: var(--muted);
        border-radius: 999px; padding: 0 .55rem; font-size: .74rem; cursor: pointer; user-select: none; }
.chip.on { background: var(--action); border-color: var(--action); color: var(--action-ink); }
.legend { position: absolute; left: .6rem; bottom: .5rem; right: 1rem; display: flex; flex-wrap: wrap;
          gap: .15rem .8rem; font-size: .72rem; color: var(--muted); z-index: 2; pointer-events: none; }
.legend > span { background: var(--card); border-radius: 4px; padding: 0 3px; }
.drawer { position: absolute; top: .6rem; right: .6rem; width: 19rem; max-width: 82%; max-height: 92%;
          overflow-y: auto; background: var(--panel); color: var(--text); border: 1px solid var(--border2);
          border-radius: 8px; padding: .7rem .8rem; font-size: .82rem; display: none;
          box-shadow: 0 6px 24px rgba(0,0,0,.18); }
.drawer.open { display: block; }
.drawer h3 { margin: 0 0 .3rem; font-size: .95rem; color: var(--text); padding-right: 1.4rem; }
.drawer .kbadges { margin: 0 0 .5rem; }
.drawer dl { margin: .3rem 0; }
.drawer dt { font-weight: 600; color: var(--muted); font-size: .74rem; margin-top: .35rem; }
.drawer dd { margin: 0; overflow-wrap: anywhere; }
.drawer a { color: var(--info); }
.drawer button { margin: .5rem .4rem 0 0; padding: .2rem .55rem; font-size: .78rem; height: 28px; }
.drawer .close { position: absolute; top: .3rem; right: .5rem; background: none; border: none;
                 color: var(--muted); font-size: 1rem; padding: 0 .2rem; height: auto; }
.tip { position: absolute; pointer-events: none; background: var(--panel); color: var(--text);
       border: 1px solid var(--border2); border-radius: 6px; padding: .15rem .45rem; font-size: .76rem;
       display: none; max-width: 22rem; z-index: 3; }
table.sql td { white-space: pre-wrap; max-width: 28rem; vertical-align: top; font-size: 12.5px; }
table.sql td.null { color: var(--muted); }
textarea.sqlbox { min-height: 7.5rem; font-size: 13px; line-height: 1.5; }
/* iOS zoom guard */
@media (max-width: 860px) {
  input, select, textarea { font-size: 16px; }
  .twocol { grid-template-columns: 1fr; }
  .card { padding: 16px; }
}

/* added: distribution bars + compare table */
.bars { display: flex; flex-direction: column; gap: .3rem; }
.barrow { display: flex; align-items: center; gap: .5rem; text-decoration: none; }
.barrow .lbl { flex: 0 0 6rem; color: var(--text, #e8e6e3); font-size: .8rem; }
.barrow .fill { display: inline-block; padding: .1rem .45rem; border-radius: .25rem;
  color: #fff; font-size: .75rem; min-width: 1.6rem; text-align: center; opacity: .92; }
table.cmp th[scope="row"], table.cmp tbody th { text-align: left; color: var(--muted, #8f959d);
  font-weight: 500; white-space: nowrap; padding-right: 1rem; }
table.cmp td, table.cmp th { vertical-align: top; }
/* compare slot tray (TLEA pattern): four numbered slots + searchable add rows */
.slots { display: grid; grid-template-columns: repeat(auto-fit, minmax(13rem, 1fr)); gap: .5rem; margin-bottom: .75rem; }
.slot { display: flex; align-items: baseline; gap: .5rem; padding: .5rem .6rem;
  border: 1px dashed var(--border, #2a3138); border-radius: .4rem; min-height: 2.2rem; }
.slotno { color: var(--muted, #8f959d); font-size: .8rem; font-variant-numeric: tabular-nums; }
.slotbody { display: flex; flex-direction: column; gap: .15rem; min-width: 0; }
.slotbody a:first-child { font-weight: 600; }
.slotsub { color: var(--muted, #8f959d); font-size: .75rem; }
.slotrm { font-size: .75rem; }
.slotempty { color: var(--muted, #8f959d); font-size: .8rem; }
.arows { display: flex; flex-direction: column; }
.arow { display: flex; align-items: center; justify-content: space-between; gap: .75rem;
  padding: .35rem .25rem; border-bottom: 1px solid var(--border, #2a3138); }
.arow:last-child { border-bottom: none; }
.arow .grow { min-width: 0; display: flex; align-items: baseline; gap: .5rem; flex-wrap: wrap; }
.btn-add { padding: .15rem .6rem; border: 1px solid var(--action-line); border-radius: .3rem;
  color: var(--action-line); text-decoration: none; font-size: .8rem; white-space: nowrap; }
.btn-add:hover { background: var(--action); color: var(--action-ink); }
/* ---- document-set components (home, search register, technology datasheet) ---- */
.lbl { font-size: 10.5px; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; color: var(--muted); }
.num { font-variant-numeric: tabular-nums; }
.home-head { padding: 14px 0 22px; border-bottom: 1px solid var(--border); margin-bottom: 22px; }
.home-head h1 { font-size: clamp(26px, 3vw, 34px); letter-spacing: -.02em; line-height: 1.1; margin: 0 0 10px; }
.home-head .lead { font-size: 15.5px; color: var(--muted); max-width: 62ch; margin: 0 0 18px; }
.home-head .lead b { color: var(--text); font-weight: 650; }
.bigsearch { display: flex; gap: 10px; max-width: 44rem; }
.bigsearch input { flex: 1; min-height: 46px; font-size: 15px; }
.bigsearch button { height: 46px; padding: 0 22px; font-size: 14.5px; }
.home-grid { display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr); gap: 28px; align-items: start; }
.panel h2, .ds-sec > h2 { display: flex; align-items: baseline; gap: 10px; font-size: 11px; letter-spacing: .14em; color: var(--muted);
                          margin: 0 0 10px; padding-bottom: 8px; border-bottom: 1px solid var(--border2); }
.panel h2 .n, h2 .count { color: var(--muted); font-weight: 600; letter-spacing: 0; text-transform: none; font-size: 12px; }
.panel + .panel { margin-top: 26px; }
table.idx td { padding: 7px 8px; }
table.idx td:first-child { padding-left: 0; }
table.idx a { color: var(--text); }
table.idx a:hover { color: var(--info); text-decoration: none; }
table.idx .code { color: var(--muted); font-size: 11.5px; font-weight: 600; width: 3.5rem; }
table.idx .n { text-align: right; width: 4rem; font-variant-numeric: tabular-nums; }
table.idx .barcell { width: 38%; }
table.idx .bar { display: block; height: 6px; border-radius: 3px; background: var(--border2); }
table.idx tr:hover .bar { background: var(--info); }
table.idx tr.subhead td { padding-top: 18px; border-bottom-color: var(--border2); }
.note { font-size: 12.5px; color: var(--muted); margin: 10px 0 0; }
/* search: one toolbar, a results line, register tables grouped by kind */
.toolbar { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; padding-bottom: 16px; border-bottom: 1px solid var(--border); margin-bottom: 16px; }
.toolbar input[type=search] { flex: 1 1 18rem; }
.toolbar select { max-width: 100%; min-width: 0; text-overflow: ellipsis; }
.ds-head .aka { overflow-wrap: anywhere; }
.resulthead { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 14px; margin: 0 0 20px; font-size: 13.5px; color: var(--muted); }
.resulthead nav a { white-space: nowrap; }
.resulthead b { color: var(--text); }
.resulthead nav { display: flex; flex-wrap: wrap; gap: 4px 12px; }
.rgroup { margin: 0 0 26px; scroll-margin-top: 70px; }
.rgroup h2 { display: flex; align-items: baseline; gap: 8px; font-size: 11px; letter-spacing: .14em; color: var(--muted); margin: 0 0 4px; }
table.reg td { padding: 8px 8px; }
table.reg td:first-child { padding-left: 0; }
table.reg td.name { width: 42%; font-weight: 600; }
table.reg td.name a { color: var(--text); }
table.reg td.name a:hover { color: var(--info); }
table.reg .sub { display: block; font-weight: 400; color: var(--muted); font-size: 12.5px; margin-top: 2px; }
ol.passages { list-style: none; margin: 0; padding: 0; }
ol.passages li { padding: 12px 0; border-bottom: 1px solid var(--border); }
ol.passages .t { font-weight: 650; }
ol.passages .snippet { margin: 6px 0; max-width: 90ch; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
/* technology datasheet: head, sticky section index, numbered sections */
.ds-head { padding: 6px 0 18px; border-bottom: 1px solid var(--border2); margin-bottom: 22px; }
.ds-head .docno { font-size: 12px; color: var(--muted); margin: 0 0 6px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
.ds-head h1 { font-size: clamp(24px, 2.6vw, 32px); letter-spacing: -.02em; line-height: 1.12; margin: 0 0 10px; text-wrap: balance; }
.ds-head .chips { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin: 0 0 14px; }
.ds-meta { display: grid; grid-template-columns: repeat(auto-fit, minmax(8.5rem, 1fr)); gap: 0; margin: 0 0 12px;
           border: 1px solid var(--border2); border-radius: 8px; overflow: hidden; }
.ds-meta > div { padding: 8px 12px; border-left: 1px solid var(--border); }
.ds-meta > div:first-child { border-left: 0; }
.ds-meta dt { font-size: 10px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--muted); }
.ds-meta dd { margin: 2px 0 0; font-weight: 650; font-variant-numeric: tabular-nums; }
.ds-meta dd.held { color: var(--warn); }
.ds-head .aka { font-size: 13px; color: var(--muted); margin: 0 0 4px; }
.ds-head .actions { display: flex; gap: 10px; flex-wrap: wrap; margin-top: 12px; }
.ds-body { display: grid; grid-template-columns: 11rem minmax(0, 1fr); gap: 32px; align-items: start; }
.toc { position: sticky; top: 74px; font-size: 13px; }
.toc a { display: flex; gap: 8px; padding: 4px 0; color: var(--muted); text-decoration: none; }
.toc a:hover { color: var(--text); }
.toc a .no { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; color: var(--client); font-size: 11.5px; width: 1.6rem; }
.ds-sec { margin: 0 0 30px; scroll-margin-top: 70px; }
.ds-sec > h2 { font-size: 12px; color: var(--text); }
.ds-sec > h2 .no { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; color: var(--client); letter-spacing: 0; }
.ds-sec p { max-width: 80ch; }
.ds-sec .principle { font-size: 15px; line-height: 1.6; }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; }
.two h3 { margin: 0 0 6px; font-size: 11px; letter-spacing: .12em; text-transform: uppercase; color: var(--muted); }
ul.plain { list-style: none; padding: 0; margin: 0; }
ul.plain li { padding: 6px 0 6px 16px; border-bottom: 1px solid var(--border); position: relative; }
ul.plain li::before { content: ""; position: absolute; left: 0; top: 15px; width: 7px; height: 1.5px; background: var(--info); }
ul.plain.minus li::before { background: var(--muted); }
table.sched td.metric { min-width: 10rem; }
table.sched td.src { min-width: 9rem; max-width: 16rem; overflow-wrap: anywhere; }
table.sched td.v { white-space: nowrap; font-weight: 650; font-variant-numeric: tabular-nums; }
table.sched td.basis { color: var(--muted); font-size: 12.5px; min-width: 16rem; }
table.sched td.no, table.sched th.no { width: 2.2rem; color: var(--muted); font-variant-numeric: tabular-nums; }
table.sched .type { font-size: 11px; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; color: var(--muted); }
/* process diagram (server-drawn SVG; no external script) */
.pfdwrap { overflow-x: auto; padding: 4px 0 8px; }
svg.pfd { display: block; max-width: 100%; height: auto; }
svg.pfd rect.box { fill: var(--card); stroke: var(--info); stroke-width: 1.3; }
svg.pfd .tag { fill: var(--client); font: 600 10.5px ui-monospace, SFMono-Regular, Menlo, monospace; }
svg.pfd .nm { fill: var(--text); font: 650 12.5px ui-sans-serif, system-ui, sans-serif; }
svg.pfd .eq { fill: var(--muted); font: 11px ui-sans-serif, system-ui, sans-serif; }
svg.pfd .ln { fill: none; stroke: var(--muted); stroke-width: 1.4; }
svg.pfd .ln.back { stroke-dasharray: 5 4; }
svg.pfd .ah { fill: var(--muted); }
svg.pfd .st { fill: var(--text); font: 10.5px ui-sans-serif, system-ui, sans-serif; paint-order: stroke; stroke: var(--bg); stroke-width: 4px; stroke-linejoin: round; }
details.steps { margin-top: 8px; }
/* gaps as HOLD notes (the drawing convention for unconfirmed data) */
.hold { display: grid; grid-template-columns: 3.6rem minmax(0, 1fr); gap: 14px; border: 1px dashed var(--warn); border-radius: 8px;
        padding: 12px 14px; margin: 0 0 10px; }
.hold .stamp { color: var(--warn); font-weight: 800; font-size: 11px; letter-spacing: .14em; text-align: center; line-height: 1.2;
               border-right: 1px dashed var(--warn); padding-right: 12px; }
.hold .stamp b { display: block; font-size: 20px; letter-spacing: 0; }
.hold p { margin: 0 0 4px; }
.hold .next { margin-top: 6px; }
/* sections, not boxes: the remaining .card wrappers read as document sections */
.card { background: none; border: 0; border-top: 1px solid var(--border2); border-radius: 0; padding: 18px 0 4px; margin: 0 0 16px; }
.container > .card:first-child, .pg-head + .card, .toolbar + .card, .tabs + .card { border-top: 0; padding-top: 0; }
.card.narrow, .card.error { border: 1px solid var(--border2); border-radius: 10px; padding: 18px 20px; }
.card.error { border-color: var(--danger); }
.card.mach { border-top-color: var(--machine-line); }
.card h1 { font-size: 22px; letter-spacing: -.01em; }
.pg-head { margin: 4px 0 16px; }
.pg-head h1 { font-size: clamp(22px, 2.3vw, 28px); letter-spacing: -.02em; line-height: 1.15; margin: 0 0 6px; }
.pg-head .lead { color: var(--muted); max-width: 76ch; margin: 0; font-size: 14.5px; }
table.reg th.n, table.reg td.n { text-align: right; width: 5.5rem; font-variant-numeric: tabular-nums; }
.held { color: var(--warn); }
@media (max-width: 1180px) {
  .ds-body { display: block; }
  .toc { position: static; display: flex; flex-wrap: wrap; gap: 2px 14px; padding: 0 0 14px; margin-bottom: 18px; border-bottom: 1px solid var(--border); }
  .home-grid { grid-template-columns: 1fr; }
}
@media (max-width: 720px) {
  .two { grid-template-columns: 1fr; }
  table.idx .barcell { display: none; }
  table.reg td.name { width: auto; }
}
"""

# Interactive force-directed network for /database/graph. Self-contained vanilla JS on one canvas:
# spring-embedder with per-kind clustering, pan/zoom, click for details, double-click to expand.
# Uses the NET config object injected just before this script by the database_graph handler.
GRAPH_JS = """
(() => {
  const cv = document.getElementById("net");
  if (!cv || typeof NET === "undefined") return;
  const ctx = cv.getContext("2d");
  const tip = document.getElementById("nettip");
  const drawer = document.getElementById("drawer");
  const dpr = window.devicePixelRatio || 1;
  const nodes = new Map();
  const edges = [];
  let center = null, alpha = 0, sel = null, hover = null, userMoved = false, frame = 0;
  const view = { x: 0, y: 0, k: 1 };

  // Colours come from the page's theme tokens, so the canvas follows Auto / Light / Dark;
  // re-read when the theme attribute or the OS scheme changes.
  let pal = {};
  // Custom properties read back unresolved (light-dark(...)), which a canvas cannot parse, so
  // each token is resolved through a hidden probe element's computed colour.
  const probe = document.createElement("span");
  probe.style.display = "none";
  document.body.appendChild(probe);
  function readPal() {
    const v = (n) => { probe.style.color = "var(" + n + ")"; return getComputedStyle(probe).color; };
    pal = { bg: v("--card"), text: v("--text"), muted: v("--muted"), client: v("--client"), halo: v("--card") };
  }
  readPal();
  new MutationObserver(readPal).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", readPal);
  const kindColor = (k) => NET.kindColors[k] || pal.muted;
  const relColor = (r) => NET.relColors[r] || "#7d8a97";
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g,
    (c) => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));

  const W = () => cv.width / dpr, H = () => cv.height / dpr;
  function resize() { cv.width = Math.max(300, cv.clientWidth) * dpr; cv.height = Math.max(220, cv.clientHeight) * dpr; }
  window.addEventListener("resize", () => { resize(); fit(); });
  resize();

  function addNode(n, cx, cy) {
    const nid = n.id || n.node_id;
    let v = nodes.get(nid);
    if (v) { v.kind = n.kind; v.label = n.label || nid; v.props = n.props || {}; return v; }
    const a = Math.random() * 6.2832, r = 40 + Math.random() * 140;
    v = { id: nid, kind: n.kind, label: n.label || nid, props: n.props || {},
          x: (cx || 0) + Math.cos(a) * r, y: (cy || 0) + Math.sin(a) * r, vx: 0, vy: 0, deg: 0 };
    nodes.set(nid, v);
    return v;
  }
  function addEdges(list) {
    for (const e of list) {
      const a = nodes.get(e.src), b = nodes.get(e.dst);
      if (!a || !b) continue;
      if (edges.some((x) => x.a === a && x.b === b && x.rel === e.rel)) continue;
      edges.push({ a, b, rel: e.rel });
    }
    for (const v of nodes.values()) v.deg = 0;
    for (const e of edges) { e.a.deg++; e.b.deg++; }
  }
  function s2w(px, py) { return { x: (px - W() / 2) / view.k + view.x, y: (py - H() / 2) / view.k + view.y }; }

  const checked = () => [...document.querySelectorAll("#netcontrols input[name=rels]:checked")].map((x) => x.value);
  const depthVal = () => parseInt(document.getElementById("netdepth").value, 10) || 1;

  async function load(id, opts) {
    if (!id) return;
    const o = opts || {};
    const p = new URLSearchParams();
    p.set("id", id);
    p.set("depth", String(o.depth || depthVal()));
    const rels = o.rels || checked();
    if (rels.length) p.set("rels", rels.join(","));
    try {
      const r = await fetch("/database/graph/neighborhood.json?" + p.toString());
      const j = await r.json();
      if (!r.ok || j.error) throw new Error(j.error || ("HTTP " + r.status));
      if (o.keep) {
        j.neighbors.forEach((n) => addNode(n));
        addNode(j.center);
        addEdges(j.edges);
        alpha = Math.max(alpha, 0.7);
      } else {
        nodes.clear(); edges.length = 0; sel = null; hover = null; hideDrawer();
        userMoved = false;
        center = addNode(j.center);
        j.neighbors.forEach((n) => addNode(n));
        addEdges(j.edges);
        alpha = 1;
        fit();
      }
    } catch (err) { flash(String(err.message || err)); }
  }

  function fit() {
    if (!nodes.size) return;
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    for (const v of nodes.values()) {
      x0 = Math.min(x0, v.x); y0 = Math.min(y0, v.y); x1 = Math.max(x1, v.x); y1 = Math.max(y1, v.y);
    }
    const pad = 70;
    view.x = (x0 + x1) / 2; view.y = (y0 + y1) / 2;
    view.k = Math.min(2.5, Math.max(0.05, Math.min((W() - pad) / Math.max(80, x1 - x0 + pad), (H() - pad) / Math.max(80, y1 - y0 + pad))));
  }

  function tick() {
    const list = [...nodes.values()];
    const n = list.length;
    if (alpha > 0.004 && n > 1) {
      const rep = 1400;
      for (let i = 0; i < n; i++) {
        const a = list[i];
        for (let j = i + 1; j < n; j++) {
          const b = list[j];
          let dx = a.x - b.x, dy = a.y - b.y, d2 = dx * dx + dy * dy;
          if (d2 < 0.01) { dx = Math.random() - 0.5; dy = Math.random() - 0.5; d2 = 0.25; }
          const d = Math.sqrt(d2), f = rep / d2;
          const fx = (dx / d) * f, fy = (dy / d) * f;
          a.vx += fx; a.vy += fy; b.vx -= fx; b.vy -= fy;
        }
      }
      for (const e of edges) {
        const dx = e.b.x - e.a.x, dy = e.b.y - e.a.y;
        const d = Math.sqrt(dx * dx + dy * dy) || 1;
        const f = (d - 70) * 0.03, fx = (dx / d) * f, fy = (dy / d) * f;
        e.a.vx += fx; e.a.vy += fy; e.b.vx -= fx; e.b.vy -= fy;
      }
      const cent = {};
      for (const v of list) {
        const c = cent[v.kind] || (cent[v.kind] = { x: 0, y: 0, c: 0 });
        c.x += v.x; c.y += v.y; c.c++;
      }
      for (const k in cent) { cent[k].x /= cent[k].c; cent[k].y /= cent[k].c; }
      for (const v of list) {
        v.vx += (cent[v.kind].x - v.x) * 0.012 - v.x * 0.006;
        v.vy += (cent[v.kind].y - v.y) * 0.012 - v.y * 0.006;
        v.vx *= 0.8; v.vy *= 0.8;
        v.x += Math.max(-30, Math.min(30, v.vx));
        v.y += Math.max(-30, Math.min(30, v.vy));
      }
      alpha *= 0.988;
    }
    if (!userMoved && alpha > 0.05 && ++frame % 24 === 0) fit();
    draw();
    requestAnimationFrame(tick);
  }

  function draw() {
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = pal.bg;
    ctx.fillRect(0, 0, W(), H());
    ctx.translate(W() / 2, H() / 2);
    ctx.scale(view.k, view.k);
    ctx.translate(-view.x, -view.y);
    ctx.lineWidth = 1 / view.k;
    ctx.font = (11 / view.k) + "px system-ui, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    const named = view.k > 0.75;
    for (const e of edges) {
      ctx.strokeStyle = relColor(e.rel);
      ctx.globalAlpha = 0.5;
      ctx.beginPath(); ctx.moveTo(e.a.x, e.a.y); ctx.lineTo(e.b.x, e.b.y); ctx.stroke();
    }
    ctx.globalAlpha = 1;
    const taken = [], labelOf = new Map();
    const pinned = (v) => v === sel || v === hover || v === center;
    const order = [...nodes.values()].sort((a, b) => (pinned(b) - pinned(a)) || (b.deg - a.deg));
    for (const v of order) {
      if (!(pinned(v) || named || v.deg >= 6)) continue;
      const r = 3 + Math.sqrt(v.deg) * 1.7;
      const t = v.label.length > 34 ? v.label.slice(0, 33) + "\\u2026" : v.label;
      const w = ctx.measureText(t).width, hgt = 13 / view.k, x0 = v.x - w / 2, y0 = v.y + r + 2 / view.k;
      if (!pinned(v) && taken.some((b) => x0 < b[2] && b[0] < x0 + w && y0 < b[3] && b[1] < y0 + hgt)) continue;
      taken.push([x0, y0, x0 + w, y0 + hgt]);
      labelOf.set(v, [t, y0]);
    }
    for (const v of nodes.values()) {
      const r = 3 + Math.sqrt(v.deg) * 1.7;
      ctx.fillStyle = kindColor(v.kind);
      ctx.beginPath(); ctx.arc(v.x, v.y, r, 0, 6.2832); ctx.fill();
      if (v === center || v === sel) {
        ctx.strokeStyle = v === center ? pal.text : pal.client;
        ctx.lineWidth = 1.6 / view.k;
        ctx.beginPath(); ctx.arc(v.x, v.y, r + 3.5 / view.k, 0, 6.2832); ctx.stroke();
        ctx.lineWidth = 1 / view.k;
      }
    }
    ctx.lineJoin = "round";
    ctx.lineWidth = 3 / view.k;
    ctx.strokeStyle = pal.halo;
    ctx.fillStyle = pal.text;
    for (const [v, [t, y0]] of labelOf) {
      ctx.strokeText(t, v.x, y0);
      ctx.fillText(t, v.x, y0);
    }
  }

  function pick(x, y) {
    let best = null, bd = 1e9;
    for (const v of nodes.values()) {
      const r = 3 + Math.sqrt(v.deg) * 1.7 + 4 / view.k;
      const d = (v.x - x) * (v.x - x) + (v.y - y) * (v.y - y);
      if (d < r * r && d < bd) { best = v; bd = d; }
    }
    return best;
  }

  function nodeLink(n) {
    const i = n.id.indexOf(":");
    const kind = n.id.slice(0, i), key = n.id.slice(i + 1);
    if (kind === "technology") return "/technologies/" + encodeURIComponent(key);
    if (kind === "source") return "/sources/" + encodeURIComponent(key);
    if (kind === "document") return "/documents?path=" + encodeURIComponent(key);
    if (kind === "gap") return "/technologies/" + encodeURIComponent(key.split(":")[0]);
    if (kind === "sector") return "/technologies?sector=" + encodeURIComponent(key);
    return "";
  }

  function showDrawer(n) {
    sel = n;
    const props = n.props || {};
    const rows = Object.keys(props).filter((k) => props[k] !== "" && props[k] != null)
      .map((k) => "<dt>" + esc(k) + "</dt><dd>" +
        esc(Array.isArray(props[k]) ? props[k].join(", ") : props[k]) + "</dd>").join("");
    const link = nodeLink(n);
    drawer.innerHTML =
      '<button class="close" id="dclose" aria-label="Close">\\u2715</button>' +
      "<h3>" + esc(n.label) + "</h3>" +
      '<p class="kbadges"><span class="badge" style="background:' + kindColor(n.kind) + '">' + esc(n.kind) + "</span></p>" +
      "<dl><dt>id</dt><dd>" + esc(n.id) + "</dd></dl>" +
      (rows ? "<dl>" + rows + "</dl>" : "") +
      (link ? '<p><a href="' + link + '">Open in the library \\u2192</a></p>' : "") +
      '<p><button id="dexpand">Expand</button><button id="dcenter">Set as centre</button>' +
      '<button class="example" id="dfit">Fit</button></p>';
    drawer.classList.add("open");
    document.getElementById("dclose").onclick = hideDrawer;
    document.getElementById("dexpand").onclick = () => load(n.id, { depth: 1, keep: true });
    document.getElementById("dcenter").onclick = () => load(n.id, { depth: depthVal() });
    document.getElementById("dfit").onclick = fit;
  }
  function hideDrawer() { drawer.classList.remove("open"); sel = null; }
  function flash(msg) {
    tip.style.display = "block"; tip.style.left = "12px"; tip.style.top = "12px"; tip.textContent = msg;
    setTimeout(() => { tip.style.display = "none"; }, 4500);
  }

  function pos(e) { const r = cv.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; }
  let pan = null;
  cv.addEventListener("mousedown", (e) => { pan = { s: pos(e), vx: view.x, vy: view.y, moved: false }; cv.classList.add("dragging"); });
  window.addEventListener("mousemove", (e) => {
    if (pan) {
      const p = pos(e), dx = p.x - pan.s.x, dy = p.y - pan.s.y;
      if (Math.abs(dx) + Math.abs(dy) > 3) { pan.moved = true; userMoved = true; }
      view.x = pan.vx - dx / view.k;
      view.y = pan.vy - dy / view.k;
      return;
    }
    if (e.target !== cv) { hover = null; tip.style.display = "none"; return; }
    const p = pos(e), w = s2w(p.x, p.y);
    hover = pick(w.x, w.y);
    if (hover) {
      tip.style.display = "block"; tip.style.left = (p.x + 12) + "px"; tip.style.top = (p.y + 12) + "px";
      tip.textContent = hover.label + " (" + hover.kind + ")";
      cv.style.cursor = "pointer";
    } else { tip.style.display = "none"; cv.style.cursor = ""; }
  });
  window.addEventListener("mouseup", (e) => {
    if (!pan) return;
    const clicked = !pan.moved;
    pan = null;
    cv.classList.remove("dragging");
    if (clicked && e.target === cv) {
      const p = pos(e), w = s2w(p.x, p.y);
      const hit = pick(w.x, w.y);
      if (hit) showDrawer(hit); else hideDrawer();
    }
  });
  cv.addEventListener("dblclick", (e) => {
    const p = pos(e), w = s2w(p.x, p.y);
    const hit = pick(w.x, w.y);
    if (hit) load(hit.id, { depth: 1, keep: true });
  });
  cv.addEventListener("wheel", (e) => {
    e.preventDefault();
    userMoved = true;
    const p = pos(e), w = s2w(p.x, p.y);
    view.k = Math.min(8, Math.max(0.05, view.k * Math.exp(-e.deltaY * 0.0012)));
    view.x = w.x - (p.x - W() / 2) / view.k;
    view.y = w.y - (p.y - H() / 2) / view.k;
  }, { passive: false });

  const form = document.getElementById("netcontrols");
  const nodebox = document.getElementById("nodebox");
  const datalist = document.getElementById("nodelist");
  let deb = 0;
  nodebox.addEventListener("input", () => {
    clearTimeout(deb);
    const q = nodebox.value.trim();
    if (q.length < 2) { datalist.innerHTML = ""; return; }
    deb = setTimeout(async () => {
      try {
        const r = await fetch("/database/graph/nodes.json?q=" + encodeURIComponent(q));
        const j = await r.json();
        if (Array.isArray(j)) {
          datalist.innerHTML = j.map((n) =>
            '<option value="' + esc(n.id) + '">' + esc(n.label) + "</option>").join("");
        }
      } catch (err) { /* suggestions are optional */ }
    }, 250);
  });
  form.addEventListener("submit", (e) => { e.preventDefault(); load(nodebox.value.trim()); });
  document.getElementById("netdepth").addEventListener("change", () => { if (center) load(center.id); });
  form.querySelectorAll("input[name=rels]").forEach((x) =>
    x.addEventListener("change", () => { if (center) load(center.id); }));
  document.getElementById("netfit").addEventListener("click", fit);

  if (NET.node) load(NET.node, { depth: NET.depth, rels: NET.rels });
  tick();
})();
"""

# The atlas for /database/map: the whole knowledge graph as a constellation. One bubble per node
# kind sized by its live count, one drifting dot per real node (capped), and ribbons for the
# kind-pairs that actually have edges. Uses the ATLAS config object injected before this script.
ATLAS_JS = """
(() => {
  const cv = document.getElementById("atlas");
  if (!cv || typeof ATLAS === "undefined") return;
  const ctx = cv.getContext("2d");
  const tip = document.getElementById("atlastip");
  const dpr = window.devicePixelRatio || 1;
  const kinds = ATLAS.kinds || [];

  // Colours come from the page's theme tokens, so the canvas follows Auto / Light / Dark;
  // re-read when the theme attribute or the OS scheme changes.
  let pal = {};
  // Custom properties read back unresolved (light-dark(...)), which a canvas cannot parse, so
  // each token is resolved through a hidden probe element's computed colour.
  const probe = document.createElement("span");
  probe.style.display = "none";
  document.body.appendChild(probe);
  function readPal() {
    const v = (n) => { probe.style.color = "var(" + n + ")"; return getComputedStyle(probe).color; };
    pal = { bg: v("--card"), text: v("--text"), muted: v("--muted"), client: v("--client"), halo: v("--card") };
  }
  readPal();
  new MutationObserver(readPal).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", readPal);
  const color = (k) => ATLAS.kindColors[k] || pal.muted;
  const relColor = (r) => ATLAS.relColors[r] || "#7d8a97";
  let t = 0;
  let lastW = 0, lastH = 0;

  function resize() { cv.width = Math.max(300, cv.clientWidth) * dpr; cv.height = Math.max(240, cv.clientHeight) * dpr; }
  window.addEventListener("resize", () => { resize(); layout(); });
  resize();

  const K = Math.max(1, kinds.length);
  function layout() {
    lastW = cv.width; lastH = cv.height;
    const w = cv.width / dpr, h = cv.height / dpr;
    const R = Math.min(w, h) * 0.33, maxn = kinds.length ? kinds[0].n : 1, maxr = Math.min(w, h) * 0.14;
    kinds.forEach((k, i) => {
      const a = -Math.PI / 2 + (i * 2 * Math.PI) / K;
      k.bx = w / 2 + Math.cos(a) * R;
      k.by = h / 2 + Math.sin(a) * R;
      k.r = Math.max(16, maxr * Math.sqrt(k.n / maxn));
    });
  }
  layout();

  const byKind = kinds.map(() => []);
  kinds.forEach((k, ki) => {
    const m = Math.min(k.n, 140);
    for (let i = 0; i < m; i++) {
      const a = Math.random() * 6.2832, rr = Math.sqrt(Math.random()) * 0.92;
      byKind[ki].push({ dx: Math.cos(a) * rr, dy: Math.sin(a) * rr, ph: Math.random() * 6.2832, sp: 0.4 + Math.random() * 0.8 });
    }
  });
  const ribbons = (ATLAS.pairs || []).filter((p) => p.n >= 3).slice(0, 36)
    .map((p) => ({ ...p, a: kinds.find((k) => k.kind === p.src_kind), b: kinds.find((k) => k.kind === p.dst_kind) }))
    .filter((p) => p.a && p.b);

  function ctrl(rb) {
    const w = cv.width / dpr, h = cv.height / dpr;
    const mx = (rb.a.bx + rb.b.bx) / 2, my = (rb.a.by + rb.b.by) / 2;
    return { x: (w / 2 + mx) / 2, y: (h / 2 + my) / 2 };
  }

  function draw() {
    if (cv.width !== lastW || cv.height !== lastH) layout();
    const w = cv.width / dpr, h = cv.height / dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = pal.bg;
    ctx.fillRect(0, 0, w, h);
    for (const rb of ribbons) {
      const c = ctrl(rb);
      ctx.strokeStyle = relColor(rb.rel);
      ctx.globalAlpha = 0.3;
      ctx.lineWidth = Math.min(9, 0.7 + Math.log10(1 + rb.n) * 1.8);
      ctx.beginPath();
      ctx.moveTo(rb.a.bx, rb.a.by);
      ctx.quadraticCurveTo(c.x, c.y, rb.b.bx, rb.b.by);
      ctx.stroke();
    }
    ctx.globalAlpha = 1;
    kinds.forEach((k, ki) => {
      ctx.fillStyle = color(k.kind);
      ctx.globalAlpha = 0.15;
      ctx.beginPath(); ctx.arc(k.bx, k.by, k.r, 0, 6.2832); ctx.fill();
      ctx.globalAlpha = 1;
      ctx.strokeStyle = color(k.kind);
      ctx.lineWidth = 1;
      ctx.stroke();
      ctx.fillStyle = color(k.kind);
      for (const d of byKind[ki]) {
        ctx.globalAlpha = 0.7;
        ctx.beginPath();
        ctx.arc(k.bx + d.dx * k.r + Math.sin(t * d.sp + d.ph) * 3,
                k.by + d.dy * k.r + Math.cos(t * d.sp * 0.8 + d.ph) * 3, 1.5, 0, 6.2832);
        ctx.fill();
      }
      ctx.globalAlpha = 1;
      ctx.font = "600 12px system-ui, sans-serif";
      ctx.textAlign = "center";
      ctx.lineJoin = "round";
      ctx.lineWidth = 4;
      ctx.strokeStyle = pal.halo;
      const label = k.kind + " \\u00b7 " + k.n, ly = Math.min(h - 16, k.by + k.r + 8);
      ctx.strokeText(label, k.bx, ly);
      ctx.fillStyle = pal.text;
      ctx.fillText(label, k.bx, ly);
    });
  }

  function pick(p) {
    for (const k of kinds) {
      const dx = p.x - k.bx, dy = p.y - k.by;
      if (dx * dx + dy * dy <= k.r * k.r) return { type: "kind", k };
    }
    for (const rb of ribbons) {
      const c = ctrl(rb);
      for (let i = 0; i <= 24; i++) {
        const u = i / 24, iu = 1 - u;
        const x = iu * iu * rb.a.bx + 2 * iu * u * c.x + u * u * rb.b.bx;
        const y = iu * iu * rb.a.by + 2 * iu * u * c.y + u * u * rb.b.by;
        const dx = p.x - x, dy = p.y - y;
        if (dx * dx + dy * dy < 49) return { type: "rel", rb };
      }
    }
    return null;
  }
  function pos(e) { const r = cv.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; }
  cv.addEventListener("mousemove", (e) => {
    const p = pos(e), hit = pick(p);
    if (hit) {
      tip.style.display = "block"; tip.style.left = (p.x + 12) + "px"; tip.style.top = (p.y + 12) + "px";
      tip.textContent = hit.type === "kind"
        ? hit.k.kind + " \\u2014 " + hit.k.n + " nodes \\u00b7 click to open the network here"
        : hit.rb.rel + " \\u2014 " + hit.rb.n + " edges (" + hit.rb.src_kind + " \\u2192 " + hit.rb.dst_kind + ")";
      cv.style.cursor = "pointer";
    } else { tip.style.display = "none"; cv.style.cursor = ""; }
  });
  cv.addEventListener("click", async (e) => {
    const hit = pick(pos(e));
    if (!hit || hit.type !== "kind") return;
    try {
      const r = await fetch("/database/graph/center.json?kind=" + encodeURIComponent(hit.k.kind));
      const j = await r.json();
      if (j.id) window.location.href = "/database/graph?node=" + encodeURIComponent(j.id) + "&depth=2";
    } catch (err) { /* navigation is best-effort */ }
  });
  (function frame() { t += 0.016; draw(); requestAnimationFrame(frame); })();
})();
"""


def is_web_path(path: str) -> bool:
    """True for "/" and any path starting with a PREFIX at a segment boundary (/technologiesx is not a web path)."""
    if path == "/":
        return True
    return any(path == p or path.startswith(p + "/") for p in PREFIXES)


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else ""


def _account(request: Request) -> dict | None:
    """The authenticated identity from the hilir Access bearer token the edge
    forwarded (agent/auth.py verifies signature + iss/aud/exp against the
    issuer's JWKS). The token proves *who* — via the provider's userinfo
    endpoint, the standard OIDC source for the email scope, cached per token
    inside the verifier — and the account row still decides the role, so
    removing a row in the admin page revokes access within the account-cache
    window. No other credential exists (step 3): no library key, no per-user
    keys, no cookie sessions."""
    given = request.headers.get("authorization", "").removeprefix("Bearer ").strip()
    if not given or hilir_auth is None or given.count(".") != 2:
        return None
    identity = hilir_auth.verify(given)
    if not identity:
        return None
    info = hilir_auth.identity(given) or {}
    email = (info.get("email") or identity.get("email") or "").strip().lower()
    row = userstore.accounts().get(email) if email else None
    if not row:
        return None
    return {"kind": "hilir", "email": email, "name": row.get("name") or email,
            "role": row.get("role") or "user"}


def _sign_in_will_not_help(request: Request) -> bool:
    """True when a VALID hilir Access bearer token was forwarded but the caller
    still has no account row here. Sending that browser to /login loops
    forever: Access silently re-issues the same identity every time (observed
    as Safari's too-many-redirects error, 2026-11-07)."""
    given = request.headers.get("authorization", "").removeprefix("Bearer ").strip()
    if not given or hilir_auth is None or given.count(".") != 2:
        return False
    return hilir_auth.verify(given) is not None


def _no_account_response(request: Request) -> Response:
    """403 page for a signed-in caller the account store does not know."""
    given = request.headers.get("authorization", "").removeprefix("Bearer ").strip()
    info = (hilir_auth.identity(given) or {}) if given else {}
    who = esc(info.get("email") or "your account")
    resp = _page("No access", f'<section class="card narrow"><h1>No access here</h1>'
                              f'<p>Signed in as <b>{who}</b> at hilir Access, but this '
                              f'account is not registered on the Technology Library.</p>'
                              '<p class="muted small">Ask an administrator to add it on the '
                              'admin page, or sign in with a different account.</p></section>')
    resp.status_code = 403
    return resp


def _is_admin(request: Request) -> bool:
    account = _account(request)
    return bool(account) and account["role"] == "admin"


def esc(value) -> str:
    return html.escape(str(value)) if value is not None else ""


def _trunc(value, n: int) -> str:
    text = "" if value is None else str(value)
    return text if len(text) <= n else text[:n] + "…"


def _int(value, default, low, high):
    try:
        return max(low, min(high, int(value)))
    except (TypeError, ValueError):
        return default


def _safe_next(value) -> str:
    return value if isinstance(value, str) and value.startswith("/") and not value.startswith("//") else "/"


def _badge(text, color=None) -> str:
    # a colour means a data chip (sector codes keep their catalogue hue); no colour means a
    # neutral meta chip (licence, reuse level, search mode, gap field)
    if not text:
        return ""
    if color:
        return f'<span class="badge" style="background:{esc(color)}">{esc(text)}</span>'
    return f'<span class="pill">{esc(text)}</span>'


def _sector_badge(code) -> str:
    return _badge(code, SECTOR_COLORS.get(code, COLOR_FALLBACK))


def _maturity_badge(maturity) -> str:
    # outlined estate-hue chips: commercial ok, demonstration info, pilot ember, lab muted
    if maturity in MATURITIES:
        return f'<span class="mchip m-{esc(maturity)}">{esc(maturity)}</span>'
    return _pill(str(maturity or ""))


def _pill(text) -> str:
    return f'<span class="pill">{esc(text)}</span>' if text else ""


def _section(title, inner) -> str:
    head = f"<h2>{esc(title)}</h2>" if title else ""
    return f'<section class="card">{head}{inner}</section>'


def _error_box(message) -> str:
    return f'<section class="card error"><p>{esc(message)}</p></section>'


def _select(name, options, selected="") -> str:
    rendered = "".join(
        f'<option value="{esc(value)}"{" selected" if value == (selected or "") else ""}>{esc(label)}</option>'
        for value, label in options)
    return f'<select name="{name}">{rendered}</select>'


def _meta_table(pairs) -> str:
    """pairs are (label, html) values, already escaped by the caller; empty values are skipped."""
    rows = "".join(f"<tr><th>{esc(label)}</th><td>{value}</td></tr>"
                   for label, value in pairs if value not in (None, "", []))
    return f'<div class="scroll"><table>{rows}</table></div>'


def _meta_value(value) -> str:
    if isinstance(value, list):
        value = ", ".join(str(v) for v in value)
    return _trunc(value, 200)


def _figure_value(fig) -> str:
    low, high, unit = fig.get("low"), fig.get("high"), fig.get("unit") or ""
    if low is not None and high is not None and low != high:
        return f"{low}–{high} {unit}".strip()
    value = low if low is not None else high
    return f"{value} {unit}".strip() if value is not None else "—"


def _source_link(source, width=60) -> str:
    url = (source or {}).get("url")
    if not url:
        return "—"
    return f'<a href="{esc(url)}">{esc(_trunc((source or {}).get("note") or url, width))}</a>'


def _card_counts():
    """(cards per sector/discipline code, cards per maturity) — the live cards first, the catalog
    files as fallback (the summary rows of the SQLite path carry no sector)."""
    import collections

    def from_files():
        try:
            return technology_records.load_cards()
        except OSError:
            return []
    try:
        cards = _db_first(pg.tech_cards, from_files) or []
    except Exception:  # the counts are an index, never a reason for the home page to fail
        _db_degraded.set(True)
        cards = from_files()
    return (collections.Counter(c.get("sector") for c in cards),
            collections.Counter(c.get("maturity") for c in cards))


def _compare_table(selected):
    """Side-by-side comparison of 2-4 technology cards."""
    def names(card, key, n=4):
        vals = card.get(key) or []
        out = []
        for v in vals[:n]:
            out.append(v.get("name") if isinstance(v, dict) and v.get("name") else str(v))
        more = len(vals) - len(out)
        return "; ".join(out) + (f" (+{more})" if more > 0 else "")

    def figures(card, key, n=2):
        figs = card.get(key) or []
        out = []
        for f in figs[:n]:
            if not isinstance(f, dict):
                continue
            lo, hi = f.get("low"), f.get("high")
            val = f"{lo}-{hi}" if lo is not None and hi is not None and lo != hi else str(hi if hi is not None else lo)
            out.append(f"{f.get('metric')}: {val} {f.get('unit', '')}".strip())
        more = len(figs) - len(out)
        return "<br>".join(esc(o) for o in out) + (esc(f" (+{more})") if more > 0 else "")

    head = "".join(f'<th>{esc(c.get("name"))}</th>' for c in selected)
    def row(label, render):
        return f"<tr><th>{esc(label)}</th>" + "".join(f"<td>{render(c)}</td>" for c in selected) + "</tr>"
    rows = "".join([
        row("Sector", lambda c: _sector_badge(c.get("sector"))),
        row("Category", lambda c: esc(c.get("category"))),
        row("Maturity", lambda c: _maturity_badge(c.get("maturity"))),
        row("TRL", lambda c: esc(c.get("trl") or "")),
        row("Applications", lambda c: esc("; ".join((c.get("applications") or [])[:3]))),
        row("Key equipment", lambda c: names(c, "key_equipment")),
        row("Suppliers", lambda c: names(c, "suppliers")),
        row("Performance", lambda c: figures(c, "performance") or '<span class="muted">—</span>'),
        row("Costs", lambda c: figures(c, "costs") or '<span class="muted">—</span>'),
        row("Reference plants", lambda c: str(len(c.get("reference_plants") or []))),
        row("Sources cited", lambda c: str(len(c.get("sources") or []))),
    ])
    return f'<div class="scroll"><table class="cmp"><thead><tr><th></th>{head}</tr></thead><tbody>{rows}</tbody></table></div>'


def _db_panel() -> str:
    steps = (
        "Have the self-hosted Postgres (<code>pgvector/pgvector:pg18</code>, database <code>techlib</code>) "
        "running and reachable — see docs/POSTGRES.md.",
        "<code>pip install -r requirements-postgres.txt</code>",
        "<code>export DATABASE_URL=&lt;owner DSN&gt;</code>",
        "<code>python tools/load_postgres.py</code>",
        "<code>OG_READONLY_PASSWORD=... python tools/load_postgres.py --grant-readonly</code>",
        "Set the printed read-only DSN as this server's <code>DATABASE_URL</code> "
        "(the container's <code>/mnt/vault/secrets/techlib.env</code> on the VPS) and redeploy.",
    )
    links = " · ".join(f'<a href="{href}">{label}</a>' for href, label in (
        ("/database/sql", "SQL console"), ("/database/search", "Semantic search"), ("/database/graph", "Graph")))
    return ('<section class="card"><h2>Postgres layer not configured</h2>'
            '<p>The database pages read the Postgres layer (schema <code>og</code>: catalog sources, documents '
            'and passages with vectors, technology cards, the register and the knowledge graph) over a '
            'read-only connection. To set it up:</p>'
            f'<ol>{"".join(f"<li>{s}</li>" for s in steps)}</ol>'
            '<p class="muted">See docs/POSTGRES.md. The DSN must be the read-only role\'s, never the owner DSN.</p>'
            f'<p class="muted">{links}</p></section>')


# Set per request when a configured Postgres read failed and the SQLite fallback answered
# instead (R5); _page renders the degradation notice and clears it.
_db_degraded = contextvars.ContextVar("oglib_db_degraded", default=False)


# The index rail: the library grouped the way an engineer looks for things — the technology,
# who supplies it, the evidence behind it, where it runs, and the raw database.
RAIL_GROUPS = (
    ("Technologies", (("Technology cards", "/technologies"), ("Compare", "/compare"), ("Register", "/register"),
                      ("Gaps", "/gaps"))),
    ("Supply chain", (("Vendors", "/vendors"), ("Equipment", "/equipment"), ("Products", "/products"),
                      ("Materials", "/materials"))),
    ("Evidence", (("Sources", "/sources"), ("Documents", "/documents"), ("Standards", "/standards"),
                  ("Drawings", "/drawings"), ("Glossary", "/glossary"))),
    ("Deployment", (("Projects", "/projects"),)),
    ("Database", DATABASE_TABS),
)
# The estate-wide theme choice: cookie hilir.theme on .hilir.app ("light" | "dark", absent = auto),
# shared with www.hilir.app and access.hilir.app. Applied before first paint; the selector writes it.
THEME_HEAD = ('<script>(function(){try{var m=document.cookie.match(/(?:^|;\\s*)hilir\\.theme=(light|dark)/);'
              'if(m)document.documentElement.setAttribute("data-theme",m[1]);}catch(e){}})();</script>')
THEME_SELECT = ('<div class="theme" role="group" aria-label="Colour theme">'
                '<button type="button" data-theme-set="auto" aria-pressed="false" title="System theme">'
                '<svg width="13" height="13" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="2" y="2.5" width="12" height="8.5" rx="1.5"/><path d="M5.5 13.5h5M8 11v2.5"/></svg>'
                '<span>Auto</span></button>'
                '<button type="button" data-theme-set="light" aria-pressed="false" title="Light theme">'
                '<svg width="13" height="13" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" aria-hidden="true"><circle cx="8" cy="8" r="3"/><path d="M8 1.5v1.5M8 13v1.5M1.5 8H3M13 8h1.5M3.4 3.4l1.1 1.1M11.5 11.5l1.1 1.1M12.6 3.4l-1.1 1.1M4.5 11.5l-1.1 1.1"/></svg>'
                '<span>Light</span></button>'
                '<button type="button" data-theme-set="dark" aria-pressed="false" title="Dark theme">'
                '<svg width="13" height="13" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M13.2 10.1A5.5 5.5 0 0 1 5.9 2.8a5.5 5.5 0 1 0 7.3 7.3Z"/></svg>'
                '<span>Dark</span></button></div>')
THEME_JS = """
(function () {
  var root = document.documentElement;
  var domain = /(^|\\.)hilir\\.app$/.test(location.hostname) ? "; domain=.hilir.app" : "";
  var secure = location.protocol === "https:" ? "; secure" : "";
  function mark() {
    var cur = root.getAttribute("data-theme") || "auto";
    document.querySelectorAll("[data-theme-set]").forEach(function (b) {
      b.setAttribute("aria-pressed", String(b.getAttribute("data-theme-set") === cur));
    });
  }
  document.querySelectorAll("[data-theme-set]").forEach(function (b) {
    b.addEventListener("click", function () {
      var v = b.getAttribute("data-theme-set");
      if (v === "light" || v === "dark") {
        document.cookie = "hilir.theme=" + v + "; path=/; max-age=31536000; samesite=lax" + secure + domain;
        root.setAttribute("data-theme", v);
      } else {
        document.cookie = "hilir.theme=; path=/; max-age=0; samesite=lax" + secure + domain;
        root.removeAttribute("data-theme");
      }
      mark();
    });
  });
  mark();
})();
"""
BRAND_MARK = ('<span class="mark"><svg width="15" height="15" viewBox="0 0 32 32" fill="none" aria-hidden="true">'
              '<path d="M9 22V10" stroke="#fff" stroke-width="3" stroke-linecap="round"/>'
              '<path d="M9 16h8a4 4 0 0 0 0-8h-2" stroke="#2dd4bf" stroke-width="3" stroke-linecap="round"/></svg></span>')


def _rail(current: str, admin_nav: bool) -> str:
    groups = list(RAIL_GROUPS)
    groups.append(("Account", (("Account", "/account"),) + ((("Admin", "/admin"),) if admin_nav else ())
                   + (("Sign out", "/logout"),)))
    out = []
    for title, links in groups:
        out.append(f"<h4>{esc(title)}</h4>")
        out += [f'<a href="{href}"{" class=\"on\" aria-current=\"page\"" if href == current else ""}'
                f'{" class=\"s-only\"" if href == "/logout" else ""}>{esc(label)}</a>' for label, href in links]
    out.append(f'<div class="s-only">{THEME_SELECT}</div>')  # phones: the top-bar selector is in the menu
    return "".join(out)


def _page(title, body, *, q="", active="", subnav=None, subactive="", admin_nav=False, search=True) -> HTMLResponse:
    """The shell every page renders in: a top bar (brand, one search, account), the index rail
    (a <details> menu below 960px — no JS), and the sheet. `active` names the page's place in
    the rail; `subnav`/`subactive` add a tab row (the database pages)."""
    current = subactive or active
    rail = _rail(current, admin_nav)
    tabs = ""
    if subnav:
        tabs = '<nav class="tabs" aria-label="Section">' + "".join(
            f'<a href="{href}"{" class=\"on\"" if href == current else ""}>{esc(label)}</a>'
            for label, href in subnav) + "</nav>"
    notice = ""
    if _db_degraded.get():
        _db_degraded.set(False)
        notice = ('<section class="card error"><p><b>The live database is unreachable right now — '
                  'this page is showing the built-in fallback index, which may be stale.</b> '
                  'Please try again in a few minutes.</p></section>')
    search_form = (f'<form action="/search" method="get" role="search"><input type="search" name="q" value="{esc(q)}" '
                   'placeholder="Search the library" aria-label="Search the library"><button type="submit">Search</button></form>'
                   if search else "")
    account_on = " on" if current in ("/account", "/admin") else ""
    return HTMLResponse(f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} — HILIR Technology Library</title>
{THEME_HEAD}
<style>{CSS}</style>
</head>
<body>
<header class="top"><div class="in">
<a class="brand" href="/">{BRAND_MARK}<span>hilir <span class="brandsub">Technology Library</span></span></a>
<details class="menu"><summary>Menu</summary><nav class="rail" aria-label="Library index">{rail}</nav></details>
{search_form}
<span class="acct">{THEME_SELECT}<a class="plain hide-s{account_on}" href="/account">Account</a><a class="ghost" href="/logout">Sign out</a></span>
</div></header>
<div class="shell">
<nav class="rail" aria-label="Library index">{rail}</nav>
<main class="container">
{notice}
{tabs}
{body}
<footer>Every result carries its licence — cite the url. A human decides what is published outside the library.<span class="sp"></span>
<a class="fchip" href="{API_PUBLIC_BASE}/api/openapi.json">REST API</a> <a class="fchip" href="{API_PUBLIC_BASE}/mcp">MCP</a></footer>
</main>
</div>
<script>{THEME_JS}</script>
<script>
// external references (vendor sites, document sources, citations) open in a new tab;
// internal links and the API/MCP footer links stay in this one
var HERE = location.hostname;
document.querySelectorAll('a[href^="http"]').forEach(function (a) {{
  if (a.hostname !== HERE) {{ a.target = "_blank"; a.rel = "noopener"; }}
}});
</script>
</body>
</html>""", headers={"cache-control": "no-store"})
    # Auth-dependent page: never cached — a stale copy renders the signed-out
    # chrome (and dead controls) even when the session is valid (2026-11-05).


def _not_found(message="Nothing is served at this address.") -> HTMLResponse:
    resp = _page("Not found", f'<section class="card"><h1>Not found</h1><p class="muted">{esc(message)}</p></section>')
    resp.status_code = 404
    return resp


def _db_first(live, sqlite):
    """Decision #34 Phase 1: every page reads Postgres (the live data layer) first and falls back
    to the baked SQLite index automatically — the UI works in a database-less checkout and
    degrades cleanly when the database is unreachable (R5: the page then carries a notice, see
    _page)."""
    if pg.configured():
        try:
            return live()
        except (pg.NotConfigured, pg.DatabaseError):
            _db_degraded.set(True)
    return sqlite()


def _query_vector(tools, query):
    """Query embedding for the Postgres search: the server module's helper (local fastembed — the
    container warms the model cache — then the direct fallbacks for checkouts without it). None
    keeps the search keyword-only."""
    helper = getattr(tools, "_query_vector", None)
    if helper is not None:
        try:
            return helper(query)
        except Exception:
            return None
    embedder = getattr(tools, "_embedder", None)
    if embedder:
        return list(embedder([query])[0])
    try:
        import embed_client
        return embed_client.query_vector(query, tools.db())
    except Exception:
        return None


def _run_search(tools, query, kind, sector, discipline=None, region=None):
    """Search over Postgres hybrid_search first (decision #34 Phase 1), the SQLite index as fallback.
    Returns (results, semantic_badge) — the badge is honest about whether fusion was possible."""
    if pg.configured():
        try:
            qvec = _query_vector(tools, query)
            return (pg.search_library(query, kind or "all", sector or None, 30, qvec,
                                      discipline or None, region or None),
                    pg.search_vector_count() > 0 and qvec is not None)
        except (pg.NotConfigured, pg.DatabaseError):
            pass
    results = tools.search(query, kind or "all", sector or None, discipline or None, region or None, None, 30)
    try:
        n_vectors = tools.db().execute("SELECT count(*) FROM vectors").fetchone()[0]
    except Exception:
        n_vectors = 0
    try:
        import embed_client
        qvec_ok = bool(getattr(tools, "_embedder", None)) or embed_client.query_vector(query, tools.db()) is not None
    except Exception:
        qvec_ok = bool(getattr(tools, "_embedder", None))
    return results, n_vectors > 0 and qvec_ok


def _bad_request(message) -> HTMLResponse:
    resp = _page("Bad request", f'<section class="card"><h1>Bad request</h1><p class="muted">{esc(message)}</p></section>')
    resp.status_code = 400
    return resp


SECTOR_OPTIONS = [("", "any sector")] + [(c, c) for c in SECTOR_SELECT]
DISCIPLINE_OPTIONS = [("", "any discipline")] + [(c, c) for c in DISCIPLINE_SELECT]
REGION_OPTIONS = [("", "any region")] + [(c, c) for c in REGION_SELECT]
# The register and source filters accept either axis ("code" is a sector or a discipline tag).
CODE_OPTIONS = [("", "any sector or discipline")] + [(c, c) for c in SECTOR_SELECT + DISCIPLINE_SELECT]
MATURITY_OPTIONS = [("", "any maturity")] + [(m, m) for m in MATURITIES]
KIND_OPTIONS = [("all", "all"), ("source", "source"), ("chunk", "chunk"), ("technology", "technology"),
                ("vendor", "vendor"), ("equipment", "equipment"), ("project", "project"),
                ("product", "product"), ("drawing", "drawing"), ("material", "material")]
REUSE_OPTIONS = [("", "any reuse level")] + [(r, r) for r in REUSE_LEVELS]
FIELD_OPTIONS = [("", "any field")] + [(f, f) for f in GAP_FIELDS]
CARD_STATE_OPTIONS = [("", "any card state"), ("no", "no card"), ("yes", "with card")]
DOCS_OPTIONS = [("", "any coverage"), ("none", "no documents"), ("some", "with documents")]


def routes(tools) -> list:
    """tools: the server module, whose MCP tool functions apply the hosted server's licence filtering;
    tools.db() and tools._embedder back the database pages."""

    async def home(request: Request):
        stats = _db_first(pg.library_stats, lambda: tools.library_stats())

        def count(key):
            v = stats.get(key)
            return v if isinstance(v, int) and not isinstance(v, bool) else None

        def fmt(v):
            return f"{v:,}" if isinstance(v, int) else "—"

        by_code, by_maturity = _card_counts()
        total = sum(by_code.values()) or count("technologies") or 0
        labels = library.taxonomy_labels()
        top = max(by_code.values()) if by_code else 1

        def code_rows(codes):
            rows = []
            for code in codes:
                n = by_code.get(code, 0)
                rows.append(f'<tr><td><a href="/technologies?sector={code}"><span class="dot" style="background:'
                            f'{SECTOR_COLORS.get(code, COLOR_FALLBACK)}"></span> {esc(labels.get(code, code))}</a></td>'
                            f'<td class="code">{esc(code)}</td><td class="n">{n}</td>'
                            f'<td class="barcell"><span class="bar" style="width:{max(2, round(100 * n / top))}%"></span></td></tr>')
            return "".join(rows)

        maturity_rows = "".join(
            f'<tr><td><a href="/technologies?maturity={m}">{_maturity_badge(m)}</a></td>'
            f'<td class="n">{by_maturity.get(m, 0)}</td>'
            f'<td class="barcell"><span class="bar" style="width:{max(2, round(100 * by_maturity.get(m, 0) / max(1, total)))}%"></span></td></tr>'
            for m in MATURITIES)
        holdings = [("Sources", "sources", "/sources"), ("Documents", "documents", "/documents"),
                    ("Passages", "chunks", ""), ("Vendors", "vendors", "/vendors"),
                    ("Equipment classes", "equipment", "/equipment"), ("Products", "products", "/products"),
                    ("Drawings", "drawings", "/drawings"), ("Materials", "materials", "/materials")]
        holding_rows = "".join(
            f'<tr><td>{f"<a href={chr(34)}{href}{chr(34)}>{label}</a>" if href else label}</td>'
            f'<td class="n">{fmt(count(key))}</td></tr>' for label, key, href in holdings if count(key) is not None)
        note = ""
        if stats.get("backend") == "sqlite-fallback":
            note = ('<p class="note">Counts come from the built index — the live database is not connected, '
                    'so they can lag the catalogue.</p>')
        lead = (f'<b>{fmt(total)}</b> technology cards for oil, gas and energy, with <b>{fmt(count("vendors"))}</b> vendors, '
                f'<b>{fmt(count("equipment"))}</b> equipment classes and <b>{fmt(count("sources"))}</b> sources. '
                'Every figure carries its basis and its source.')
        body = (
            '<section class="home-head"><h1>Technology Library</h1>'
            f'<p class="lead">{lead}</p>'
            '<form class="bigsearch" action="/search" method="get" role="search">'
            '<input type="search" name="q" placeholder="Search technologies, vendors, sources and passages" '
            'aria-label="Search the library" autofocus><button type="submit">Search</button></form></section>'
            '<div class="home-grid">'
            f'<section class="panel"><h2>Sectors <span class="n">{fmt(total)} cards</span></h2>'
            f'<table class="idx"><tbody>{code_rows(SECTOR_SELECT)}'
            '<tr class="subhead"><td colspan="4"><span class="lbl">Disciplines</span></td></tr>'
            f'{code_rows(DISCIPLINE_SELECT)}</tbody></table></section>'
            '<div>'
            f'<section class="panel"><h2>Maturity</h2><table class="idx"><tbody>{maturity_rows}</tbody></table></section>'
            f'<section class="panel"><h2>Holdings</h2><table class="idx"><tbody>{holding_rows}</tbody></table>{note}</section>'
            '</div></div>')
        return _page("Oil, gas and energy technologies", body, search=False)

    async def search(request: Request):
        qp = request.query_params
        query, kind, sector = str(qp.get("q") or ""), str(qp.get("kind") or ""), str(qp.get("sector") or "")
        discipline, region = str(qp.get("discipline") or ""), str(qp.get("region") or "")
        body = ['<form class="toolbar" method="get" action="/search" role="search">'
                f'<input type="search" name="q" value="{esc(query)}" placeholder="Search technologies, vendors, sources and passages" '
                'aria-label="Search the library">'
                + _select("kind", KIND_OPTIONS, kind or "all") + _select("sector", SECTOR_OPTIONS, sector)
                + _select("discipline", DISCIPLINE_OPTIONS, discipline) + _select("region", REGION_OPTIONS, region)
                + '<button type="submit">Search</button></form>']
        if query.strip():
            results, semantic = _run_search(tools, query, kind, sector, discipline, region)
            groups = []
            for title, want, cols in (("Technologies", "technology", ("Technology", "Maturity", "")),
                                      ("Vendors", "vendor", ("Vendor", "Country", "Role")),
                                      ("Equipment", "equipment", ("Equipment", "Type", "")),
                                      ("Projects", "project", ("Project", "Status", "Country")),
                                      ("Products", "product", ("Product", "Manufacturer", "Type")),
                                      ("Drawings", "drawing", ("Drawing", "Type", "Publisher")),
                                      ("Materials", "material", ("Material", "Category", "")),
                                      ("Sources", "source", ("Source", "Licence", "Reuse")),
                                      ("Passages", "chunk", None)):
                hits = [r for r in results if r.get("kind") == want]
                if not hits:
                    continue
                if cols is None:
                    inner = _passages(hits)
                else:
                    head = "".join(f"<th>{c}</th>" for c in cols)
                    inner = (f'<div class="scroll"><table class="reg"><thead><tr>{head}</tr></thead>'
                             f'<tbody>{_result_rows(want, hits)}</tbody></table></div>')
                groups.append((want, title, len(hits), inner))
            mode = ('<span class="pill info">keywords and meaning</span>' if semantic
                    else '<span class="pill">keywords only</span>')
            jump = "".join(f'<a href="#r-{w}">{esc(t)} {n}</a>' for w, t, n, _ in groups)
            total = sum(n for _, _, n, _ in groups)
            body.append(f'<div class="resulthead"><span><b>{total} results</b> for “{esc(query)}”</span> {mode}'
                        f'{f"<nav aria-label={chr(34)}Result groups{chr(34)}>{jump}</nav>" if len(groups) > 1 else ""}</div>')
            if groups:
                body += [f'<section class="rgroup" id="r-{w}"><h2>{esc(t)} <span class="count">{n}</span></h2>{inner}</section>'
                         for w, t, n, inner in groups]
            else:
                body.append('<p class="muted">No results. Try fewer or different words, or clear a filter.</p>')
        return _page("Search", "".join(body), q=query)

    async def technologies(request: Request):
        qp = request.query_params
        sector, maturity, query = str(qp.get("sector") or ""), str(qp.get("maturity") or ""), str(qp.get("q") or "")
        items = _db_first(
            lambda: technology_records.compare(pg.tech_cards(), sector or None, maturity or None, None),
            lambda: tools.compare_technologies(sector or None, maturity or None, None))
        if query:
            needle = query.lower()
            items = [i for i in items if needle in f"{i.get('name', '')} {i.get('category', '')}".lower()]
        rows = "".join(
            "<tr>" + _reg_name(f'/technologies/{esc(i.get("id"))}', i.get("name"), i.get("category") or "")
            + (f"<td>{_sector_badge(sector)}</td>" if sector else "")
            + f"<td>{_maturity_badge(i.get('maturity'))}</td><td class=\"num\">{esc(i.get('trl') or '—')}</td>"
            f"<td class=\"muted\">{esc(_trunc(i.get('largest_reference'), 90) or '—')}</td></tr>"
            for i in items)
        head = "<th>Technology</th>" + ("<th>Sector</th>" if sector else "") + "<th>Maturity</th><th>TRL</th><th>Largest reference</th>"
        labels = library.taxonomy_labels()
        lead = (f"{len(items)} cards" + (f" in {esc(labels.get(sector, sector))}" if sector else "")
                + (f", {esc(maturity)}" if maturity else "") + ". Each opens as a datasheet with its process, figures and sources.")
        body = (_pg_head("Technology cards", lead)
                + _toolbar("/technologies", _select("sector", SECTOR_OPTIONS, sector) + _select("maturity", MATURITY_OPTIONS, maturity)
                           + f'<input type="search" name="q" value="{esc(query)}" placeholder="Name or category" aria-label="Name or category">')
                + f'<div class="scroll"><table class="reg"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>')
        return _page("Technologies", body, active="/technologies")

    async def technology(request: Request):
        card = _db_first(lambda: pg.tech_card(request.path_params["technology_id"]),
                           lambda: tools.get_technology(request.path_params["technology_id"]))
        if not card:
            return _not_found("No technology card with that id.")
        card.setdefault("licence", library.TECHNOLOGY_LICENCE)  # the Postgres card jsonb is raw
        return _page(str(card.get("name") or card.get("id")), _technology_datasheet(card), active="/technologies")

    async def compare(request: Request):
        qp = request.query_params
        ids = [str(v).strip() for v in qp.getlist("ids") if str(v).strip()]
        flat: list[str] = []
        for chunk in ids:
            flat += [p.strip() for p in chunk.split(",") if p.strip()]
        flat = flat[:4]
        q = str(qp.get("q") or "").strip()
        items = _db_first(
            lambda: pg.tech_cards(),
            lambda: tools.compare_technologies(None, None, None))
        by_id = {i.get("id"): i for i in items}
        selected = [by_id[i] for i in flat if i in by_id]

        # Candidate list: q narrows server-side (name, sector, category, applications), first 100.
        needle = q.lower()
        if needle:
            items = [c for c in items if needle in str(c.get("name", "")).lower()
                     or needle in str(c.get("sector", "")).lower()
                     or needle in str(c.get("category", "")).lower()
                     or any(needle in str(a).lower() for a in (c.get("applications") or []))]
        items = sorted(items, key=lambda c: str(c.get("name")).lower())[:100]

        def _href(next_ids):
            href = f"/compare?ids={','.join(next_ids)}"
            if q:
                href += f"&q={urllib.parse.quote(q)}"
            return href

        slots = []
        for i in range(4):
            card = selected[i] if i < len(selected) else None
            rest = [v for j, v in enumerate(flat) if j != i]
            if card:
                slots.append(
                    '<div class="slot"><span class="slotno" aria-hidden="true">%d</span>'
                    '<span class="slotbody"><a href="/technologies/%s">%s</a>%s'
                    '<a class="slotrm" href="%s">remove</a></span></div>'
                    % (i + 1, esc(str(card.get("id"))), esc(card.get("name")),
                       ('<span class="slotsub">%s</span>' % esc(card.get("sector"))) if card.get("sector") else "",
                       esc(_href(rest))))
            else:
                slots.append('<div class="slot"><span class="slotno" aria-hidden="true">%d</span>'
                             '<span class="slotempty">empty — find a technology below</span></div>' % (i + 1))

        results = []
        for c in items:
            in_tray = c.get("id") in flat
            next_ids = flat + [c.get("id")]
            if in_tray:
                ctl = '<span class="pill">in comparison</span>'
            elif len(flat) < 4:
                ctl = '<a class="btn-add" href="%s">Add</a>' % esc(_href(next_ids))
            else:
                ctl = '<span class="muted small">full</span>'
            results.append('<div class="arow"><span class="grow"><a href="/technologies/%s">%s</a>%s</span>%s</div>'
                           % (esc(str(c.get("id"))), esc(c.get("name")),
                              ('<span class="slotsub">%s</span>' % esc(c.get("sector"))) if c.get("sector") else "",
                              ctl))

        body = [_pg_head("Compare technologies", "Up to four cards side by side: maturity, TRL, equipment, suppliers "
                                                  "and figures."), '<section class="card"><div class="slots">%s</div>' % "".join(slots)]
        # the comparison the reader asked for comes first; the candidate list to add more follows it
        if len(selected) >= 2:
            body.append(_section("Side by side", _compare_table(selected)))
        body.append('<form class="filters" method="get" action="/compare">'
                    '<input type="search" name="q" value="%s" placeholder="Name, sector, application" '
                    'style="min-width:18rem">%s <button type="submit">Find</button></form>'
                    % (esc(q), ('<input type="hidden" name="ids" value="%s">' % esc(",".join(flat))) if flat else ""))
        if results:
            body.append('<section class="card"><div class="arows">%s</div></section>' % "".join(results))
            body.append('<p class="muted small">Showing at most the first 100 matches — use Find to narrow. '
                        'Deep link: <code>/compare?ids=a,b,c</code>.</p>')
        elif not q:
            body.append('<p class="muted">Pick two to four technology cards to compare.</p>')
        else:
            body.append('<p class="muted">No technology matches “%s”.</p>' % esc(q))
        if len(selected) < 2 and flat and not q:
            body.append(_section("", '<p class="muted">Select at least two technologies to compare.</p>'))
        return _page("Compare technologies", "".join(body), active="/compare")

    async def api_reference(request: Request):
        import api as api_module
        spec = api_module.openapi_spec(str(request.base_url).rstrip("/"))
        rows = []
        for path, methods in sorted(spec.get("paths", {}).items()):
            for method, op in methods.items():
                if method in ("get", "post", "put", "patch", "delete"):
                    summary = op.get("summary") or (op.get("description") or "").split(".")[0]
                    rows.append(f'<tr><td><span class="pill">{method.upper()}</span></td>'
                                f'<td class="name" style="width:auto"><code>{esc(path)}</code></td><td>{esc(summary)}</td></tr>')
        lead = ('Machine access is at <code>techlib-api.hilir.app</code> (MCP + REST) behind hilir Access; the schema '
                'itself is public at <a href="https://techlib-api.hilir.app/api/openapi.json">/api/openapi.json</a>. '
                f'{len(rows)} endpoints, generated from that schema.')
        body = (_pg_head("API reference", lead)
                + '<div class="scroll"><table class="reg"><thead><tr><th>Method</th><th>Path</th><th>Purpose</th></tr></thead>'
                f'<tbody>{"".join(rows)}</tbody></table></div>')
        return _page("API reference", body, active="/database", subnav=DATABASE_TABS, subactive="/database/api")

    async def export_csv(request: Request):
        import csv as _csv
        import io as _io
        kind = str(request.query_params.get("kind") or "technologies")
        def _row(cells):
            return cells
        if kind == "technologies":
            items = _db_first(lambda: pg.tech_cards(), lambda: tools.compare_technologies(None, None, None))
            head = ["id", "name", "sector", "category", "maturity", "trl", "applications", "suppliers",
                    "performance_figures", "cost_figures", "reference_plants"]
            rows = [_row([c.get("id"), c.get("name"), c.get("sector"), c.get("category"), c.get("maturity"),
                          c.get("trl") or "", "; ".join(c.get("applications") or []),
                          "; ".join(s.get("name") for s in c.get("suppliers") or [] if isinstance(s, dict)),
                          len(c.get("performance") or []), len(c.get("costs") or []),
                          len(c.get("reference_plants") or [])]) for c in items]
        elif kind == "vendors":
            items = _db_first(lambda: pg.vendor_rows(None, None, None),
                                lambda: tools.list_vendors(None, None, None))
            head = ["id", "name", "country", "roles", "categories", "technologies"]
            rows = [_row([v.get("id"), v.get("name"), v.get("country"),
                          "; ".join(v.get("roles") or []), "; ".join(v.get("categories") or []),
                          "; ".join(v.get("technologies") or [])]) for v in items]
        elif kind == "sources":
            items = _db_first(lambda: pg.source_rows(None, None, None, None),
                                lambda: tools.list_by_tag(None, None, None, None))
            head = ["id", "name", "source_type", "sectors", "disciplines", "access", "licence",
                    "reuse_level", "quality_tier", "url"]
            rows = [_row([s.get("id"), s.get("name"), s.get("source_type"),
                          "; ".join(s.get("sectors") or []), "; ".join(s.get("disciplines") or []),
                          s.get("access"), s.get("licence"), s.get("reuse_level"),
                          s.get("quality_tier"), s.get("url")]) for s in items]
        elif kind == "equipment":
            items = _db_first(lambda: pg.equipment_rows(None, None),
                                lambda: tools.list_equipment(None, None))
            head = ["id", "name", "equipment_type", "applications", "vendors"]
            rows = [_row([e.get("id"), e.get("name"), e.get("equipment_type"),
                          "; ".join(e.get("applications") or []),
                          "; ".join(v.get("vendor") if isinstance(v, dict) else str(v) for v in e.get("vendors") or [])])
                    for e in items]
        else:
            return _bad_request("Unknown export kind. Use technologies, vendors, sources or equipment.")
        buf = _io.StringIO()
        writer = _csv.writer(buf)
        writer.writerow(head)
        writer.writerows(rows)
        return Response(buf.getvalue(), media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="techlib-{kind}.csv"'})

    async def glossary(request: Request):
        query = str(request.query_params.get("q") or "").strip().lower()
        path = pathlib.Path(library.ROOT) / "catalog" / "glossary.jsonl"
        entries = []
        if path.exists():
            entries = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        if query:
            entries = [e for e in entries if query in str(e.get("term", "")).lower()
                       or query in str(e.get("expansion", "")).lower()]
        card_names = _db_first(pg.card_names, lambda: {})
        rows = "".join(
            f'<tr><td class="name">{esc(e.get("term"))}</td><td>{esc(e.get("expansion"))}'
            + (f'<span class="sub">{esc(e.get("note"))}</span>' if e.get("note") else "")
            + "</td><td>" + " ".join(
                f'<a class="pill" href="/technologies/{esc(r)}">{esc((card_names.get(r) or r)[:44])}</a>'
                for r in e.get("related") or [])
            + "</td></tr>" for e in entries)
        body = (_pg_head("Glossary", f"{len(entries)} terms — acronyms and terms of art, linked to the cards that use them.")
                + _toolbar("/glossary", f'<input type="search" name="q" value="{esc(query)}" placeholder="Term or expansion" aria-label="Term or expansion">')
                + '<div class="scroll"><table class="reg"><thead><tr><th>Term</th><th>Expansion</th><th>Related cards</th></tr></thead>'
                + f'<tbody>{rows}</tbody></table></div>')
        return _page("Glossary", body, active="/glossary")

    async def standards_page(request: Request):
        query = str(request.query_params.get("q") or "").strip().lower()
        org = str(request.query_params.get("org") or "").strip()
        path = pathlib.Path(library.ROOT) / "catalog" / "standards.jsonl"
        entries = []
        if path.exists():
            entries = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        orgs = sorted({e.get("org", "") for e in entries})
        if org:
            entries = [e for e in entries if e.get("org") == org]
        if query:
            entries = [e for e in entries if query in str(e.get("designation", "")).lower()
                       or query in str(e.get("title", "")).lower()
                       or query in str(e.get("scope", "")).lower()]
        card_names = _db_first(pg.card_names, lambda: {})

        def related_links(e):
            out = []
            for r in e.get("related") or []:
                if r.startswith("equipment:"):
                    rid = r.split(":", 1)[1]
                    out.append(f'<a class="pill" href="/equipment?id={esc(rid)}">{esc(rid)}</a>')
                else:
                    out.append(f'<a class="pill" href="/technologies/{esc(r)}">{esc((card_names.get(r) or r)[:44])}</a>')
            return " ".join(out)
        org_opts = [("", "any org")] + [(o, o) for o in orgs]
        rows = "".join(
            f'<tr><td class="name" style="width:auto;white-space:nowrap">{esc(e.get("designation"))}</td>'
            f'<td>{esc(e.get("title"))}<span class="sub">{esc(e.get("scope", ""))}</span></td>'
            f'<td class="muted">{esc(e.get("org"))}</td><td>{related_links(e)}</td></tr>' for e in entries)
        body = (_pg_head("Standards", f"{len(entries)} standards — linked to the equipment classes and technology cards "
                                      "that reference them.")
                + _toolbar("/standards", f'<input type="search" name="q" value="{esc(query)}" placeholder="Designation, title or scope" aria-label="Designation, title or scope">'
                           + _select("org", org_opts, org))
                + '<div class="scroll"><table class="reg"><thead><tr><th>Designation</th><th>Title and scope</th><th>Org</th>'
                + f'<th>Related</th></tr></thead><tbody>{rows}</tbody></table></div>')
        return _page("Standards registry", body, active="/standards")

    async def vendors_page(request: Request):
        qp = request.query_params
        sector, role, query = str(qp.get("sector") or ""), str(qp.get("role") or ""), str(qp.get("q") or "")
        items = _db_first(
            lambda: pg.vendor_rows(role or None, sector or None, query or None),
            lambda: tools.list_vendors(role or None, sector or None, query or None))
        vid = str(qp.get("id") or "")
        if vid:
            items = [v for v in items if v.get("id") == vid]
        # linked technology names come from the data layer, so both sources agree on this page
        card_names = _db_first(pg.card_names,
                                 lambda: {t.get("id"): t.get("name") for t in tools.compare_technologies()})
        body_rows = []
        for v in items:
            techs = v.get("technologies", []) or []
            supplies = _links([(f"/technologies/{esc(t)}", card_names.get(t, t)) for t in techs[:3]], "—")
            if len(techs) > 3:
                supplies += f' <span class="muted">+{len(techs) - 3}</span>'
            links = []
            if v.get("url"):
                links.append(f'<a href="{esc(v["url"])}">Website</a>')
            links.append(f'<a href="/database/graph?node=vendor:{esc(v["id"])}&amp;depth=1">Graph</a>')
            body_rows.append("<tr>" + _reg_name("", v["name"], _trunc("; ".join(v.get("products", []) or []), 110))
                             + f'<td class="muted">{esc(v.get("country") or "—")}</td>'
                             f'<td>{_pill(", ".join(v.get("roles", []) or []))}</td>'
                             f"<td>{supplies}</td><td class=\"small\">{' · '.join(links)}</td></tr>")
        body = (_pg_head("Vendors", f"{len(items)} vendor records. Curated one-per-vendor directory citing its pages; "
                                    "Graph opens the record in the network view.")
                + _toolbar("/vendors", _select("sector", SECTOR_OPTIONS, sector)
                           + _select("role", [("", "any role")] + [(r, r) for r in
                                     ("oem", "licensor", "packager", "epc", "developer", "operator", "rental", "service",
                                      "supplier", "integrator")], role)
                           + f'<input type="search" name="q" value="{esc(query)}" placeholder="Name, product, description" aria-label="Name, product, description">')
                + '<div class="scroll"><table class="reg"><thead><tr><th>Vendor</th><th>Country</th><th>Roles</th><th>Supplies</th>'
                + f'<th></th></tr></thead><tbody>{"".join(body_rows)}</tbody></table></div>')
        queue, notes = _db_first(pg.coverage_queue, _coverage_queue)
        if queue:
            blocks = "".join(f"<li><b>{esc(code)}</b> ({len(names)}): {esc('; '.join(names))}</li>"
                             for code, names in queue)
            body += (_section("Coverage queue: supplier names on cards not yet in the directory",
                              f'<ul class="small">{blocks}</ul><p class="muted small">Adding a record for one of '
                              'them is the next batch of the directory (see catalog/index/vendors.md).</p>'))
        else:
            body += (_section("Coverage queue: supplier names on cards not yet in the directory",
                              '<p class="muted small">Empty — every named supplier on the cards is in the '
                              'directory.</p>'))
        if notes:
            nblocks = "".join(f"<li><b>{esc(code)}</b> ({len(names)}): {esc('; '.join(names))}</li>"
                              for code, names in notes)
            body += (_section("Card notes: generic supplier descriptions (not nameable vendors)",
                              f'<ul class="small">{nblocks}</ul><p class="muted small">These cards describe their '
                              'suppliers generically; the strings are not company names.</p>'))
        return _page("Vendors", body, active="/vendors")

    async def equipment_page(request: Request):
        qp = request.query_params
        etype, query = str(qp.get("type") or ""), str(qp.get("q") or "")
        eid = str(qp.get("id") or "")
        card_names = _db_first(pg.card_names,
                                 lambda: {t.get("id"): t.get("name") for t in tools.compare_technologies()})
        if eid:
            rec = _db_first(lambda: pg.equipment_row(eid),
                              lambda: next((r for r in equipment_records.load_equipment() if r["id"] == eid), None))
            if not rec:
                return _not_found("No equipment class with that id.")
            vendor_names = _db_first(pg.vendor_names, lambda: {v.get("id"): v.get("name") for v in tools.list_vendors()})
            models = "".join(
                f'<tr><td>{esc(vendor_names.get(m.get("vendor"), m.get("vendor")))}</td><td>{esc(m.get("line") or "—")}</td>'
                f'<td class="muted">{esc(m.get("range") or m.get("note") or "—")}</td></tr>'
                for m in rec.get("vendor_models", []) or [])
            techs = rec.get("technologies", []) or []
            desc = f'<p class="principle">{esc(rec.get("description") or "")}</p>' if rec.get("description") else ""
            if rec.get("applications"):
                desc += '<ul class="plain">' + "".join(f"<li>{esc(a)}</li>" for a in rec["applications"]) + "</ul>"
            body = _datasheet(
                f"Equipment datasheet · {rec['id']}", rec.get("name") or rec["id"],
                chips=_pill(rec.get("equipment_type")) + " " + " ".join(_sector_badge(c) for c in rec.get("sector_codes") or []),
                meta=(("Type", esc(rec.get("equipment_type") or "—")), ("Specifications", str(len(rec.get("specifications") or []))),
                      ("Vendor lines", str(len(rec.get("vendor_models") or []))), ("Technology cards", str(len(techs))),
                      ("Last reviewed", esc(rec.get("last_reviewed") or "—")), ("Holds", str(len(rec.get("gaps") or [])))),
                notes=(f'Also known as {esc(", ".join(rec.get("aliases") or []))}' if rec.get("aliases") else "",),
                actions='<a class="ghost" href="/equipment">All equipment classes</a>',
                sections=(("about", "Description", desc),
                          ("specs", "Specifications", _spec_schedule(rec.get("specifications"))),
                          ("models", "Vendor model lines", models and ('<div class="scroll"><table><thead><tr><th>Vendor</th>'
                                                                       f'<th>Line</th><th>Range or note</th></tr></thead><tbody>{models}</tbody></table></div>')),
                          ("cards", "Technology cards using it", techs and ('<ul class="plain">' + "".join(
                              f'<li><a href="/technologies/{esc(t)}">{esc(card_names.get(t, t))}</a></li>' for t in techs) + "</ul>")),
                          ("holds", "Holds", _holds(rec.get("gaps"))),
                          ("sources", "Sources", _record_sources(rec.get("sources")))))
            return _page(str(rec.get("name") or eid), body, active="/equipment")
        items = _db_first(
            lambda: pg.equipment_rows(etype or None, query or None),
            lambda: tools.list_equipment(etype or None, query or None))
        types = sorted({e.get("equipment_type") or "" for e in items} | ({etype} if etype else set()))
        rows = "".join(
            "<tr>" + _reg_name(f"/equipment?id={urllib.parse.quote(e['id'], safe='')}", e.get("name") or e["id"],
                               ", ".join((e.get("aliases") or [])[:2]))
            + f'<td class="muted">{esc(e.get("equipment_type") or "—")}</td>'
            + _count_cell(e.get("spec_metrics")) + _count_cell(e.get("vendors"))
            + _count_cell(e.get("technologies")) + _count_cell(e.get("gaps")) + "</tr>"
            for e in items)
        body = (_pg_head("Equipment", f"{len(items)} equipment classes — each with its specifications (value, basis, "
                                      "source), the vendor lines that supply it and the cards that use it.")
                + _toolbar("/equipment", _select("type", [("", "any equipment type")] + [(t, t) for t in types if t], etype)
                           + f'<input type="search" name="q" value="{esc(query)}" placeholder="Name, spec, vendor" aria-label="Name, spec, vendor">')
                + '<div class="scroll"><table class="reg"><thead><tr><th>Equipment class</th><th>Type</th><th class="n">Specs</th>'
                + f'<th class="n">Vendors</th><th class="n">Cards</th><th class="n">Holds</th></tr></thead><tbody>{rows}</tbody></table></div>')
        return _page("Equipment", body, active="/equipment")

    async def products_page(request: Request):
        qp = request.query_params
        ptype, maker, query = str(qp.get("type") or ""), str(qp.get("manufacturer") or ""), str(qp.get("q") or "")
        pid = str(qp.get("id") or "")
        if pid:
            rec = _db_first(lambda: pg.product_row(pid),
                              lambda: next((r for r in product_records.load_products() if r["id"] == pid), None))
            if not rec:
                return _not_found("No product with that id.")
            maker = rec.get("manufacturer", "")
            equip = rec.get("equipment", []) or []
            url = str(rec.get("url") or "")
            body = _datasheet(
                f"Product datasheet · {rec['id']}", rec.get("name") or rec["id"],
                chips=_pill(rec.get("product_type")),
                meta=(("Category", esc(rec.get("product_type") or "—")),
                      ("Manufacturer", f'<a href="/vendors?q={urllib.parse.quote(maker, safe="")}">{esc(maker)}</a>' if maker else "—"),
                      ("Printed parameters", str(len(rec.get("specifications") or []))),
                      ("Equipment classes", str(len(equip))), ("Last reviewed", esc(rec.get("last_reviewed") or "—"))),
                notes=(f'Primary catalogue: {_link_domain(url, 70)}' if url.startswith("http") else "",
                       esc(rec.get("notes") or "")),
                actions='<a class="ghost" href="/products">All products</a>',
                sections=(("about", "Description", f'<p class="principle">{esc(rec.get("description") or "")}</p>' if rec.get("description") else ""),
                          ("specs", "Printed specifications", _spec_schedule(rec.get("specifications"))),
                          ("equipment", "Equipment classes using it", equip and ('<ul class="plain">' + "".join(
                              f'<li><a href="/equipment?id={urllib.parse.quote(e, safe="")}">{esc(e)}</a></li>' for e in equip) + "</ul>")),
                          ("holds", "Holds", _holds(rec.get("gaps"))),
                          ("sources", "Evidence and source records", _record_sources(rec.get("sources")))))
            return _page(str(rec.get("name") or pid), body, active="/products")
        items = _db_first(lambda: pg.product_rows(ptype or None, maker or None, query or None),
                            lambda: tools.list_products(ptype or None, maker or None, query or None))
        types = sorted({i.get("product_type") or "" for i in items} | ({ptype} if ptype else set()))
        rows = "".join(
            "<tr>" + _reg_name(f"/products?id={urllib.parse.quote(i['id'], safe='')}", i.get("name") or i["id"], i.get("manufacturer") or "")
            + f'<td class="muted">{esc(i.get("product_type") or "—")}</td>'
            + _count_cell(i.get("spec_metrics")) + _count_cell(i.get("equipment")) + "</tr>"
            for i in items)
        body = (_pg_head("Products", f"{len(items)} vendor product lines, each with the parameters printed on the "
                                     "manufacturer's own catalogue or datasheet page.")
                + _toolbar("/products", _select("type", [("", "any product type")] + [(t, t) for t in types if t], ptype)
                           + f'<input type="search" name="q" value="{esc(query)}" placeholder="Product, spec" aria-label="Product, spec">')
                + '<div class="scroll"><table class="reg"><thead><tr><th>Product</th><th>Type</th><th class="n">Parameters</th>'
                + f'<th class="n">Equipment</th></tr></thead><tbody>{rows}</tbody></table></div>')
        return _page("Products", body, active="/products")

    async def materials_page(request: Request):
        qp = request.query_params
        cat, query = str(qp.get("category") or ""), str(qp.get("q") or "")
        mid = str(qp.get("id") or "")
        if mid:
            rec = _db_first(lambda: pg.material_row(mid),
                              lambda: next((r for r in material_records.load_materials() if r["id"] == mid), None))
            if not rec:
                return _not_found("No material with that id.")
            body = _datasheet(
                f"Material datasheet · {rec['id']}", rec.get("name") or rec["id"],
                chips=_pill(rec.get("material_category")),
                meta=(("Category", esc(rec.get("material_category") or "—")),
                      ("Properties", str(len(rec.get("specifications") or []))),
                      ("Sources", str(len(rec.get("sources") or []))), ("Last reviewed", esc(rec.get("last_reviewed") or "—"))),
                actions='<a class="ghost" href="/materials">All materials</a>',
                sections=(("about", "Description", f'<p class="principle">{esc(rec.get("description") or "")}</p>' if rec.get("description") else ""),
                          ("props", "Properties", _spec_schedule(rec.get("specifications"), "Property")),
                          ("sources", "Sources", _record_sources(rec.get("sources")))))
            return _page(str(rec.get("name") or mid), body, active="/materials")
        items = _db_first(lambda: pg.material_rows(cat or None, query or None),
                            lambda: tools.list_materials(cat or None, query or None))
        cats = sorted({i.get("material_category") or "" for i in items} | ({cat} if cat else set()))
        rows = "".join(
            "<tr>" + _reg_name(f"/materials?id={urllib.parse.quote(i['id'], safe='')}", i.get("name") or i["id"],
                               _trunc(i.get("description") or "", 110))
            + f'<td class="muted">{esc(i.get("material_category") or "—")}</td>'
            + _count_cell(i.get("spec_metrics")) + _count_cell(i.get("standards")) + "</tr>"
            for i in items)
        body = (_pg_head("Materials", f"{len(items)} engineering materials with sourced properties.")
                + _toolbar("/materials", _select("category", [("", "any material category")] + [(c, c) for c in cats if c], cat)
                           + f'<input type="search" name="q" value="{esc(query)}" placeholder="Material, property" aria-label="Material, property">')
                + '<div class="scroll"><table class="reg"><thead><tr><th>Material</th><th>Category</th><th class="n">Properties</th>'
                + f'<th class="n">Standards</th></tr></thead><tbody>{rows}</tbody></table></div>')
        return _page("Materials", body, active="/materials")

    async def drawings_page(request: Request):
        qp = request.query_params
        dtype, sector, query = str(qp.get("type") or ""), str(qp.get("sector") or ""), str(qp.get("q") or "")
        items = _db_first(lambda: pg.drawing_rows(dtype or None, sector or None, query or None),
                            lambda: tools.list_drawings(dtype or None, sector or None, query or None))
        did = str(qp.get("id") or "")
        if did:
            items = [i for i in items if i.get("id") == did]
        types = sorted({i.get("diagram_type") or "" for i in items} | ({dtype} if dtype else set()))
        rows = []
        for i in items:
            url = str(i.get("url") or "")
            title = i.get("title") or i.get("id")
            covers = ", ".join((i.get("equipment") or []) + (i.get("technologies") or []))
            sub = _trunc(i.get("description") or "", 160 if not did else 2000) + (f" — covers {covers}" if covers and did else "")
            rows.append("<tr>" + _reg_name(esc(url) if url.startswith("http") else "", f"{title} ↗" if url.startswith("http") else title, sub)
                        + f'<td class="muted">{esc(i.get("diagram_type") or "—")}</td><td class="muted">{esc(i.get("publisher") or "—")}</td>'
                        f'<td>{_badge(i.get("reuse_level"))}</td></tr>')
        body = (_pg_head("Drawings", f"{len(items)} citable PFDs, P&amp;IDs and schematics — what each shows, who "
                                     "published it and its reuse terms. The drawings themselves stay on the publisher's site.")
                + _toolbar("/drawings", _select("type", [("", "any diagram type")] + [(t, t) for t in types if t], dtype)
                           + _select("sector", SECTOR_OPTIONS, sector)
                           + f'<input type="search" name="q" value="{esc(query)}" placeholder="Diagram, publisher" aria-label="Diagram, publisher">')
                + '<div class="scroll"><table class="reg"><thead><tr><th>Drawing</th><th>Type</th><th>Publisher</th><th>Reuse</th>'
                + f'</tr></thead><tbody>{"".join(rows)}</tbody></table></div>')
        return _page("Drawings", body, active="/drawings")

    async def projects_page(request: Request):
        qp = request.query_params
        status, sector, query = str(qp.get("status") or ""), str(qp.get("sector") or ""), str(qp.get("q") or "")
        country = str(qp.get("country") or "")
        items = _db_first(
            lambda: pg.project_rows(status or None, sector or None, country or None, query or None),
            lambda: tools.list_projects(status or None, sector or None, country or None, query or None))
        statuses = sorted({p.get("status") or "" for p in items} | ({status} if status else set()))
        rows = []
        for p in items:
            caps = p.get("capacities") or []
            cap = (f"{caps[0].get('metric')}: {caps[0].get('value', '')}{' ' + caps[0]['unit'] if caps[0].get('unit') else ''}"
                   + (f" (+{len(caps) - 1})" if len(caps) > 1 else "")) if caps else "—"
            rows.append("<tr>" + _reg_name("", p["name"], ", ".join(filter(None, (p.get("location"), _trunc(p.get("description") or "", 120)))))
                        + f'<td>{_pill(p.get("status"))}</td><td class="muted">{esc(p.get("country") or "—")}</td>'
                        f'<td class="muted">{esc(p.get("project_type") or "—")}</td><td class="muted small">{esc(cap)}</td></tr>')
        body = (_pg_head("Projects", f"{len(items)} project records — plants and projects where the technologies run, "
                                     "with status, country and capacity.")
                + _toolbar("/projects", _select("status", [("", "any status")] + [(s, s) for s in statuses if s], status)
                           + _select("sector", SECTOR_OPTIONS, sector)
                           + f'<input type="search" name="country" value="{esc(country)}" placeholder="Country" aria-label="Country" style="flex:0 1 9rem">'
                           + f'<input type="search" name="q" value="{esc(query)}" placeholder="Name, location" aria-label="Name, location">')
                + '<div class="scroll"><table class="reg"><thead><tr><th>Project</th><th>Status</th><th>Country</th><th>Type</th>'
                + f'<th>Capacity</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>')
        return _page("Projects", body, active="/projects")

    async def register(request: Request):
        qp = request.query_params
        code, maturity, query = str(qp.get("code") or ""), str(qp.get("maturity") or ""), str(qp.get("q") or "")
        card_state = str(qp.get("card") or "")
        entries = _db_first(
            lambda: pg.register_rows(code or None, maturity or None, query or None),
            lambda: tools.list_technology_register(code or None, maturity or None, query or None))
        # an uncovered register entry reads exactly like a covered one without this marker and filter
        if card_state:
            entries = [e for e in entries
                       if (bool(e.get("card")) if card_state == "yes" else not e.get("card"))]
        uncovered = sum(1 for e in entries if not e.get("card"))
        rows = "".join(
            '<tr><td class="name">' + (f'<a href="/technologies/{esc(e.get("card"))}">{esc(e.get("name"))}</a> <span class="pill info">card</span>'
                                       if e.get("card") else f'{esc(e.get("name"))} <span class="pill warn">no card</span>')
            + f"</td><td>{_sector_badge(e.get('code'))}</td><td class=\"muted\">{esc(e.get('area'))}</td>"
            f"<td>{_maturity_badge(e.get('maturity'))}</td><td class=\"muted small\">{esc(e.get('examples'))}</td></tr>"
            for e in entries)
        body = (_pg_head("Technology register", f"{len(entries)} register entries — {uncovered} with no card. The backlog for "
                                                "technology cards, one line per technology; indicative, not evidence.")
                + _toolbar("/register", _select("code", CODE_OPTIONS, code) + _select("maturity", MATURITY_OPTIONS, maturity)
                           + _select("card", CARD_STATE_OPTIONS, card_state)
                           + f'<input type="search" name="q" value="{esc(query)}" placeholder="Name, area or examples" aria-label="Name, area or examples">')
                + '<div class="scroll"><table class="reg"><thead><tr><th>Name</th><th>Sector</th><th>Area</th><th>Maturity</th>'
                + f'<th>Examples</th></tr></thead><tbody>{rows}</tbody></table></div>')
        return _page("Technology register", body, active="/register")

    async def sources(request: Request):
        qp = request.query_params
        code, region, reuse = str(qp.get("code") or ""), str(qp.get("region") or ""), str(qp.get("reuse_level") or "")
        docs_state = str(qp.get("docs") or "")
        items = _db_first(
            lambda: pg.source_rows(code or None, region or None, reuse or None),
            lambda: tools.list_by_tag(code or None, region or None, reuse or None, None))
        if docs_state:
            want = docs_state == "some"
            items = [i for i in items if bool(i.get("docs")) is want]
        with_docs = sum(1 for i in items if i.get("docs"))
        rows = "".join(
            "<tr>" + _reg_name(f'/sources/{esc(i.get("id"))}', i.get("name"))
            + f"<td class=\"muted\">{esc(i.get('source_type'))}</td><td class=\"muted\">{esc(', '.join(i.get('regions') or []))}</td>"
            f"<td>{_badge(i.get('reuse_level'))}</td><td class=\"muted\">{esc(i.get('quality_tier'))}</td>"
            f'<td class="n">{esc(i.get("docs")) if i.get("docs") else "&mdash;"}</td></tr>' for i in items)
        body = (_pg_head("Sources", f"{len(items)} sources — {with_docs} with documents. Every card, vendor and figure "
                                    "traces back to one of these records.")
                + _toolbar("/sources", _select("code", CODE_OPTIONS, code) + _select("reuse_level", REUSE_OPTIONS, reuse)
                           + _select("docs", DOCS_OPTIONS, docs_state)
                           + f'<input type="text" name="region" value="{esc(region)}" placeholder="Region, e.g. sea" aria-label="Region" style="flex:0 1 10rem">')
                + '<div class="scroll"><table class="reg"><thead><tr><th>Name</th><th>Type</th><th>Regions</th><th>Reuse level</th>'
                + f'<th>Tier</th><th>Docs</th></tr></thead><tbody>{rows}</tbody></table></div>')
        return _page("Sources", body, active="/sources")

    async def source(request: Request):
        rec = _db_first(lambda: pg.source_row(request.path_params["source_id"]),
                          lambda: tools.get_source(request.path_params["source_id"]))
        if not rec:
            return _not_found("No catalog source with that id.")
        url = str(rec.get("url") or "")

        def joined(name):
            return ", ".join(str(v) for v in rec.get(name) or [])

        docs = rec.get("documents") or []
        if docs:
            documents = '<div class="scroll"><table class="reg"><thead><tr><th>Document</th><th>Link</th></tr></thead><tbody>' + "".join(
                "<tr>" + _reg_name(f'/documents?path={urllib.parse.quote(str(d.get("path") or ""), safe="")}', d.get("title") or d.get("path"))
                + f'<td class="src">{_link_domain(d.get("url"), 60)}</td></tr>' for d in docs) + "</tbody></table></div>"
        else:
            documents = '<p class="muted">None collected yet.</p>'
        body = _datasheet(
            f"Source record · {rec.get('id')}", rec.get("name") or rec.get("id"),
            chips=_badge(rec.get("reuse_level")) + " " + _badge(rec.get("licence")),
            meta=(("Type", esc(rec.get("source_type") or "—")), ("Publisher", esc(rec.get("publisher_org") or "—")),
                  ("Country", esc(rec.get("country") or "—")), ("Quality tier", esc(rec.get("quality_tier") or "—")),
                  ("Last verified", esc(rec.get("last_verified") or "—")), ("Documents", str(len(docs)))),
            notes=(f"Source: {_link_domain(url, 90)}" if url else "",),
            actions='<a class="ghost" href="/sources">All sources</a>',
            sections=(("coverage", "Coverage", _meta_table([("Sectors", esc(joined("sectors"))), ("Disciplines", esc(joined("disciplines"))),
                                                           ("Regions", esc(joined("regions")))])),
                      ("use", "Licence and use", _meta_table([("Access", esc(rec.get("access"))), ("Licence", esc(rec.get("licence"))),
                                                             ("Reuse level", _badge(rec.get("reuse_level"))),
                                                             ("Permitted use", esc(rec.get("permitted_use"))),
                                                             ("Automated access", esc(rec.get("automated_access"))),
                                                             ("Update frequency", esc(rec.get("update_frequency")))])),
                      ("verification", "Verification", _meta_table([("Verification", esc(rec.get("verification"))),
                                                                    ("Notes", esc(rec.get("notes")))])),
                      ("documents", "Collected documents", documents)))
        return _page(str(rec.get("name") or rec.get("id")), body, active="/sources")

    async def documents(request: Request):
        path = request.query_params.get("path")
        if not path:
            # Index view (the menu's Documents tab): every collected document, labelled with its
            # reuse level and source url; every collected text is served.
            def _fallback():
                import json as _json
                import library as _lib
                db = _lib.connect()
                out = []
                for dpath, srec in db.execute(
                        "SELECT d.path, s.record FROM docs d JOIN sources s ON s.id = d.source_id ORDER BY d.path"):
                    rec = _json.loads(srec)
                    out.append({"path": dpath, "title": None, "source_id": rec.get("id"),
                                "source_name": rec.get("name"), "source_url": rec.get("url"),
                                "reuse_level": rec.get("reuse_level")})
                return out
            rows = _db_first(lambda: pg.document_index(), _fallback)
            items = "".join(
                "<tr>" + _reg_name(f'/documents?path={esc(urllib.parse.quote(r.get("path") or ""))}', r.get("title") or r.get("path"))
                + f'<td class="muted">{esc(r.get("source_name") or r.get("source_id") or "—")}</td>'
                f'<td>{_badge(r.get("reuse_level"))}</td><td class="src">{_link_domain(r.get("source_url"), 40)}</td></tr>'
                for r in rows)
            if items:
                return _page("Documents",
                             _pg_head("Documents", f"{len(rows)} collected documents. Licence and reuse level are "
                                                   "recorded labels; every collected text is available to read.")
                             + '<div class="scroll"><table class="reg"><thead><tr><th>Document</th><th>Source</th>'
                             f'<th>Reuse</th><th>Link</th></tr></thead><tbody>{items}</tbody></table></div>', active="/documents")
            return _page("Documents", _pg_head("Documents", "No documents indexed yet."), active="/documents")
        def _fallback_doc():
            import json as _json
            import library as _lib
            doc = tools.get_document(path)
            if doc is None:
                return None
            db = _lib.connect()
            srow = db.execute("SELECT record FROM sources WHERE id = (SELECT source_id FROM docs WHERE path = ?)",
                              (doc["path"],)).fetchone()
            rec = _json.loads(srow["record"]) if srow else {}
            restricted = _lib.doc_restricted(db, doc["path"], rec)
            doc["restricted"] = restricted
            doc["source_url"], doc["source_name"] = rec.get("url"), rec.get("name")
            return doc
        doc = _db_first(lambda: pg.document_row(path), _fallback_doc)
        if not doc:
            return _not_found("No collected document at that path.")
        meta = doc.get("meta") or {}
        title = str(meta.get("title") or doc.get("path") or path)
        badges = " ".join(filter(None, (_badge(meta.get("licence")), _badge(meta.get("reuse_level")))))
        url = meta.get("url") or doc.get("source_url") or ""
        head = [f'<section class="card"><h1>{esc(title)} {badges}</h1>']
        if url:
            head.append(f'<p style="margin:.2rem 0 .6rem">Source url: '
                        f'<a href="{esc(str(url))}" rel="noopener">{esc(str(url))}</a></p>')
        if meta.get("summary") or meta.get("abstract"):
            head.append(f'<p style="margin:.4rem 0">{esc(str(meta.get("summary") or meta.get("abstract")))}</p>')
        rows = "".join(f"<tr><th>{esc(k)}</th><td>{esc(_meta_value(v))}</td></tr>"
                       for k, v in meta.items() if k not in ("title", "url", "summary"))
        head.append(f'<div class="scroll"><table>{rows}</table></div></section>')
        body = ["".join(head)]
        if doc.get("text"):
            label = ("Private reference copy; licence and reuse level recorded above — cite the url."
                     if doc.get("restricted") else "Collected document; cite the url.")
            body.append('<section class="card"><pre class="doc">' + esc(doc["text"])
                        + f'</pre><p class="muted">{esc(label)}</p></section>')
        return _page(title, "".join(body), active="/documents")

    async def gaps(request: Request):
        qp = request.query_params
        sector, field = str(qp.get("sector") or ""), str(qp.get("field") or "")
        # include_no_card is deliberate: register entries with no card are the library's biggest
        # structural hole and were invisible here while this passed False. Read the dataset
        # directly rather than through server.list_gaps: that is the MCP tool and caps its
        # response to a page-sized slice, which would silently drop rows from this page.
        rows = _db_first(lambda: pg.gap_rows(sector or None, field or None, None, True),
                           lambda: library.list_gaps(sector or None, field or None, None, True, tools.db()))
        groups = {}
        for gap in rows:
            groups.setdefault((gap.get("card"), gap.get("technology")), []).append(gap)
        no_card = sum(1 for g in rows if g.get("reason_code") == "no_card_yet")
        # triage order: register entries with no card first, then the cards carrying most open inputs
        ordered = sorted(groups.items(), key=lambda kv: (kv[0][0] is not None, -len(kv[1]), kv[0][1] or ""))
        blocks = "".join(
            f'<section class="card"><h2>' + (f'<a href="/technologies/{esc(card_id)}">{esc(name)}</a>' if card_id
                                             else esc(name) + ' <span class="pill warn">no card</span>')
            + f"</h2>{''.join(_gap_block(g) for g in items)}</section>"
            for (card_id, name), items in ordered)
        body = (_pg_head("Gaps", f'{len(rows)} gaps — {len(rows) - no_card} on cards, '
                                 f'{no_card} register entries with no card. Each says what is missing, why, and the next action.')
                + _toolbar("/gaps", _select("sector", SECTOR_OPTIONS, sector) + _select("field", FIELD_OPTIONS, field)))
        body += blocks or _section("", '<p class="muted">No open gaps for that filter.</p>')
        return _page("Gaps", body, active="/gaps")

    async def database(request: Request):
        if not pg.configured():
            return _page("Database", _db_panel(), active="/database", subnav=DATABASE_TABS, subactive="/database")
        body = [_pg_head("Database", "The Postgres layer behind the library (schema <code>og</code>, read-only): "
                                     "its tables, views and functions, with live row counts.")]
        try:
            counts = pg.counts()
        except pg.NotConfigured:
            return _page("Database", _db_panel(), active="/database", subnav=DATABASE_TABS, subactive="/database")
        except pg.DatabaseError as e:
            body.append(_error_box(str(e)))
        else:
            rows = "".join(f'<tr><td>{esc(DB_COUNT_LABELS.get(k, k.replace("_", " ")))}</td><td class="code">{esc(k)}</td>'
                           f'<td class="n">{v:,}</td></tr>' if isinstance(v, int) else
                           f'<tr><td>{esc(k)}</td><td></td><td class="n">{esc(v)}</td></tr>'
                           for k, v in counts.items())
            body.append(f'<section class="panel"><h2>Row counts</h2><table class="idx"><tbody>{rows}</tbody></table></section>')
        doc = pg.tables_doc()
        tables = "".join(
            f'<tr><td class="name" style="width:auto"><code>{esc(t.get("name"))}</code></td><td>{esc(t.get("holds", ""))}'
            f'<span class="sub">{esc(", ".join(t.get("columns") or []))}</span></td></tr>'
            for t in doc.get("tables") or [])
        views = "".join(f'<tr><td class="name" style="width:auto"><code>{esc(v.get("name"))}</code></td>'
                        f'<td>{esc(v.get("holds", ""))}</td></tr>' for v in doc.get("views") or [])
        functions = "".join(f'<tr><td class="name" style="width:auto"><code>{esc(f.get("name"))}({esc(f.get("signature", ""))})</code></td>'
                            f'<td>{esc(f.get("does", ""))}</td></tr>' for f in doc.get("functions") or [])
        examples = "".join(f'<tr><td class="name" style="width:auto"><a href="/database/sql?sql={urllib.parse.quote(sql, safe="")}">{esc(label)}</a></td>'
                           f'<td><code>{esc(sql)}</code></td></tr>' for label, sql in SQL_EXAMPLES)

        def table(head, rows):
            return (f'<div class="scroll"><table class="reg"><thead><tr><th>{head}</th><th>Holds</th></tr></thead>'
                    f'<tbody>{rows}</tbody></table></div>') if rows else '<p class="muted">None.</p>'
        body += [_section("Tables", table("Table", tables)), _section("Views", table("View", views)),
                 _section("Functions", table("Function", functions)),
                 _section("Example queries", '<div class="scroll"><table class="reg"><thead><tr><th>Example</th>'
                          f'<th>Statement (opens and runs in the SQL console)</th></tr></thead><tbody>{examples}</tbody></table></div>')]
        return _page("Database", "".join(body), active="/database", subnav=DATABASE_TABS, subactive="/database")

    async def database_sql(request: Request):
        if request.method == "POST":
            form = await request.form()
            sql, max_rows = str(form.get("sql") or ""), _int(form.get("max_rows"), 100, 1, 500)
        else:
            qp = request.query_params
            # a GET with ?sql= both prefills the textarea and runs the query
            sql, max_rows = str(qp.get("sql") or ""), _int(qp.get("max_rows"), 100, 1, 500)
            if not sql.strip():
                empty = _sql_console("", max_rows) if pg.configured() else _db_panel()
                return _page("SQL console", empty, active="/database", subnav=DATABASE_TABS, subactive="/database/sql")
        result = error = None
        try:
            result = pg.run_sql(sql, max_rows)
        except pg.NotConfigured:
            return _page("SQL console", _db_panel(), active="/database", subnav=DATABASE_TABS, subactive="/database/sql")
        except (pg.BadSql, pg.DatabaseError) as e:
            error = str(e)
        body = [_sql_console(sql, max_rows)]
        if error is not None:
            body.append(_error_box(error))
        elif result is not None:
            body.append(_sql_result(result))
        return _page("SQL console", "".join(body), active="/database", subnav=DATABASE_TABS, subactive="/database/sql")

    async def database_search(request: Request):
        if not pg.configured():
            return _page("Semantic search", _db_panel(), active="/database", subnav=DATABASE_TABS, subactive="/database/search")
        qp = request.query_params
        query, k = str(qp.get("q") or ""), _int(qp.get("k"), 10, 1, 50)
        body = [_pg_head("Semantic search", "The Postgres <code>hybrid_search</code>: keyword and vector ranking fused, "
                                            "over passages, technology cards, vendors and the other record kinds."),
                '<form class="toolbar" method="get" action="/database/search" role="search">'
                f'<input type="search" name="q" value="{esc(query)}" placeholder="Search passages and records" aria-label="Search passages and records">'
                f'<label class="muted" style="display:inline-flex;align-items:center;gap:6px">Results <input type="number" name="k" value="{k}" min="1" max="50" style="width:5rem"></label>'
                '<button type="submit">Search</button></form>']
        if query.strip():
            tools.db()
            embedder = getattr(tools, "_embedder", None)
            if embedder:
                qvec = list(embedder([query])[0])
            else:
                try:
                    import embed_client
                    qvec = embed_client.query_vector(query, tools.db())
                except Exception:
                    qvec = None
            try:
                results = pg.hybrid_search(query, k, qvec)
            except pg.NotConfigured:
                return _page("Semantic search", _db_panel(), active="/database", subnav=DATABASE_TABS, subactive="/database/search")
            except pg.DatabaseError as e:
                body.append(_error_box(str(e)))
            else:
                mode = ('<span class="pill info">keywords and meaning</span>' if qvec is not None else
                        '<span class="pill">keywords only</span> <span class="muted small">— vectors join once the '
                        'query can be embedded here</span>')
                body.append(f'<div class="resulthead"><span><b>{len(results)} results</b> for “{esc(query)}”</span> {mode}</div>')
                if results:
                    body.append('<div class="scroll"><table class="reg"><thead><tr><th class="no">No.</th><th>Result</th>'
                                '<th>Kind</th><th class="n">Score</th></tr></thead><tbody>'
                                + "".join(_hybrid_row(i, r) for i, r in enumerate(results, 1)) + "</tbody></table></div>")
                else:
                    body.append('<p class="muted">No matches. Try fewer or different words.</p>')
        return _page("Semantic search", "".join(body), active="/database", subnav=DATABASE_TABS, subactive="/database/search")

    async def database_graph(request: Request):
        if not pg.configured():
            return _page("Network", _db_panel(), active="/database", subnav=DATABASE_TABS, subactive="/database/graph")
        qp = request.query_params
        node = str(qp.get("node") or GRAPH_NODE_DEFAULT)
        depth = _int(qp.get("depth"), 2, 1, 3)
        chosen = [r for r in RELS if r in qp.getlist("rels")]
        try:
            overview = pg.graph_overview()
        except pg.DatabaseError as e:
            return _page("Network", _error_box(str(e)), active="/database", subnav=DATABASE_TABS, subactive="/database/graph")
        rel_counts = {r["rel"]: r["n"] for r in overview["rels"]}
        kind_counts = {k["kind"]: k["n"] for k in overview["kinds"]}
        boxes = "".join(
            f'<label class="check"><input type="checkbox" name="rels" value="{esc(r)}"'
            f'{" checked" if r in chosen else ""}>{esc(r.replace("_", " "))} <span class="muted">{rel_counts.get(r, 0):,}</span></label>'
            for r in RELS)
        legend = "".join(
            f'<span><span class="dot" style="background:{KIND_COLORS.get(k, COLOR_FALLBACK)}"></span> '
            f'{esc(k)} <span class="muted">{n:,}</span></span>' for k, n in kind_counts.items())
        rel_summary = (f"Relations — {len(chosen)} of {len(RELS)} selected" if chosen
                       else f"Relations — all {len(RELS)} followed")
        body = [_pg_head("Network", "Walk the knowledge graph from any node. Click a node for its details, double-click "
                                    "to expand it, drag to pan, scroll to zoom."),
                '<form id="netcontrols" method="get" action="/database/graph"><div class="netbar">'
                f'<label class="grow">Start node <input type="text" id="nodebox" name="node" list="nodelist" value="{esc(node)}"></label>'
                '<datalist id="nodelist"></datalist>'
                '<label>Depth <select name="depth" id="netdepth">'
                + "".join(f'<option value="{d}"{" selected" if d == depth else ""}>{d}</option>' for d in (1, 2, 3))
                + '</select></label><button type="submit">Walk</button>'
                '<button type="button" class="ghost" id="netfit">Fit</button>'
                '<a class="small" href="/database/map">Atlas view →</a></div>'
                f'<details class="rels"{" open" if chosen else ""}><summary>{esc(rel_summary)}</summary>'
                f'<div class="relgrid">{boxes}</div>'
                '<p class="muted small">With every relation unchecked the walk follows all of them.</p></details></form>'
                f'<div class="canvasbox netwrap"><canvas id="net" aria-label="Knowledge graph around {esc(node)}"></canvas>'
                f'<div class="tip" id="nettip"></div><div class="drawer" id="drawer"></div><div class="legend">{legend}</div></div>']
        if node.strip():
            try:
                rows = pg.graph_neighbors(node, depth, chosen or None)
            except (pg.BadSql, pg.DatabaseError) as e:
                rows = None
                body.append(_error_box(str(e)))
            if rows is not None:
                if rows:
                    trs = "".join(
                        f"<tr><td><code>{esc(r.get('node_id'))}</code></td><td>{esc(r.get('kind'))}</td><td>{esc(r.get('label'))}</td>"
                        f"<td class=\"n\">{esc(r.get('depth'))}</td><td class=\"muted\">{esc(', '.join(str(v) for v in r.get('via') or []))}</td></tr>"
                        for r in rows)
                    body.append(f'<details class="card"><summary>The same walk as a table — {len(rows)} nodes '
                                '(works without JavaScript)</summary><div class="scroll"><table class="reg"><thead><tr><th>Node</th>'
                                '<th>Kind</th><th>Label</th><th class="n">Depth</th><th>Via</th></tr></thead>'
                                f'<tbody>{trs}</tbody></table></div></details>')
                else:
                    body.append(_section("", '<p class="muted">No neighbours found for that node.</p>'))
        net = json.dumps({"node": node, "depth": depth, "rels": chosen, "kindColors": KIND_COLORS,
                          "relColors": REL_COLORS}).replace("</", "<\\/")
        body.append(f"<script>const NET = {net};\n{GRAPH_JS}</script>")
        return _page("Network", "".join(body), active="/database", subnav=DATABASE_TABS, subactive="/database/graph")

    async def database_map(request: Request):
        if not pg.configured():
            return _page("Atlas", _db_panel(), active="/database", subnav=DATABASE_TABS, subactive="/database/map")
        try:
            overview = pg.graph_overview()
        except pg.DatabaseError as e:
            return _page("Atlas", _error_box(str(e)), active="/database", subnav=DATABASE_TABS, subactive="/database/map")
        nodes = sum(k["n"] for k in overview["kinds"])
        edges = sum(r["n"] for r in overview["rels"])
        kind_rows = "".join(f'<tr><td>{esc(k["kind"])}</td><td class="n">{k["n"]:,}</td></tr>' for k in overview["kinds"])
        rel_rows = "".join(f'<tr><td>{esc(r["rel"].replace("_", " "))}</td><td class="n">{r["n"]:,}</td></tr>' for r in overview["rels"])
        atlas = json.dumps({"kinds": overview["kinds"], "pairs": overview["pairs"],
                            "kindColors": KIND_COLORS, "relColors": REL_COLORS}).replace("</", "<\\/")
        body = [_pg_head("Atlas", f"The whole knowledge graph — {nodes:,} nodes in {len(overview['kinds'])} kinds, "
                                  f"{edges:,} edges in {len(overview['rels'])} relations. Each bubble is one kind, sized by "
                                  "its count, with one drifting dot per node (up to 140); ribbons are the relations "
                                  "between kinds, thicker with more edges. Click a bubble to open the network at that "
                                  "kind's most connected node; hover a ribbon for the relation."),
                '<div class="canvasbox mapwrap"><canvas id="atlas" aria-label="Atlas of the knowledge graph"></canvas>'
                '<div class="tip" id="atlastip"></div></div>',
                '<details class="card"><summary>The same numbers as tables</summary><div class="two">'
                '<div><table class="idx"><thead><tr><th>Kind</th><th class="n">Nodes</th></tr></thead><tbody>' + kind_rows + '</tbody></table></div>'
                '<div><table class="idx"><thead><tr><th>Relation</th><th class="n">Edges</th></tr></thead><tbody>' + rel_rows +
                '</tbody></table></div></div></details>',
                f"<script>const ATLAS = {atlas};\n{ATLAS_JS}</script>"]
        return _page("Atlas", "".join(body), active="/database", subnav=DATABASE_TABS, subactive="/database/map")

    async def graph_overview_json(request: Request):
        if not pg.configured():
            return JSONResponse({"error": "database not configured"}, status_code=503)
        try:
            return JSONResponse(pg.graph_overview())
        except pg.DatabaseError as e:
            return JSONResponse({"error": str(e)}, status_code=502)

    async def graph_nodes_json(request: Request):
        if not pg.configured():
            return JSONResponse({"error": "database not configured"}, status_code=503)
        q = str(request.query_params.get("q") or "")
        if len(q.strip()) < 2:
            return JSONResponse([])
        try:
            return JSONResponse(pg.node_search(q, _int(request.query_params.get("limit"), 12, 1, 30)))
        except pg.DatabaseError as e:
            return JSONResponse({"error": str(e)}, status_code=502)

    async def graph_neighborhood_json(request: Request):
        if not pg.configured():
            return JSONResponse({"error": "database not configured"}, status_code=503)
        qp = request.query_params
        node = str(qp.get("id") or "")
        rels = [r for r in RELS if r in str(qp.get("rels") or "").split(",")]
        try:
            data = pg.neighborhood(node, _int(qp.get("depth"), 1, 1, 3), rels or None,
                                   _int(qp.get("limit"), 150, 10, 300))
        except pg.BadSql as e:
            return JSONResponse({"error": str(e)}, status_code=400)
        except pg.DatabaseError as e:
            return JSONResponse({"error": str(e)}, status_code=502)
        if not data:
            return JSONResponse({"error": "no node with that id"}, status_code=404)
        return JSONResponse(data)

    async def graph_center_json(request: Request):
        if not pg.configured():
            return JSONResponse({"error": "database not configured"}, status_code=503)
        try:
            row = pg.top_node(str(request.query_params.get("kind") or ""))
        except pg.BadSql as e:
            return JSONResponse({"error": str(e)}, status_code=400)
        except pg.DatabaseError as e:
            return JSONResponse({"error": str(e)}, status_code=502)
        if not row:
            return JSONResponse({"error": "no nodes of that kind"}, status_code=404)
        return JSONResponse(row)

    def gated(handler):
        async def with_gate(request: Request):
            account = _account(request)
            if account is None:
                if _sign_in_will_not_help(request):
                    # A valid token but no account row: /login would silently
                    # re-issue the same identity and loop forever — deny instead.
                    return _no_account_response(request)
                # The edge owns /login (the OIDC sign-in), so this redirect lands
                # the browser in the standard sign-in flow.
                return RedirectResponse("/login?next=" + urllib.parse.quote(request.url.path), status_code=303)
            path = request.url.path
            if not path.endswith(".json"):
                who = account["email"] or "anonymous"
                if path == "/search":
                    userstore.record("search", who, str(request.query_params.get("q") or "")[:120], _client_ip(request))
                else:
                    userstore.record("view", who, path, _client_ip(request))
            return await handler(request)
        return with_gate

    def admin_gated(handler):
        async def with_gate(request: Request):
            account = _account(request)
            if account is None:
                if _sign_in_will_not_help(request):
                    return _no_account_response(request)
                return RedirectResponse("/login?next=" + urllib.parse.quote(request.url.path), status_code=303)
            if account["role"] != "admin":
                resp = _page("Admin", '<section class="card narrow"><h1>Admin</h1>'
                                      '<p>This area is for administrators.</p></section>')
                resp.status_code = 403
                return resp
            return await handler(request)
        return with_gate

    async def account_page(request: Request):
        """Identity page: who the bearer token belongs to and which role applies."""
        account = _account(request)
        body = (f'<section class="card narrow"><h1>Account</h1>'
                f'<p>Signed in as <b>{esc(account.get("email") or "anonymous")}</b>'
                + (f' ({esc(account.get("name") or "")})' if account.get("name") else '') +
                f'<br>Role: <b>{esc(account["role"])}</b></p>'
                '<p class="muted small">Sign-in happens at hilir Access; sign out from the button above '
                '(it ends the Access session). Roles are managed by the owner on the admin page.</p></section>')
        return _page("Account", body)

    async def admin_page(request: Request):
        try:
            store_ok = userstore.configured()
            if store_ok:
                userstore.accounts()  # fail fast into the degraded branch below
        except Exception:
            store_ok = False
            store_note = ('<p><b>The account store is unreachable right now (USER_STORE_URL).</b> '
                          'Accounts and analytics are unavailable; the rest of the site works.</p>')
        else:
            store_note = ""

        def delete_cell(r):
            if not store_ok:
                return ""
            return (f'<form method="post" action="/admin/accounts/delete" class="inline">'
                    f'<input type="hidden" name="email" value="{esc(r["email"])}">'
                    f'<button type="submit" class="small">Delete</button></form>')

        rows = sorted(userstore.accounts().values(), key=lambda r: r["email"]) if store_ok else []
        account_rows = "".join(
            f'<tr><td>{esc(r["email"])}</td><td>{esc(r.get("name") or "")}</td>'
            f'<td>{esc(r.get("role") or "user")}</td>'
            f'<td>{delete_cell(r)}</td></tr>'
            for r in rows) or '<tr><td colspan="4" class="muted">no accounts loaded</td></tr>'
        if store_ok:
            add_form = ('<form method="post" action="/admin/accounts">'
                        '<p><label>Email <input type="email" name="email" required></label></p>'
                        '<p><label>Name <input type="text" name="name"></label></p>'
                        '<p><label>Role <select name="role"><option value="user">user</option>'
                        '<option value="admin">admin</option></select></label></p>'
                        '<p><button type="submit">Create account</button></p></form>'
                        '<p class="muted small">The email must match the person\'s hilir Access account — '
                        'that is how their token resolves to this row.</p>')
        else:
            add_form = ('<p class="muted small">Creating accounts from this page needs the persistent '
                        'account store (USER_STORE_URL) — see docs/HOSTING.md.</p>')
        if store_ok:
            data = userstore.analytics()
            day_rows = "".join(f'<tr><td>{d}</td><td>{v}</td><td>{s}</td></tr>' for d, v, s in data["days"])
            top_rows = "".join(f'<tr><td>{esc(p)}</td><td>{n}</td></tr>' for p, n in data["top"])
            analytics = (f'<p>{data["events_total"]} recorded events.</p>'
                         '<h3>Views and searches per day</h3><table><tr><th>Day</th><th>Views</th><th>Searches</th></tr>'
                         f'{day_rows}</table>'
                         '<h3>Most viewed pages (7 days)</h3><table><tr><th>Path</th><th>Views</th></tr>'
                         f'{top_rows}</table>')
        else:
            analytics = ('<p class="muted small">Activity recording needs the persistent account store '
                         '(USER_STORE_URL), so there is nothing to show yet.</p>')
        body = (f'<section class="card mach"><h1>Admin</h1>{store_note}'
                f'<p class="muted small">Sign-in happens at hilir Access; this row decides the role. '
                f'Deleting an account revokes its access within the account-cache window.</p></section>'
                f'<section class="card mach"><h2>Accounts</h2>'
                f'<table><tr><th>Email</th><th>Name</th><th>Role</th><th></th></tr>{account_rows}</table>'
                f'<h3>Add an account</h3>{add_form}</section>'
                f'<section class="card mach"><h2>Usage data and analytics</h2>{analytics}</section>')
        return _page("Admin", body, admin_nav=True)

    async def admin_create(request: Request):
        form = await request.form()
        try:
            userstore.create_account(str(form.get("email") or ""), str(form.get("name") or ""),
                                     str(form.get("role") or "user"))
        except Exception as exc:
            resp = _page("Admin", f'<section class="card narrow"><h1>Admin</h1>'
                                  f'<p>Could not create the account: {esc(exc)}</p>'
                                  f'<p><a href="/admin">Back</a></p></section>', admin_nav=True)
            resp.status_code = 400
            return resp
        return RedirectResponse("/admin", status_code=303)

    async def admin_delete(request: Request):
        form = await request.form()
        userstore.delete_account(str(form.get("email") or ""))
        return RedirectResponse("/admin", status_code=303)

    return [
        Route("/", gated(home)),
        Route("/admin", admin_gated(admin_page)),
        Route("/admin/accounts", admin_gated(admin_create), methods=["POST"]),
        Route("/admin/accounts/delete", admin_gated(admin_delete), methods=["POST"]),
        Route("/account", gated(account_page)),
        Route("/search", gated(search)),
        Route("/technologies", gated(technologies)),
        Route("/technologies/{technology_id}", gated(technology)),
        Route("/compare", gated(compare)),
        Route("/export", gated(export_csv)),
        Route("/database/api", gated(api_reference)),
        Route("/glossary", gated(glossary)),
        Route("/standards", gated(standards_page)),
        Route("/vendors", gated(vendors_page)), Route("/equipment", gated(equipment_page)),
        Route("/products", gated(products_page)), Route("/drawings", gated(drawings_page)),
        Route("/materials", gated(materials_page)),
        Route("/projects", gated(projects_page)),
        Route("/register", gated(register)),
        Route("/sources", gated(sources)),
        Route("/sources/{source_id}", gated(source)),
        Route("/documents", gated(documents)),
        Route("/gaps", gated(gaps)),
        Route("/database", gated(database)),
        Route("/database/sql", gated(database_sql), methods=["GET", "POST"]),
        Route("/database/search", gated(database_search)),
        Route("/database/map", gated(database_map)),
        Route("/database/graph", gated(database_graph)),
        Route("/database/graph/overview.json", gated(graph_overview_json)),
        Route("/database/graph/nodes.json", gated(graph_nodes_json)),
        Route("/database/graph/neighborhood.json", gated(graph_neighborhood_json)),
        Route("/database/graph/center.json", gated(graph_center_json)),
    ]


# ---------------------------------------------------------------------------------------------
# Shared document parts (phase 2): page head, the datasheet frame every record page uses
# (technology, equipment, product, material, source), specification schedules, HOLD notes.
# ---------------------------------------------------------------------------------------------

def _pg_head(title, lead="") -> str:
    return (f'<header class="pg-head"><h1>{esc(title)}</h1>'
            + (f'<p class="lead">{lead}</p>' if lead else "") + "</header>")


def _toolbar(action, controls, button="Filter") -> str:
    return (f'<form class="toolbar" method="get" action="{action}">{controls}'
            f'<button type="submit">{esc(button)}</button></form>')


def _datasheet(docno, title, *, chips="", meta=(), notes=(), actions="", sections=()) -> str:
    """docno/title: the record's identity; meta: (label, html) cells; notes: extra head lines
    (html); sections: (anchor, title, html) — numbered, indexed, empty ones skipped."""
    sections = [s for s in sections if s and s[2]]
    meta_html = "".join(f"<div><dt>{esc(k)}</dt><dd>{v}</dd></div>" for k, v in meta)
    head = [f'<header class="ds-head"><p class="docno">{esc(docno)}</p><h1>{esc(title)}</h1>']
    if chips:
        head.append(f'<div class="chips">{chips}</div>')
    if meta_html:
        head.append(f'<dl class="ds-meta">{meta_html}</dl>')
    head += [f'<p class="aka">{n}</p>' for n in notes if n]
    if actions:
        head.append(f'<div class="actions">{actions}</div>')
    head.append("</header>")
    toc = "".join(f'<a href="#{a}"><span class="no">{i:02d}</span>{esc(t)}</a>' for i, (a, t, _) in enumerate(sections, 1))
    body = "".join(f'<section class="ds-sec" id="{a}"><h2><span class="no">{i:02d}</span>{esc(t)}</h2>{h}</section>'
                   for i, (a, t, h) in enumerate(sections, 1))
    return (f'<article class="ds">{"".join(head)}<div class="ds-body"><nav class="toc" aria-label="Sections">{toc}</nav>'
            f'<div class="ds-main">{body}</div></div></article>')


def _spec_value(spec) -> str:
    unit = spec.get("unit") or ""
    if "value" in spec and spec.get("value") not in (None, ""):
        return f"{spec['value']} {unit}".strip()
    low, high = spec.get("low"), spec.get("high")
    if low is not None and high is not None and low != high:
        return f"{low}–{high} {unit}".strip()
    if low is not None or high is not None:
        return f"{low if low is not None else high} {unit}".strip()
    return "—"


def _spec_schedule(specs, label="Parameter") -> str:
    rows = []
    for n, s in enumerate([s for s in specs or [] if isinstance(s, dict)], 1):
        url = s.get("source_url") or (s.get("source") or {}).get("url") or ""
        rows.append(f'<tr><td class="no">{n}</td><td class="metric">{esc(s.get("metric"))}</td>'
                    f'<td class="v">{esc(_spec_value(s))}</td><td class="basis">{esc(s.get("basis") or "—")}</td>'
                    f'<td class="src">{_link_domain(url, 40) if str(url).startswith("http") else "—"}</td></tr>')
    if not rows:
        return ""
    return (f'<div class="scroll"><table class="sched"><thead><tr><th class="no">No.</th><th>{esc(label)}</th>'
            '<th>Value</th><th>Basis</th><th>Source</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def _record_sources(sources) -> str:
    rows = []
    for i, src in enumerate([s for s in sources or [] if isinstance(s, dict)], 1):
        sid = src.get("source_id")
        sid_cell = f'<a href="/sources/{esc(sid)}">{esc(sid)}</a>' if sid else "—"
        rows.append(f'<tr><td class="no">{i}</td><td>{sid_cell}</td><td>{esc(src.get("note") or "—")}</td>'
                    f'<td class="src">{_link_domain(src.get("url"), 52)}</td></tr>')
    if not rows:
        return ""
    return ('<div class="scroll"><table class="sched"><thead><tr><th class="no">No.</th><th>Catalog id</th>'
            f'<th>Note</th><th>Link</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>')


def _holds(gaps) -> str:
    gaps = [g for g in gaps or [] if isinstance(g, dict)]
    if not gaps:
        return ""
    return ('<p class="muted small">What the library could not confirm from the sources read, why, and what '
            'would close it.</p>' + "".join(_hold_block(i + 1, g) for i, g in enumerate(gaps)))


def _links(pairs, empty="") -> str:
    """pairs: (href, label) — a compact inline list of links."""
    out = [f'<a href="{href}">{esc(label)}</a>' for href, label in pairs]
    return ", ".join(out) if out else empty


def _count_cell(value) -> str:
    """A count column: list rows from Postgres and from the SQLite fallback do not always agree on
    shape (a list of items or an integer count), so accept both."""
    if isinstance(value, (list, tuple, set, dict)):
        n = len(value)
    else:
        try:
            n = int(value or 0)
        except (TypeError, ValueError):
            n = 0
    return f'<td class="n">{n if n else "—"}</td>'


# ---------------------------------------------------------------------------------------------
# Technology datasheet parts. The process diagram is drawn here as SVG from the card's own steps
# (technologies.edges: a step without "to" flows to the next), so it renders with no external
# script and no network. Layout: one layer per longest-path depth, top to bottom; a flow that
# goes back to an earlier step is drawn dashed through the right-hand gutter.
# ---------------------------------------------------------------------------------------------

def _wrap(text, width: int, max_lines: int) -> list:
    words, lines, cur, used = str(text or "").split(), [], "", 0
    for w in words:
        if len(w) > width:
            w = w[:width - 1] + "…"
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= width:
            cur += " " + w
        else:
            lines.append(cur)
            cur = w
            if len(lines) == max_lines:
                cur = ""
                break
        used += 1
    if cur and len(lines) < max_lines:
        lines.append(cur)
    if used < len(words) and lines:  # truncated: say so
        lines[-1] = (lines[-1] if len(lines[-1]) < width else lines[-1][:width - 1]).rstrip(",;") + "…"
    return lines


def _process_svg(card) -> str:
    steps = [s for s in (card.get("process_steps") or []) if isinstance(s, dict) and s.get("id")]
    if not steps:
        return ""
    order = {s["id"]: n for n, s in enumerate(steps)}
    try:
        edges = [(a, b, lbl) for a, b, lbl in technology_records.edges({"process_steps": steps})
                 if a in order and b in order]
    except Exception:  # a malformed card must not take the page down
        edges = []
    layer = {s["id"]: 0 for s in steps}
    for a, b, _ in sorted(edges, key=lambda e: order[e[0]]):
        if order[b] > order[a]:
            layer[b] = max(layer[b], layer[a] + 1)
    layers: dict = {}
    for s in steps:
        layers.setdefault(layer[s["id"]], []).append(s)

    BW, GX, GY, PAD, GUT = 232, 36, 52, 10, 30
    NAME_W, EQ_W = 27, 34

    def box_h(s):
        name = _wrap(s.get("name"), NAME_W, 2)
        eq = _wrap(", ".join(str(e) for e in s.get("equipment") or []), EQ_W, 2)
        return 30 + 16 * len(name) + (6 + 14 * len(eq) if eq else 0) + 8, name, eq

    dims = {s["id"]: box_h(s) for s in steps}
    widest = max(len(v) for v in layers.values())
    inner_w = widest * BW + (widest - 1) * GX
    width = PAD + GUT + inner_w + GUT + PAD
    pos, y = {}, PAD
    for li in sorted(layers):
        row = layers[li]
        h = max(dims[s["id"]][0] for s in row)
        row_w = len(row) * BW + (len(row) - 1) * GX
        x = PAD + GUT + (inner_w - row_w) / 2
        for s in row:
            pos[s["id"]] = (x, y, BW, dims[s["id"]][0])
            x += BW + GX
        y += h + GY
    height = y - GY + PAD

    parts, skip_k, back_k = [], 0, 0
    for a, b, label in edges:
        ax, ay, aw, ah = pos[a]
        bx, by, bw, bh = pos[b]
        label = str(label or "")
        if order[b] > order[a]:
            x1, y1, x2, y2 = ax + aw / 2, ay + ah, bx + bw / 2, by
            ym = y2 - GY / 2
            if layer[b] - layer[a] > 1:  # skips a layer: run down the left gutter, clear of the boxes between
                gx = PAD + GUT - 10 - 6 * skip_k
                skip_k += 1
                d = f"M{x1:.1f} {y1:.1f} V{y1 + GY / 2:.1f} H{gx:.1f} V{ym:.1f} H{x2:.1f} V{y2 - 7:.1f}"
            else:
                d = f"M{x1:.1f} {y1:.1f} V{ym:.1f} H{x2:.1f} V{y2 - 7:.1f}"
            parts.append(f'<path class="ln" d="{d}"/>'
                         f'<path class="ah" d="M{x2 - 4.5:.1f} {y2 - 8:.1f} L{x2 + 4.5:.1f} {y2 - 8:.1f} L{x2:.1f} {y2:.1f} Z"/>')
            if label:
                short = _wrap(label, 24, 1)[0] if label else ""
                parts.append(f'<text class="st" x="{x2 + 8:.1f}" y="{(ym + y2) / 2 + 4:.1f}">{esc(short)}'
                             f'<title>{esc(label)}</title></text>')
        else:  # flows back to an earlier step (recycle): dashed, through the right gutter
            gx = PAD + GUT + inner_w + 10 + 6 * back_k
            back_k += 1
            y1, y2 = ay + ah / 2, by + bh / 2
            parts.append(f'<path class="ln back" d="M{ax + aw:.1f} {y1:.1f} H{gx:.1f} V{y2:.1f} H{bx + bw + 7:.1f}"/>'
                         f'<path class="ah" d="M{bx + bw + 8:.1f} {y2 - 4.5:.1f} L{bx + bw + 8:.1f} {y2 + 4.5:.1f} L{bx + bw:.1f} {y2:.1f} Z"/>')
            if label:
                parts.append(f'<text class="st" x="{gx - 4:.1f}" y="{min(y1, y2) - 6:.1f}" text-anchor="end">'
                             f'{esc(_wrap(label, 24, 1)[0])}<title>{esc(label)}</title></text>')
    for s in steps:
        x, y, w, h = pos[s["id"]]
        _, name, eq = dims[s["id"]]
        texts = [f'<text class="tag" x="{x + 12:.1f}" y="{y + 18:.1f}">{esc(s["id"])}</text>']
        ty = y + 36
        for line in name:
            texts.append(f'<text class="nm" x="{x + 12:.1f}" y="{ty:.1f}">{esc(line)}</text>')
            ty += 16
        ty += 4
        for line in eq:
            texts.append(f'<text class="eq" x="{x + 12:.1f}" y="{ty:.1f}">{esc(line)}</text>')
            ty += 14
        parts.append(f'<g><rect class="box" x="{x:.1f}" y="{y:.1f}" width="{w}" height="{h}" rx="4"/>{"".join(texts)}</g>')
    summary = "; ".join(f'{s["id"]} {s.get("name", "")}' for s in steps)
    return (f'<div class="pfdwrap"><svg class="pfd" viewBox="0 0 {width:.0f} {height:.0f}" width="{width:.0f}" '
            f'role="img" aria-label="Process: {esc(summary)}">{"".join(parts)}</svg></div>')


def _steps_table(card) -> str:
    steps = [s for s in (card.get("process_steps") or []) if isinstance(s, dict) and s.get("id")]
    try:
        edges = technology_records.edges({"process_steps": steps})
    except Exception:
        edges = []
    rows = []
    for s in steps:
        outs = [f"{b}" + (f" ({lbl})" if lbl else "") for a, b, lbl in edges if a == s["id"]]
        rows.append(f'<tr><td class="num"><code>{esc(s["id"])}</code></td><td>{esc(s.get("name"))}</td>'
                    f'<td class="muted">{esc(", ".join(str(e) for e in s.get("equipment") or []) or "—")}</td>'
                    f'<td class="muted">{esc("; ".join(outs) or "—")}</td></tr>')
    return ('<details class="steps"><summary>Step list</summary><div class="scroll"><table><thead><tr>'
            '<th>Tag</th><th>Step</th><th>Equipment</th><th>Flows to</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div></details>')


def _figure_schedule(card) -> str:
    rows, n = [], 0
    for kind, figs in (("Performance", card.get("performance") or []), ("Cost", card.get("costs") or [])):
        for f in figs:
            if not isinstance(f, dict):
                continue
            n += 1
            year = f.get("year")
            rows.append(f'<tr><td class="no">{n}</td><td><span class="type">{kind}</span></td><td class="metric">{esc(f.get("metric"))}</td>'
                        f'<td class="v">{esc(_figure_value(f))}</td><td class="num">{esc(year if year is not None else "—")}</td>'
                        f'<td class="basis">{esc(f.get("basis") or "—")}</td><td class="src">{_source_link(f.get("source"), 64)}</td></tr>')
    if not rows:
        return ""
    return ('<div class="scroll"><table class="sched"><thead><tr><th class="no">No.</th><th>Type</th><th>Metric</th>'
            '<th>Value</th><th>Year</th><th>Basis</th><th>Source</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def _hold_block(n: int, gap) -> str:
    reason = str(gap.get("reason") or gap.get("why") or "")
    if gap.get("blocked_by"):
        reason = f"{reason} Blocked by: {gap['blocked_by']}." if reason else f"Blocked by: {gap['blocked_by']}."
    body = [f'<p>{_pill(gap.get("field"))} <b>{esc(gap.get("item") or gap.get("what"))}</b> {_pill(gap.get("reason_code"))}</p>']
    if reason:
        body.append(f'<p class="muted">{esc(reason)}</p>')
    action = gap.get("action") or gap.get("next_action")
    if action:
        body.append(f'<p class="next"><span class="lbl">Next</span> {esc(action)}</p>')
    hints = [w for w in gap.get("where") or [] if isinstance(w, dict) and w.get("hint")]
    if hints:
        body.append("<details><summary>Where to look</summary><ul>" + "".join(
            f'<li>{esc(w["hint"])}' + (f' <span class="muted small">({esc(w["access"])})</span>' if w.get("access") else "")
            + "</li>" for w in hints) + "</ul></details>")
    return f'<div class="hold"><div class="stamp">HOLD<b>{n}</b></div><div>{"".join(body)}</div></div>'


def _link_domain(url, width=44) -> str:
    if not url:
        return "—"
    shown = re.sub(r"^https?://(www\.)?", "", str(url))
    return f'<a href="{esc(url)}">{esc(_trunc(shown, width))}</a>'


def _technology_datasheet(card) -> str:
    trl = card.get("trl") or {}
    low, high = trl.get("low"), trl.get("high")
    trl_text = "—" if low is None or high is None else (f"{low}" if low == high else f"{low}–{high}")
    figures = len(card.get("performance") or []) + len(card.get("costs") or [])
    gaps = card.get("gaps") or []
    sources = card.get("sources") or []
    meta = (("Category", esc(card.get("category") or "—")), ("TRL", esc(trl_text)),
            ("Last reviewed", esc(card.get("last_reviewed") or "—")), ("Figures", str(figures)),
            ("Reference plants", str(len(card.get("reference_plants") or []))), ("Sources", str(len(sources))),
            ("Holds", f'<span class="held">{len(gaps)}</span>' if gaps else "0"))
    apps, equip = card.get("applications") or [], card.get("key_equipment") or []
    use = ""
    if apps or equip:
        cols = []
        if apps:
            cols.append('<div><h3>Applications</h3><ul class="plain">' + "".join(f"<li>{esc(a)}</li>" for a in apps) + "</ul></div>")
        if equip:
            cols.append('<div><h3>Key equipment</h3><ul class="plain">' + "".join(f"<li>{esc(e)}</li>" for e in equip) + "</ul></div>")
        use = f'<div class="two">{"".join(cols)}</div>'
    suppliers = ""
    if card.get("suppliers"):
        rows = "".join(f'<tr><td>{esc(sp.get("name"))}</td><td class="muted">{esc(sp.get("product") or "—")}</td>'
                       f'<td class="src">{_link_domain(sp.get("url"))}</td></tr>' for sp in card["suppliers"])
        suppliers = ('<div class="scroll"><table><thead><tr><th>Supplier</th><th>Product</th>'
                     f'<th>Reference</th></tr></thead><tbody>{rows}</tbody></table></div>')
    adv, lim = card.get("advantages") or [], card.get("limitations") or []
    tradeoffs = ""
    if adv or lim:
        cols = []
        if adv:
            cols.append('<div><h3>Advantages</h3><ul class="plain">' + "".join(f"<li>{esc(a)}</li>" for a in adv) + "</ul></div>")
        if lim:
            cols.append('<div><h3>Limitations</h3><ul class="plain minus">' + "".join(f"<li>{esc(a)}</li>" for a in lim) + "</ul></div>")
        tradeoffs = f'<div class="two">{"".join(cols)}</div>'
    diagram = _process_svg(card)
    return _datasheet(
        f"Technology datasheet · {card.get('id')}", card.get("name") or card.get("id"),
        chips=f'{_sector_badge(card.get("sector"))} {_maturity_badge(card.get("maturity"))}',
        meta=meta,
        notes=(f'Also known as {esc(", ".join(str(a) for a in card["aliases"]))}' if card.get("aliases") else "",
               f'Licence: {esc(card["licence"])}' if card.get("licence") else ""),
        actions=(f'<a class="ghost" href="/compare?ids={urllib.parse.quote(str(card.get("id") or ""), safe="")}">'
                 'Compare with other cards</a>'),
        sections=(("principle", "Principle", f'<p class="principle">{esc(card["principle"])}</p>' if card.get("principle") else ""),
                  ("process", "Process", diagram + _steps_table(card) if diagram else ""),
                  ("use", "Applications and equipment", use),
                  ("figures", "Figures", _figure_schedule(card)),
                  ("plants", "Reference plants", _plants_table(card["reference_plants"]) if card.get("reference_plants") else ""),
                  ("suppliers", "Suppliers", suppliers),
                  ("tradeoffs", "Advantages and limitations", tradeoffs),
                  ("holds", "Holds", _holds(gaps)),
                  ("sources", "Sources", _record_sources(sources))))


# Search results as register tables, one per kind: (title, columns, row renderer).
def _reg_name(href, name, sub="") -> str:
    link = f'<a href="{href}">{esc(name)}</a>' if href else esc(name)
    return f'<td class="name">{link}{f"<span class=sub>{esc(sub)}</span>" if sub else ""}</td>'


def _result_rows(kind, hits) -> str:
    out = []
    for h in hits:
        ref = str(h.get("ref") or h.get("id") or "")
        name = h.get("name") or h.get("title") or ref
        if kind == "technology":
            out.append("<tr>" + _reg_name(f"/technologies/{esc(ref)}", name, h.get("category") or "")
                       + f"<td>{_maturity_badge(h.get('maturity'))}</td><td>{_sector_badge(h.get('sector'))}</td></tr>")
        elif kind == "vendor":
            out.append("<tr>" + _reg_name(f"/vendors?id={urllib.parse.quote(ref, safe='')}", name,
                                          ("Supplies " + ", ".join(h["technologies"])) if h.get("technologies") else "")
                       + f"<td class=\"muted\">{esc(h.get('country') or '—')}</td><td>{_pill(', '.join(h.get('roles') or []))}</td></tr>")
        elif kind == "equipment":
            out.append("<tr>" + _reg_name(f"/equipment?id={urllib.parse.quote(ref, safe='')}", name,
                                          ("Vendors: " + ", ".join(h["vendors"])) if h.get("vendors") else "")
                       + f"<td class=\"muted\">{esc(h.get('equipment_type') or '—')}</td><td></td></tr>")
        elif kind == "project":
            out.append("<tr>" + _reg_name(f"/projects?q={urllib.parse.quote(str(name), safe='')}", name, h.get("location") or "")
                       + f"<td>{_pill(h.get('status'))}</td><td class=\"muted\">{esc(h.get('country') or '—')}</td></tr>")
        elif kind == "product":
            out.append("<tr>" + _reg_name(f"/products?id={urllib.parse.quote(ref, safe='')}", name,
                                          ("Specs: " + ", ".join(h["spec_metrics"])) if h.get("spec_metrics") else "")
                       + f"<td class=\"muted\">{esc(h.get('manufacturer') or '—')}</td><td>{_pill(h.get('product_type'))}</td></tr>")
        elif kind == "drawing":
            url = str(h.get("url") or "")
            href = esc(url) if url.startswith("http") else ""
            out.append("<tr>" + _reg_name(href, name) + f"<td>{_pill(h.get('diagram_type'))}</td>"
                       f"<td class=\"muted\">{esc(h.get('publisher') or '—')}</td></tr>")
        elif kind == "material":
            out.append("<tr>" + _reg_name(f"/materials?id={urllib.parse.quote(ref, safe='')}", name,
                                          ("Applications: " + ", ".join(h["applications"])) if h.get("applications") else "")
                       + f"<td>{_pill(h.get('material_category'))}</td><td></td></tr>")
        elif kind == "source":
            ref = str(h.get("ref") or h.get("source_id") or "")
            out.append("<tr>" + _reg_name(f"/sources/{esc(ref)}", name)
                       + f"<td>{_badge(h.get('licence'))}</td><td>{_badge(h.get('reuse_level'))}</td></tr>")
    return "".join(out)


def _passages(hits) -> str:
    items = []
    for h in hits:
        ref = str(h.get("ref") or "")
        links = f'<a href="/documents?path={urllib.parse.quote(ref.split("#")[0], safe="")}">Open document</a>'
        if h.get("source_id"):
            links += f' · <a href="/sources/{esc(h["source_id"])}">Source record</a>'
        items.append(f'<li><span class="t">{esc(h.get("title"))}</span> {_badge(h.get("licence"))} {_badge(h.get("reuse_level"))}'
                     + (f'<p class="snippet">{esc(_trunc(h.get("snippet"), 420))}</p>' if h.get("snippet") else "")
                     + f'<span class="small">{links}</span></li>')
    return f'<ol class="passages">{"".join(items)}</ol>'


def _plants_table(plants) -> str:
    rows = "".join(
        f"<tr><td>{esc(p.get('name'))}</td><td>{esc(p.get('country') or '—')}</td>"
        f"<td>{esc(p.get('capacity') or '—')}</td><td>{esc(p.get('status') or '—')}</td>"
        f"<td>{esc(p.get('year') if p.get('year') is not None else '—')}</td>"
        f"<td>{_source_link(p.get('source'))}</td></tr>" for p in plants)
    return ('<div class="scroll"><table><thead><tr><th>Name</th><th>Country</th><th>Capacity</th><th>Status</th>'
            f'<th>Year</th><th>Source</th></tr></thead><tbody>{rows}</tbody></table></div>')


def _gap_block(gap) -> str:
    head = f"{_badge(gap.get('field'))} <b>{esc(gap.get('item'))}</b> {_pill(gap.get('reason_code'))}"
    reason = str(gap.get("reason") or "")
    if gap.get("blocked_by"):
        reason = f"{reason} Blocked by: {gap['blocked_by']}." if reason else f"Blocked by: {gap['blocked_by']}."
    parts = [f"<p>{head}</p>"]
    if reason:
        parts.append(f'<p class="muted">{esc(reason)}</p>')
    if gap.get("action"):
        parts.append(f"<p>Next: {esc(gap['action'])}</p>")
    hints = [w.get("hint") for w in gap.get("where") or [] if isinstance(w, dict) and w.get("hint")]
    if hints:
        parts.append("<details><summary>where to look</summary><ul>"
                     + "".join(f"<li>{esc(h)}</li>" for h in hints) + "</ul></details>")
    return '<div class="gap">' + "".join(parts) + "</div>"


def _sql_console(sql, max_rows) -> str:
    buttons = "".join(
        f'<button type="button" class="example" onclick="{esc(_fill_js(query))}">{esc(label)}</button> '
        for label, query in SQL_EXAMPLES)
    return (_pg_head("SQL console", "One read-only <code>SELECT</code> or <code>WITH</code> statement against schema "
                                    "<code>og</code>, at most 500 rows. It runs as a read-only role with a 15-second limit, "
                                    "so it cannot change anything.")
            + '<form method="post" action="/database/sql">'
            f'<textarea id="sql" class="sqlbox" name="sql" rows="6" aria-label="SQL statement" '
            f'placeholder="One SELECT statement — no semicolon, no comments">{esc(sql)}</textarea>'
            '<div class="toolbar" style="margin-top:10px">'
            f'<label class="muted" style="display:inline-flex;align-items:center;gap:6px">Max rows <input type="number" '
            f'name="max_rows" value="{int(max_rows)}" min="1" max="500" style="width:5.5rem"></label>'
            '<button type="submit">Run</button>'
            f'<span class="small muted">Examples:</span> {buttons}</div></form>')

def _fill_js(query) -> str:
    # esc() escapes the double quotes; the HTML parser decodes them back into the JS the browser runs.
    return 'document.getElementById("sql").value = ' + json.dumps(query)


def _sql_result(result) -> str:
    columns = result.get("columns") or []
    rows = result.get("rows") or []
    head = "".join(f"<th>{esc(c)}</th>" for c in columns)
    body = "".join("<tr>" + "".join(f'<td>{esc(v)}</td>' if v is not None else '<td class="null">null</td>'
                                    for v in row) + "</tr>" for row in rows)
    count = result.get("rowcount", len(rows))
    note = f'<b>{count} row{"" if count == 1 else "s"}</b> · {len(columns)} column{"" if len(columns) == 1 else "s"}'
    if result.get("truncated"):
        note += ' <span class="pill warn">truncated at the row limit</span>'
    return (f'<div class="resulthead">{note}</div>'
            f'<div class="scroll tall"><table class="reg sql"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')

def _hybrid_row(n, hit) -> str:
    ref, kind = str(hit.get("ref") or ""), str(hit.get("kind") or "")
    quoted = urllib.parse.quote(ref, safe="")
    href = {"technology": f"/technologies/{quoted}", "source": f"/sources/{quoted}",
            "vendor": f"/vendors?id={quoted}", "equipment": f"/equipment?id={quoted}",
            "product": f"/products?id={quoted}", "material": f"/materials?id={quoted}",
            "drawing": f"/drawings?id={quoted}",
            "chunk": f'/documents?path={urllib.parse.quote(ref.split("#")[0], safe="")}'}.get(kind, "")
    try:
        score = f"{float(hit.get('score')):.4f}"
    except (TypeError, ValueError):
        score = esc(hit.get("score"))
    return (f'<tr><td class="no">{n}</td>' + _reg_name(href, hit.get("title") or ref, ref)
            + f'<td>{_pill("passage" if kind == "chunk" else kind)}</td><td class="n">{score}</td></tr>')

def _coverage_queue():
    """Supplier names on technology cards that no vendor directory record answers to, by sector,
    read from the catalog files. The Postgres-backed read lives in pg.coverage_queue; the classifier
    is shared (vendors.coverage_queue, same rules as tools/build.py)."""
    try:
        import technologies
        cards = technologies.load_cards()
        records = vendor_records.load_vendors()
    except OSError:
        return [], []
    return vendor_records.coverage_queue(cards, records)

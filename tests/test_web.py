"""Web interface: the hilir bearer gate and role resolution, each page answering from the built
index, in-process. The verifier and the account store are stubbed — no database, no real JWKS."""
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "agent"))
starlette_testclient = pytest.importorskip("starlette.testclient")
server = pytest.importorskip("server")
import userstore  # noqa: E402
import library  # noqa: E402
import web  # noqa: E402

ADMIN_TOKEN = "ad." + "p" * 40 + "." + "s" * 40   # three segments, matched by the stub verifier
USER_TOKEN = "us." + "p" * 40 + "." + "s" * 40
GHOST_TOKEN = "gh." + "p" * 40 + "." + "s" * 40   # verifies, but no account row (fail-closed)

ACCOUNTS = {
    "admin@example.com": {"email": "admin@example.com", "name": "Ada", "hash": "", "role": "admin"},
    "bob@example.com": {"email": "bob@example.com", "name": "Bob", "hash": "", "role": "user"},
}


class StubAuth:
    """verify/identity keyed by token, like the real verifier's per-token identity cache."""

    def __init__(self):
        self._emails = {ADMIN_TOKEN: "admin@example.com", USER_TOKEN: "bob@example.com",
                        GHOST_TOKEN: "ghost@example.com"}

    def verify(self, token):
        return {"sub": "user-1"} if token in self._emails else None

    def identity(self, token):
        email = self._emails.get(token)
        return {"email": email} if email else None


@pytest.fixture(autouse=True)
def stub_auth_and_store(monkeypatch):
    stub = StubAuth()
    monkeypatch.setattr(server, "hilir_auth", stub)
    monkeypatch.setattr(web, "hilir_auth", stub)
    monkeypatch.setattr(userstore, "accounts", lambda: dict(ACCOUNTS))
    monkeypatch.setattr(userstore, "configured", lambda: True)
    # never touch a real database connection from page renders
    monkeypatch.setattr(userstore, "record", lambda *a, **k: None)
    monkeypatch.setattr(userstore, "analytics",
                        lambda: {"days": [], "top": [], "events_total": 0})
    return stub


@pytest.fixture(scope="module")
def c():
    # https base_url so Secure cookies would be stored and sent (the transport does no real TLS)
    with starlette_testclient.TestClient(server.http_app(), base_url="https://testserver") as client:
        yield client


def admin(c):
    c.headers["authorization"] = f"Bearer {ADMIN_TOKEN}"
    return c


def test_filters_cover_every_taxonomy_code():
    sectors, disciplines, regions = library.taxonomy_axes()
    assert set(web.SECTOR_SELECT) == set(sectors)
    assert set(web.DISCIPLINE_SELECT) == set(disciplines)
    assert set(web.REGION_SELECT) == set(regions)
    assert set(web.CODE_OPTIONS[1:]) >= {(c, c) for c in sectors + disciplines}


def test_home_gates_the_site(c):
    r = c.get("/", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].startswith("/login?next=")


def test_pages_answer_with_a_bearer(c):
    admin(c)
    for path in ("/", "/technologies", "/vendors", "/register", "/sources", "/gaps", "/account",
                 "/products", "/drawings", "/materials", "/projects"):
        assert c.get(path).status_code == 200, path
    search = c.get("/search", params={"q": "hydrogen"})
    assert search.status_code == 200 and ("/technologies/" in search.text or "/documents?path=" in search.text
                                          or "/sources/" in search.text)
    for path in ("/products", "/drawings", "/materials"):
        assert f'href="{path}"' in c.get("/").text, f"{path} is not linked from the home page"
    assert 'value="product"' in c.get("/search").text
    assert 'value="drawing"' in c.get("/search").text
    assert 'value="material"' in c.get("/search").text


def test_documents_index_and_restricted_viewer(c):
    """/documents without a path is the menu's index (no Bad request, 2026-11-09); restricted
    documents are listed and their viewer shows metadata + source url but never the body."""
    admin(c)
    index = c.get("/documents")
    assert index.status_code == 200 and "documents?path=" in index.text
    # find a restricted doc in the baked index (the container build owns the corpus; here the
    # SQLite fallback runs against build/library.db)
    import json as _json
    import library as _lib
    db = _lib.connect()
    restricted = None
    for dpath, srec in db.execute("SELECT d.path, s.record FROM docs d JOIN sources s ON s.id = d.source_id"):
        meta = _lib.read_document(_lib.ROOT / dpath)[0] if (_lib.ROOT / dpath).exists() else {}
        # doc-level restriction wins (a source-level restriction with an open doc meta stays open)
        if meta.get("reuse_level", _json.loads(srec).get("reuse_level")) == "full-text-restricted":
            restricted = dpath
            break
    assert restricted, "no full-text-restricted doc in the baked index to test with"
    view = c.get("/documents", params={"path": restricted})
    assert view.status_code == 200
    assert "Source url:" in view.text and "full text is not served" in view.text
    assert '<pre class="doc">' not in view.text, "restricted body leaked into the viewer"


def test_token_without_an_account_row_is_refused(c):
    """The token proves who; the store decides the role. No row = no access (fail-closed),
    and a 403 page — never a redirect to /login, which would loop forever: Access silently
    re-issues the same valid identity every time (Safari's too-many-redirects, 2026-11-07)."""
    c.headers["authorization"] = f"Bearer {GHOST_TOKEN}"
    r = c.get("/technologies", follow_redirects=False)
    assert r.status_code == 403
    assert "location" not in r.headers  # the anti-loop contract: no /login bounce
    assert "not registered" in r.text


def test_invalid_token_still_redirects_to_login(c):
    """No (or a bad) token is the anonymous case: the standard sign-in flow applies."""
    c.headers.pop("authorization", None)  # the client is module-scoped; clear leaked headers
    r = c.get("/technologies", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].startswith("/login?next=")
    c.headers["authorization"] = "Bearer not.a.jwt"
    r = c.get("/technologies", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].startswith("/login?next=")


def test_admin_gating(c):
    c.headers["authorization"] = f"Bearer {USER_TOKEN}"
    assert c.get("/admin").status_code == 403
    admin(c)
    page = c.get("/admin")
    assert page.status_code == 200 and "Add an account" in page.text
    # step 3: the key machinery is gone from the page as well
    assert "API keys" not in page.text and "library key" not in page.text


def test_create_account_without_store_answers_400(c, monkeypatch):
    admin(c)
    monkeypatch.setattr(userstore, "configured", lambda: False)
    r = c.post("/admin/accounts", data={"email": "new@example.com", "name": "New", "role": "user"})
    assert r.status_code == 400 and "USER_STORE_URL" in r.text


def test_account_page_shows_identity_only(c):
    admin(c)
    page = c.get("/account")
    assert page.status_code == 200 and "admin@example.com" in page.text and "Role" in page.text
    assert "API keys" not in page.text


def test_search_escapes_html(c):
    admin(c)
    page = c.get("/search", params={"q": "<script>alert(1)</script>"})
    assert page.status_code == 200 and "<script>alert" not in page.text


def test_vendors_page_lists_records_and_filters(c):
    admin(c)
    page = c.get("/vendors")
    assert page.status_code == 200 and "vendor records" in page.text and "Coverage queue" in page.text
    assert "Wärtsilä" in page.text


def test_database_pages_answer_unconfigured(c, monkeypatch):
    admin(c)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    for path in ("/database", "/database/map", "/database/graph"):
        page = c.get(path)
        assert page.status_code == 200 and "Postgres layer not configured" in page.text


def test_graph_json_endpoints_need_the_database(c, monkeypatch):
    admin(c)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    for path in ("/database/graph/overview.json", "/database/graph/nodes.json?q=co2",
                 "/database/graph/neighborhood.json?id=technology:ccs-cryogenic",
                 "/database/graph/center.json?kind=vendor"):
        r = c.get(path)
        assert r.status_code == 503 and "not configured" in r.json()["error"]


def test_missing_card_and_source_are_404(c):
    admin(c)
    assert c.get("/technologies/no-such-card").status_code == 404
    assert c.get("/sources/no-such-source").status_code == 404


def test_is_web_path():
    assert web.is_web_path("/") and web.is_web_path("/technologies/x") and web.is_web_path("/database/sql")
    # /login and /logout are the edge's now — the container neither serves nor exempts them
    assert not any(web.is_web_path(p) for p in ("/api/stats", "/mcp", "/api", "/login", "/logout", "/technologiesx"))


def test_database_down_shows_fallback_notice(c, monkeypatch):
    """R5: when the configured database is unreachable, pages say so instead of failing silently
    (the SQLite fallback still renders, and the notice tells the reader it may be stale)."""
    def boom(*a, **k):
        raise web.pg.DatabaseError("connection refused (test)")
    admin(c)
    monkeypatch.setattr(web.pg, "configured", lambda: True)
    monkeypatch.setattr(web.pg, "library_stats", boom)
    r = c.get("/")
    assert r.status_code == 200 and "unreachable" in r.text


def test_compare_page_renders_side_by_side(c):
    admin(c)
    r = c.get("/compare", params={"ids": "ele-transformers,rot-heat-exchangers"})
    assert r.status_code == 200
    assert "Side by side" in r.text
    assert "Power and distribution transformers" in r.text
    assert "heat exchangers" in r.text.lower()
    solo = c.get("/compare", params={"ids": "ele-transformers"})
    assert solo.status_code == 200 and "at least two" in solo.text


def test_export_csv_answers_and_sets_download(c):
    technologies = c.get("/export", params={"kind": "technologies"})
    assert technologies.status_code == 200
    assert technologies.headers["content-type"].startswith("text/csv")
    assert "attachment" in technologies.headers.get("content-disposition", "")
    assert technologies.text.splitlines()[0].startswith("id,name,sector")
    vendors = c.get("/export", params={"kind": "vendors"})
    assert vendors.status_code == 200 and vendors.text.splitlines()[0].startswith("id,name,country")
    assert c.get("/export", params={"kind": "nope"}).status_code == 400


def test_api_reference_lists_endpoints(c):
    r = c.get("/database/api")
    assert r.status_code == 200
    assert "/api/stats" in r.text and "/api/search" in r.text


def test_search_form_has_discipline_and_region_filters(c):
    r = c.get("/search", params={"q": "boiler", "discipline": "ELE", "region": "sea"})
    assert r.status_code == 200
    assert 'name="discipline"' in r.text and 'name="region"' in r.text


def test_glossary_page_lists_terms_and_links_cards(c):
    r = c.get("/glossary")
    assert r.status_code == 200
    assert "HRSG" in r.text and "terms" in r.text
    filtered = c.get("/glossary", params={"q": "compressor"})
    assert filtered.status_code == 200


def test_standards_page_lists_and_filters(c):
    r = c.get("/standards")
    assert r.status_code == 200
    assert "IEC 61511" in r.text and "API 610" in r.text
    iec = c.get("/standards", params={"org": "IEC"})
    assert iec.status_code == 200 and "API 610" not in iec.text
    search = c.get("/standards", params={"q": "pumps"})
    assert search.status_code == 200


def test_gaps_page_shows_register_entries_without_a_card(c, monkeypatch):
    # these rows were filtered out of /gaps while it passed include_no_card=False, which hid the
    # library's biggest structural hole from the only page meant to show it.
    # admin(c) explicitly: the client is module-scoped, so this test must not depend on whichever
    # header an earlier test happened to leave behind (it 401'd when run alone).
    # The live register now has no uncovered entries, so the synthetic row keeps the guard alive.
    admin(c)
    row = {"card": None, "technology": "Synthetic uncovered", "sector": "PWR", "field": "costs",
           "item": "synthetic item", "reason_code": "no_card_yet", "reason": "synthetic reason",
           "where": [], "action": "synthetic action", "blocked_by": None}

    def fake_list_gaps(sector=None, field=None, reason_code=None, include_no_card=False, db=None):
        return [] if field and field != row["field"] else [row]

    monkeypatch.setattr(library, "list_gaps", fake_list_gaps)
    r = c.get("/gaps")
    assert r.status_code == 200
    assert "register entries with no card" in r.text
    assert 'class="pill warn">no card' in r.text
    only = c.get("/gaps", params={"field": "card"})
    assert only.status_code == 200
    assert "gaps — 0 on cards" in only.text


def test_register_marks_and_filters_entries_without_a_card(c, monkeypatch):
    entry = {"code": "PWR", "area": "Grid", "name": "Synthetic uncovered",
             "maturity": "commercial", "examples": "nobody"}
    entries = [dict(entry, card=None), dict(entry, name="Synthetic covered", card="idc-grid-interaction")]
    monkeypatch.setattr(server, "list_technology_register", lambda *a, **k: list(entries))
    r = c.get("/register", params={"card": "no"})
    assert r.status_code == 200
    assert 'name="card"' in r.text
    assert 'class="pill warn">no card' in r.text
    assert "with no card" in r.text
    covered = c.get("/register", params={"card": "yes"})
    assert covered.status_code == 200
    assert 'class="pill warn">no card' not in covered.text


def test_sources_page_shows_document_coverage(c):
    r = c.get("/sources")
    assert r.status_code == 200
    assert "<th>Docs</th>" in r.text and "with documents" in r.text
    assert 'name="docs"' in r.text


# --- document-set redesign (2026-12-10): datasheet card, register search, index home ---

def test_card_draws_its_own_process_diagram(c):
    """The block diagram is server-drawn SVG from the card's steps: no CDN script (estate rule:
    no external requests), and it renders even when the browser is offline."""
    admin(c)
    page = c.get("/technologies/ccs-cryogenic")
    assert page.status_code == 200
    assert '<svg class="pfd"' in page.text and ">FG</text>" in page.text and ">PUMP</text>" in page.text
    assert "liquid CO2" in page.text  # stream label
    assert "cdn.jsdelivr" not in page.text and "mermaid" not in page.text.lower()
    assert 'id="figures"' in page.text and "Technology datasheet" in page.text


def test_card_gaps_render_as_hold_notes(c):
    admin(c)
    page = c.get("/technologies/ups-seismic-acquisition")
    assert page.status_code == 200
    assert 'class="hold"' in page.text and "HOLD<b>1</b>" in page.text and 'id="holds"' in page.text


def test_home_shows_counts_not_backend_fields(c):
    admin(c)
    page = c.get("/")
    assert page.status_code == 200
    # the stats dict's text fields (backend, note, fallback_reason) are not statistics
    assert "sqlite-fallback" not in page.text.lower() and "fallback_reason" not in page.text
    for code in web.SECTOR_SELECT + web.DISCIPLINE_SELECT:
        assert f'href="/technologies?sector={code}"' in page.text, code
    assert page.text.count('name="q"') == 1  # one search on the home page, not two


def test_search_hides_agent_hints(c):
    admin(c)
    page = c.get("/search", params={"q": "carbon capture"})
    assert page.status_code == 200 and 'class="reg"' in page.text
    assert "Call get_technology" not in page.text


def test_process_svg_handles_recycles_skips_and_bad_steps():
    card = {"process_steps": [
        {"id": "A", "name": "Feed", "to": ["B", "C"]},
        {"id": "B", "name": "React", "equipment": ["reactor"]},
        {"id": "C", "name": "Separate", "to": ["A", "D"], "streams": {"A": "recycle"}},
        {"id": "D", "name": "Product", "to": []},
        {"name": "no id — ignored"}, "not a dict"]}
    svg = web._process_svg(card)
    assert svg.startswith('<div class="pfdwrap"><svg class="pfd"')
    assert 'class="ln back"' in svg and "recycle" in svg  # C -> A drawn dashed through the gutter
    assert ">D</text>" in svg and "no id" not in svg
    assert web._process_svg({"process_steps": []}) == ""


def test_every_rail_link_answers(c):
    admin(c)
    for _, links in web.RAIL_GROUPS:
        for _, href in links:
            assert c.get(href).status_code == 200, href


def test_every_page_carries_the_estate_theme_selector(c):
    """Auto / Light / Dark (2026-12-10): the hilir.theme cookie on .hilir.app is shared with
    www.hilir.app and Access; the head script applies it before first paint."""
    admin(c)
    page = c.get("/technologies/ccs-cryogenic").text
    head = page.split("</head>")[0]
    assert web.THEME_HEAD in head and head.index(web.THEME_HEAD) < head.index("<style>")
    for mode in ("auto", "light", "dark"):
        assert f'data-theme-set="{mode}"' in page
    assert "color-scheme: light dark;" in web.CSS and "@media (prefers-color-scheme" not in web.CSS
    assert ':root[data-theme="dark"]' in web.CSS


# --- phase 2 (2026-12-10): register lists, record datasheets ---

def test_list_pages_are_register_tables(c):
    admin(c)
    for path in ("/technologies", "/vendors", "/equipment", "/products", "/materials", "/drawings",
                 "/projects", "/register", "/sources", "/standards", "/glossary", "/documents"):
        page = c.get(path)
        assert page.status_code == 200 and 'class="reg"' in page.text and 'class="pg-head"' in page.text, path


def test_equipment_record_is_a_datasheet_with_holds(c):
    admin(c)
    page = c.get("/equipment", params={"id": "air-preheater-boiler"})
    assert page.status_code == 200
    assert "Equipment datasheet · air-preheater-boiler" in page.text
    assert 'id="specs"' in page.text and 'class="sched"' in page.text
    assert 'class="hold"' in page.text  # the record's gaps (what / why / next_action) as HOLD notes
    assert c.get("/equipment", params={"id": "no-such-equipment"}).status_code == 404


def test_product_material_and_source_records_are_datasheets(c):
    admin(c)
    product = c.get("/products", params={"id": "aerzen-aerzener-maschinenfabrik-gmbh-germany-high-pressure-gas-booster-serie"})
    assert product.status_code == 200 and "Product datasheet ·" in product.text and 'id="specs"' in product.text
    material = c.get("/materials", params={"id": "dcp-mat-diesel-oxidation-catalyst-and-diesel-particulate-f"})
    assert material.status_code == 200 and "Material datasheet ·" in material.text
    source = c.get("/sources/retro-sec-gov-dex13-htm-5fe6dc1")
    assert source.status_code == 200 and "Source record ·" in source.text and 'id="use"' in source.text
    for path, params in (("/products", {"id": "nope"}), ("/materials", {"id": "nope"})):
        assert c.get(path, params=params).status_code == 404


# --- phase 3 (2026-12-10): the database pages, rendered with a stubbed Postgres layer ---

@pytest.fixture
def fake_pg(monkeypatch):
    monkeypatch.setattr(web.pg, "configured", lambda: True)
    monkeypatch.setattr(web.pg, "counts", lambda: {"technology": 409, "node": 10371, "edge": 38134})
    overview = {"kinds": [{"kind": "technology", "n": 409}, {"kind": "material", "n": 252}],
                "rels": [{"rel": "similar_to", "n": 2045}],
                "pairs": [{"src_kind": "technology", "dst_kind": "material", "rel": "similar_to", "n": 12}]}
    monkeypatch.setattr(web.pg, "graph_overview", lambda: overview)
    monkeypatch.setattr(web.pg, "graph_neighbors", lambda node, depth=1, rels=None: [
        {"node_id": "sector:CCS", "kind": "sector", "label": "CCUS", "depth": 1, "via": ["in_sector"]}])
    monkeypatch.setattr(web.pg, "hybrid_search", lambda q, k=10, qvec=None, *a, **kw: [
        {"kind": "technology", "ref": "ccs-cryogenic", "title": "Cryogenic capture", "score": 0.021311475409836064},
        {"kind": "chunk", "ref": "corpus/netl/x.md#3", "title": "NETL compendium", "score": 0.02}])
    monkeypatch.setattr(web.pg, "run_sql", lambda sql, max_rows=100: {
        "columns": ["id", "note"], "rows": [["a", None], ["b", "x"]], "rowcount": 2, "truncated": False})


def test_database_pages_render_with_data(c, fake_pg):
    admin(c)
    overview = c.get("/database").text
    assert "Technology cards" in overview and "10,371" in overview and 'class="reg"' in overview
    sql = c.get("/database/sql", params={"sql": "SELECT 1"}).text
    assert "2 rows" in sql and 'class="null">null' in sql and 'class="scroll tall"' in sql
    search = c.get("/database/search", params={"q": "capture"}).text
    assert 'href="/technologies/ccs-cryogenic"' in search and "0.0213" in search and "0.021311475" not in search
    assert 'href="/documents?path=corpus%2Fnetl%2Fx.md"' in search and ">passage<" in search
    graph = c.get("/database/graph").text
    assert 'class="rels"' in graph and "all 20 followed" in graph and "CCUS" in graph
    atlas = c.get("/database/map").text
    assert "10,371" not in atlas and "661 nodes in 2 kinds" in atlas and "mapstats" not in atlas
    api = c.get("/database/api").text
    assert 'class="tabs"' in api  # the API reference keeps the database tab row


def test_canvas_scripts_follow_the_theme():
    """The graph canvases read the theme tokens through a probe element (custom properties read back
    unresolved as light-dark(...), which a canvas cannot parse) and never append a hex alpha to a colour."""
    for js in (web.GRAPH_JS, web.ATLAS_JS):
        assert "#0b1622" not in js and "#dbe6f2" not in js
        assert 'probe.style.color = "var(" + n + ")"' in js and "MutationObserver(readPal)" in js
    assert '+ "26"' not in web.ATLAS_JS
    for kind in ("project", "equipment", "product", "material", "drawing"):
        assert kind in web.KIND_COLORS, kind

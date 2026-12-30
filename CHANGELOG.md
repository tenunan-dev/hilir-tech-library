# Changelog

All notable releases of the library. Versions are calendar-based — `YYYY.MM.DD`, with a `.2`,
`.3`… suffix when a day ships more than one release; a version is cut when a working session
lands in `main`. Categories follow [Keep a Changelog](https://keepachangelog.com/). Session
detail lives in git history; owner decisions are in [docs/DECISIONS.md](docs/DECISIONS.md).


## [2026.12.30.3] — 2026-12-30 — Minimal 2-tool Copilot Studio profile

### Added
- **`POST /mcp/copilot`:** the compact Copilot Studio profile (same bearer / `x-api-key` auth) exposes
  exactly two gateway tools — `techlib_tools` (catalogue of all 32 tools: descriptions, parameter
  summaries, full input schema on request) and `techlib_call({tool, arguments_json})` (validates with
  the tool's own schema and returns its complete result). Every tool and data layer stays reachable;
  the full 32-tool surface remains at `/mcp`. `techlib_call` packages list results as one complete JSON
  content block (not one block per row), verified against the live endpoint; live tools/list returns
  exactly two tools and all 13 sample calls returned HTTP 200 (typically 0.16–0.61 s, first search ~1.2 s).
- Docs, landing datasheet and Access connector/endpoint listing updated for the profile.

## [2026.12.30.2] — 2026-12-30 — All collected text served; concurrent Postgres calls fixed

### Changed
- **Text restriction removed (decision #50):** every collected document — including the 46
  `full-text-restricted` documents — is now exported into the image, loaded into Postgres
  (`document.body` and `chunk`), searched by `hybrid_search_kind` and served by
  `get_document`/`list_documents`/`search`/web. `licence` and `reuse_level` remain recorded labels;
  the agent decides whether the text is useful and a human decides what is published or
  redistributed outside the library. `--include-restricted` is a no-op accepted for compatibility.
- **Concurrent Postgres tool calls:** `agent/pg.py` serialises its shared psycopg connection with a
  re-entrant lock, fixing `transaction commit at the wrong nesting level` under parallel
  `graph_neighbors`/`sql_query`/search calls.
- **Docs and skill:** `MCP`, `ARCHITECTURE`, `POSTGRES`, `DEVELOPMENT`, `USER_GUIDE`,
  `METHODOLOGY`, `DECISIONS` (#50) and the `hilir-techlib` skill state the label-only policy.

## [2026.12.30] — 2026-12-30 — Search latency: persistent query model, query cache, 2 GiB container

### Changed
- **Techlib MCP `search` latency:** the server now keeps one persistent local `fastembed` query model
  per process (warmed at startup) instead of rebuilding the ONNX session on every search, and caches
  query vectors in-process. Live MCP search for the electrolysis query fell from ~1.0–1.4 s warm
  (2–3 s first call) to ~0.47–0.61 s.
- **Container:** `/app/.cache/fastembed` is owned by the runtime user, ONNX threads are bounded to 2,
  and the Leaseweb compose memory limit is raised from 1536 MiB to **2048 MiB** (+512 MiB headroom for
  the ~250 MB persistent model). Image builds seed the gitignored `vendor/fastembed-cache` from
  `/tmp/fastembed_cache` when present so the model warm step is offline.
- **Honest reporting:** `library_stats()` now returns `query_embedder` (local model installed/warmed);
  `search` sets `search_mode: "keyword-only"` when the backend has no vectors **or** the query
  embedding failed. The SQLite fallback passes the database for query embedding, and
  `embed.py --incremental` records the model name in `info('model')` (also `load_embedder()` falls
  back to the default model when vectors exist but the row is missing).
- Docs (`MCP`, `ARCHITECTURE`, `HOSTING`, `DEVELOPMENT`, `POSTGRES`, `USER_GUIDE`, `METHODOLOGY`,
  `RUNTIME-USAGE`, `CURRENT-ARCHITECTURE`) and the `hilir-techlib` skill updated for the local
  persistent query model, `query_embedder`, and the 2 GiB container limit.

## [2026.12.23.2] — 2026-12-23 — Standards publishers: BSI added, ASTM and Malaysian terms checked

### Added
- Source record for BSI Knowledge, the British Standards catalogue; BS 8666 now points to it.

### Changed
- `astm-standards` and `ms-malaysia` are verified, with their terms recorded. ASTM and BSI both forbid putting
  their standards into AI systems, so all three records are `catalog-only`.

## [2026.12.23] — 2026-12-23 — Structural standards and materials; licence-log replay fixed

### Added
- Seventeen standards entries: MS 1525, NFPA 13, EN 12845, MSIG Volume III, MSMA 2nd Edition, BS 8666,
  IEC 60364-5-52, EN 10025-2, EN 206-1, ASTM A36, B209, B221 and A240, MS 146, MS EN 206, the MS EN 1992-1-1
  National Annex and MS 523-3. Bibliographic data only; no clauses, tables or values. The register now holds
  48 entries.
- Nine source records with their terms recorded, all proprietary and `summary-only`: Stahlwerk Thüringen,
  Concise Eurocode 2, Hydro 6061, Kaiser 6061, Outokumpu Supra, Core and global-standards handbook, the CIDB
  Malaysia MS 146 presentation and Southern Steel.
- Six material records, each figure cited to the page it was read from: aluminium 6061-T6, stainless steel
  304/304L and 316/316L, structural steel S235 to S460 (EN 10025-2), concrete classes C20/25 to C50/60, and
  reinforcing steel B500A/B/C (MS 146:2014). Figures that no readable source gave are listed as gaps.

### Fixed
- `tools/apply_verification.py` replayed the whole licence log on every run and reverted 14 records edited
  after their last entry. It now takes the source ids to update; a full replay needs `--all`.
- Four Postgres page checks in `tests/test_render_parity.py` still looked for the markup from before the
  December page redesign: the equipment check failed, and the product, drawing and material checks compared
  empty lists. They now read the current pages and require at least one match.

## [2026.12.11] — 2026-12-11 — Money figures: scale and currency labels corrected (33 records)

### Fixed
- 33 money figures in project `capex` and technology-card `costs` stored a number printed in millions or
  billions under a bare currency unit, so an agent read "226.7 USD" for a US$226.7 m contract. The number
  was right and the label wrong. Only `unit` changed; every value stays as printed:
  - `USD` → `USD million` for $90m (EnQuest Balingian, four records), $226.7m (Bokor CPP), $800m (Kizomba A
    and B FPSOs) and $59m (AMRB TNAG pipeline);
  - `RM` / `MYR` → `RM million`, `RM billion`, `MYR million` or `MYR billion` for RM 5.5 m (DIALOG Tarpon),
    RM 8.62 bn (Murphy Malaysia), RM 139.5 m (Sapura 3000 charter), RM 1 bn and RM 480 m (Brooke SK405B),
    RM 250–300 m (PT-SA/SN-AA topsides), RM 101 m (Patricia/Serendah) and RM 149 m (SA-SA topside);
  - currency: Hai Thach's 64,000,000 was the article's "~$64m" filed as `KRW` (now `USD`); ABB's Bonga
    subsea order of $180m was filed as `KRW million` (now `USD million`).
- Found from 5M Resources while answering an offshore platform cost question; corrected on the owner's word
  (2026-12-11). A scan of every catalog money figure (bare currency unit, a basis printing "m"/"bn", value
  under 100,000; or a KRW unit on a dollar figure) now finds none.

## [2026.12.10.4] — 2026-12-10 — Document-set interface, phase 3 (database pages)

### Changed

- **The six database pages** (overview, SQL console, semantic search, network, atlas, API reference)
  get page heads and register tables like the rest of the library. Overview: row counts with plain
  names, then tables, views, functions and example queries as tables (the "Database views" card grid
  that repeated the tabs is gone). SQL console: toolbar row, results with a sticky header and `null`
  shown as such. Semantic search: numbered results linking every kind to its page (technology,
  source, vendor, equipment, product, material, drawing, passage), kind as a pill, score to four
  decimals. Network: the 20 relation checkboxes fold under **Relations**. API reference keeps the
  database tab row.
- **Network and atlas canvases follow Auto / Light / Dark** (they were hard-coded navy). Labels in
  the network get a halo and skip a spot already taken, so they no longer pile on top of each other.

### Fixed

- Atlas count tiles were hard-coded dark-translucent and unreadable in Light mode (grey boxes, grey
  text); the tiles are gone — the counts live on the overview.
- Five node kinds (project, equipment, product, material, drawing) had no colour of their own.

### Verified

- Reviewed live in the signed-in browser before the change; then rendered locally against graph data
  captured from the live site (read-only GETs), light and dark at 1440 and 400 px: six pages, 200, no
  page errors, no horizontal overflow, canvas background = the theme's `--card` in both modes.
  That check caught two bugs before release: canvas colours read as unresolved `light-dark(...)`
  strings, and a hex alpha appended to an `rgb()` colour.
- `pytest tests/test_server_http.py tests/test_web.py`: 41 passed (two new: the database pages with a
  stubbed Postgres; the canvas scripts' theme handling).

## [2026.12.10.3] — 2026-12-10 — Document-set interface, phase 2 (lists and record datasheets)

### Changed

- **Every list page is a register table** under a page header with its count and one filter bar:
  technology cards, vendors, equipment, products, materials, drawings, projects, register, sources,
  standards, glossary and documents. The remaining `.card` boxes now read as document sections
  (a hairline, not a box); notices keep their frame.
- **Records open as datasheets** on the same frame as the technology card (`_datasheet`):
  equipment (`/equipment?id=`), products, materials and source records — header with the key facts,
  a numbered section index, a specifications schedule (value, basis, source), holds and sources.
  Equipment and product gaps (`what` / `why` / `next_action`) render as HOLD notes too.
- **Equipment, products and materials no longer render every record in full on the list page**
  (the equipment page used to load all 536 records one by one); the list is a table and a record is
  one click away.
- **Compare** shows the side-by-side table right under the slots, before the list of candidates.

### Fixed

- List rows from Postgres and from the fallback index disagree on whether a field is a list or a
  count (`gaps` on equipment rows is an integer); count columns accept both.
- On phones, long filter options (product types, material categories) and long source URLs no longer
  push the page sideways.

### Verified

- `pytest tests/test_server_http.py tests/test_web.py`: 39 passed (three new: register tables on the
  12 list pages; equipment datasheet with HOLD notes and 404 for an unknown id; product, material and
  source datasheets).
- Local render on `build/library.db`: 23 pages answer 200 with no horizontal overflow at 1440×900,
  1024×768 and 400×860.

## [2026.12.10.2] — 2026-12-10 — Auto / Light / Dark theme selector

### Added

- **Theme selector on every page** (top bar; inside the Menu on phones): Auto follows the OS,
  Light or Dark is kept in the estate-wide `hilir.theme` cookie on `.hilir.app`, so the same choice
  applies on www.hilir.app and access.hilir.app. `THEME_HEAD` applies it before first paint (no flash).

### Changed

- Colour tokens are declared once with CSS `light-dark()`; the duplicated `prefers-color-scheme`
  block is gone. Print stays light.

### Verified

- `pytest tests/test_server_http.py tests/test_web.py`: 36 passed (one new theme test).
- In a browser on the local preview: Light applies at once, the cookie is written for a year,
  the choice survives a reload, Auto clears it; no script errors.

## [2026.12.10] — 2026-12-10 — Document-set interface, phase 1 (shell, home, search, technology card)

### Changed

- **Every page renders in a new frame** (`agent/web.py` `_page`): one search box in the top bar and an
  index rail grouped as Technologies · Supply chain · Evidence · Deployment · Database · Account,
  replacing the two-level header whose 15 links wrapped onto two rows (and took ~340 px of a phone
  screen before any content). Below 960 px the rail is a `<details>` Menu — no JavaScript.
- **Technology card = datasheet**: header with category, TRL, last reviewed and counts of figures,
  plants, sources and holds; a sticky numbered section index; the **process drawn as SVG on the
  server** from the card's own steps (`_process_svg`); one **figures schedule** with value, year, basis
  and source for every performance and cost figure; applications/equipment and advantages/limitations
  side by side; **gaps as numbered HOLD notes**.
- **Search results are register tables** grouped by kind with jump links, then passages; the
  agent-facing "Call get_technology for…" hint no longer shows to people.
- **Home**: one search (the header search is suppressed there), card counts per sector and per
  discipline with bars, cards by maturity, and the holdings table.

### Fixed

- The home page printed the stats' text fields (`backend`, `note`, `fallback_reason`, `semantic_search`)
  as giant statistics; only counts are shown now, with a one-line note when the built index answers.
- The "cards by sector and discipline" chart collapsed to one unlabelled bar on the fallback path
  (summary rows carry no sector); counts now come from the cards themselves.
- Block diagrams depended on Mermaid from `cdn.jsdelivr.net` (an external request, against the
  estate rule) and showed as raw code when it did not load; the CDN script is gone.

### Verified

- `pytest tests/test_server_http.py tests/test_web.py`: 35 passed, including six new tests (own SVG
  diagram and no CDN, HOLD notes, home counts, no agent hints, recycle/skip/bad-step layout, every
  rail link answers).
- Local render on `build/library.db` at 1440×900, 1280×720, 1024×768 and 400×860, dark and light: no
  horizontal page overflow.

## [2026.12.09.2] — 2026-12-09 — Runtime usage record and inventory refresh

### Added

- **`docs/RUNTIME-USAGE.md`** — the 2026-12-09 ~06:15 UTC cgroup sample for `techlib-app-1`
  (734 MiB live heap, 1,486 MiB historical peak, no OOM kills) and the ten-app estate table,
  with units corrected to MiB and a 07:17 UTC re-sample addendum: techlib heap 867 MiB with
  `memory.events` `max 0`; `conteng` peak equal to its 2,048 MiB cap with `max 391` throttle
  events and no OOM kills; `tlea-api-1` peak at 98% of cap with `max 0`.

### Changed

- **`docs/HOSTING.md`** — image inventory refreshed from the 2026-12-09 `vps disk` read (root
  44%, 106 GB free; 26 images, 8.177 GB reclaimable) and linked to `RUNTIME-USAGE.md`;
  the techlib `:latest`/`:rollback` pair is unchanged.
- **`README.md`** — docs table gained the `RUNTIME-USAGE.md` row.

### Verified

- Estate totals re-summed from the table rows: 5,713 MiB anon and 21.37% CPU (stated 21.4%);
  every "% of cap" matches its row.
- Live re-sample 07:17–07:18 UTC and `memory.events` read at 07:27 UTC; `vps status`/`health`
  all healthy; reboot-required packages (`dbus`, `libc6`) are owner action — the agent sudo
  allowlist is `vps *` only and has no reboot or upgrade verb.

## [2026.12.09] — 2026-12-09 — No GitHub CI; the Mini PC is the deploy host

### Changed

- **Policy (owner, decision #48)** — no GitHub Actions workflows of any kind; GitHub is code and
  docs storage only, and all builds, tests, verification and deployments run on the Mini PC.
- **`.github/workflows/` removed** (`refresh.yml`, `validate.yml`; `images.yml` had already gone).
- **Docs reconciled to the policy** — `AGENTS.md` (Mini PC heading and the no-CI rule),
  `docs/ARCHITECTURE.md` (automation section), `docs/HOSTING.md`, `docs/DEVELOPMENT.md` §5a,
  `docs/POSTGRES.md` and `docs/MAINTAINER_MANUAL.md` no longer mention GitHub Actions or a
  "mini-pc WSL workstation".

### Verified

- `ls .github/workflows` fails: no workflow files remain.
- Docs-only change; no catalog record, database row or image was touched.

## [2026.12.08] — 2026-12-08 — Deployment and tagging hygiene

### Changed

- **`deploy/local-images.sh`**:
  - a build refuses a dirty worktree (`git status --porcelain`), because the image bakes the whole
    repository; `--dry-run` only warns so it can always print the plan;
  - the image is tagged and labelled with the Git SHA (`org.opencontainers.image.revision`, plus
    `org.opencontainers.image.source`) in addition to `:latest`;
  - the image ships as `docker save | gzip` to a local tar, `scp` to `/tmp` on the box,
    `sha256sum -c` there, `sudo vps load < tar`, then the remote copy is deleted and the local copy
    by an EXIT trap;
  - the script no longer banks or ships a `:rollback` tag. `vps up` on Leaseweb auto-tags the
    outgoing running image, and a stale workstation `:rollback` could overwrite the real revert
    target;
  - `--help` prints the header comment block up to `set -euo pipefail` instead of a fixed line range.
- **Docs** — `AGENTS.md`, `docs/HOSTING.md`, `docs/DEVELOPMENT.md` §5c, `docs/ARCHITECTURE.md` and
  `README.md` updated to the new transfer and rollback behaviour.

### Verified

- `bash -n` passes; `--help` and `--dry-run` run; a real `--build-only` on a dirty tree exits 1
  before any docker command.
- The `scp` → `sha256sum -c` → remote cleanup sequence was exercised with a dummy file on the box.
- No image was built or shipped in this session.

## [2026.12.07.8] — 2026-12-07 — IDC register close-out and gap triage

### Added

- **Seven IDC technology cards**, closing the register hole: fuel-cell power for data centres, district
  heating tie-ins from data centres, battery storage for data centre load smoothing, modular and
  prefabricated data halls, data centre commissioning and integrated systems testing, DCIM and digital
  twins for data centres, and liquid-cooling leak detection and monitoring. Each is sourced, and each
  records what it could not verify as gaps. Cards: 402 → 409; `catalog/index/gaps.md` now reports
  **0 register technologies with no card**.
- **Fluenta vendor record** (Norway, ultrasonic flare gas metering) and the **Tietgenbyen Energy Centre
  (Meta Odense surplus heat)** project record that the district heating card's reference plant links to.

### Changed

- **`blocked_by` on 263 gap rows across 250 cards** for the classes that cannot be closed from open
  sources: 246 accepted TRL rows (no public TRL table), 11 paid-only, 5 owner benchmarks and 2
  date-triggered. `catalog/index/gaps.md` prints a Blockers summary and the MCP/web surfaces show it
  per gap.
- **`hse-flare-management-recovery`** — the supplier "Flare Ventures" was replaced with **Fluenta**:
  no company called Flare Ventures was found, and the fluenta.com page read supports ultrasonic
  flare metering (FGM 160).
- **`dig-osdu`** — the licence gap was closed; the Apache-2.0 licence of the OSDU Data Platform is
  recorded in the card notes.
- **Reference plants** — 11 plants added across 5 cards (ups-subsea-production-systems,
  civ-floating-structures-fpso, civ-offshore-platform-structures, rot-fired-heaters-low-nox-burners,
  hse-nox-control) by linking existing project records.
- **`docs/ROADMAP.md`** — 2.1a vendor tail corrected, 2.2b progress recorded, 2.2d marked closed and
  2.2e re-measured.

### Verified

- Build: 2,375 records valid, 409 technology cards, 1,342 vendor records, 536 equipment records,
  1,096 projects, 458 products, 345 drawings and 252 materials.
- Gap queue: **696 missing inputs on 339 cards; 0 register technologies with no card**.
- Tests: **3,824 passed, 16 skipped**. The two /register and /gaps page tests now inject synthetic
  entries instead of depending on a register entry that has no card, since none remains.
- Live database: 409 technologies; `list_technology_register` returns 417 entries with **0 without a
  card**; `search("fuel cell power for data centres")` and `get_technology("idc-fuel-cell-power")`
  return the new card; the Fluenta vendor is present; the Tietgenbyen project makes 1,096 records.
- Live gate: site **303**, PRM **200**, `POST /mcp` without a token **401**.

### Published

- Postgres reload: **2,375 sources, 253 documents, 11,876 chunks, 409 technology cards, 1,342
  vendors, 417 register entries, 536 equipment classes, 1,096 projects, 458 products, 345 drawings,
  252 materials, 10,371 graph nodes, 36,089 edges and 18,689 vectors**. Data-only: no image change.

## [2026.12.07.7] — 2026-12-07 — Gap-queue triage

### Changed

- **`docs/ROADMAP.md` §2.2e (new)** — the 688 missing inputs were classified from the card files:
  420 chaseable, 245 accepted (no public TRL table), 11 paid-only, 5 owner benchmarks, 2 waiting on
  a date, 2 blocked fetches, 1 conflicting source and 2 resolved rows to close. UPS carries 143 of
  the chaseable rows (71 performance, 45 costs, 24 reference plants), REF 35 and PCH 30.

### Verified

- The classification read all 402 card files and found 688 gap rows, matching the
  `catalog/index/gaps.md` summary line exactly.
- No catalog record, database row or image was changed by this entry.

## [2026.12.07.6] — 2026-12-07 — Roadmap re-measurement

### Changed

- **`docs/ROADMAP.md`** — re-measured the two open items whose figures had gone stale.
  Item 1.2 (document coverage) is unchanged at **27 sources holding 289 documents**
  (`corpus/manifest.jsonl`), but the catalog now holds **2,375 sources**, so **2,348 (98.8%) have
  no document**; the roadmap still said 483 of 510. Item 2.2a (cost fills): `catalog/index/gaps.md`
  now records **688 missing inputs on 332 cards** (243 costs, 257 TRL, 91 reference plants,
  97 other), replacing the 2026-11-16 figure of 275 cost gaps.

### Verified

- Build: 2,375 records valid, 402 technology cards, 1,341 vendors, 536 equipment records,
  1,095 projects, 458 products, 345 drawings, 252 materials; regenerated indexes unchanged
  (`git status` clean after `tools/build.py`).
- Tests: **3,815 passed, 16 skipped**.
- Live gate: site **303**, PRM **200**, `POST /mcp` without a token **401**.
- No catalog record, database row or image was changed by this entry.

## [2026.12.07.5] — 2026-12-07 — Gap classification and image inventory

### Changed

- **`docs/ROADMAP.md` §6** — the four remaining project gaps are recorded as external dependencies
  rather than open work: Drax BECCS FID/cost/schedule, a signed Drax CO2 transport and storage
  agreement, the DESNZ Power BECCS support model, and LNG Canada's Phase 2 completion date. Each stays
  in its record's `gaps` field with a trigger, and no scheduled watch was installed.
- **`docs/HOSTING.md`** — new image inventory and retention subsection. The app holds two tagged
  874 MB images per side (`:latest`, `:rollback`); the Leaseweb pair is protected, the two dangling
  local builds are deletable, and the local `:rollback` is regenerated by `deploy/local-images.sh`.
  Leaseweb holds 52 images in total with 22.33 GB reclaimable across all stacks, none of it techlib.
  `sudo vps disk` is the read-only image view; a full `docker images` census is outside the `vps *`
  sudo allowlist.

### Verified

- Local: `docker images` shows four techlib images — `:latest` `0c69f165904e`, `:rollback`
  `32261166cafe`, and dangling `3d4a2f6f0fcb` and `6deedc3e1292`.
- Leaseweb: `sudo vps disk` shows `:latest` and `:rollback` at 874 MB each, with `techlib-app-1`
  running `0c69f165904e`; the box is 55% full (87 GB free).
- No catalog record, database row or image was changed by this entry.

## [2026.12.07.4] — 2026-12-07 — Drax CfD terms

### Changed

- **Drax Power Station (biomass)** — the last open gap on the station record is closed with primary
  sources. The low-carbon dispatchable CfD was signed with the Low Carbon Contracts Company on
  5 November 2025 for April 2027 to March 2031 at a strike price of **GBP 109.90/MWh (2012 real)** on
  all four biomass units, down from GBP 113/MWh in the February 2025 Heads of Terms because of
  favourable exchange-rate movements. The contract carries a 6 TWh/year generation collar with
  unrestricted merchant generation above it, a maximum 27% load factor on subsidised output and an
  Excess Returns Mechanism. DESNZ estimated about **GBP 470 million a year** for four years in the
  Subsidy of Particular Interest assessment; Ember independently estimates about GBP 460 million a
  year from 2027 against GBP 999 million of total subsidy in 2025. The CfD keeps a BECCS conversion
  option open but contains no BECCS support.

### Published

- Postgres reload: **2,375 sources, 253 documents, 11,876 chunks, 402 technology cards, 1,341
  vendors, 536 equipment classes, 1,095 projects, 458 products, 345 drawings, 252 materials and
  18,680 vectors**. Data-only: no image change.

### Verified

- Build: 2,375 records valid, 1,095 projects. Tests: **3,815 passed, 16 skipped**.
- Live database: `project_row("drax-power-station-biomass")` returns no gaps, the CfD milestone and
  the strike price and annual value in its notes; `project_rows("Drax")` still ranks `drax-beccs`
  and the station first; the `drax-beccs` gaps are unchanged.
- Live gate: site **303**, PRM **200**, `POST /mcp` without a token **401**.

## [2026.12.07.3] — 2026-12-07 — LNG Canada and Drax BECCS gap closure

### Changed

- **LNG Canada** — the Phase 2 tank is now recorded as **225,000 m3**, not a range. VINCI's November
  2026 EPC contract and the October 2014 project description (two 225,000 m3 tanks at full build-out,
  the second built in the build-out) agree, and the Prime Minister's 29 September 2026 release gives
  the same figure; the Major Projects Office page's 255,000 m3 is noted as the outlier. Phase 2
  start-up is recorded as "early 2030s" with no company year, and the IEA tracker's 2031 is labelled
  an assumption. The final Phase 1 cost is recorded as not publicly disclosed (IEEFA, September
  2026), with Coastal GasLink delivered at CAD 14.5 billion against an initial CAD 6.2 billion. The
  three LNG gaps are closed.
- **Drax BECCS** — added the 11 March 2024 non-binding MoU with Viking CCS (Harbour Energy and bp) to
  study a pipeline connection to the southern North Sea and the single-unit 4 Mt CO2/yr figure. The
  transport and storage gap is narrowed to the absence of a signed agreement, and the support gap to
  the Power BECCS business model (not updated since December 2023; the 17 July 2026 government
  response says it is still in development; the CCSA's July 2026 paper reports progress has
  significantly slowed).
- **Docs** — `docs/MCP.md` coverage rows and the `docs/ROADMAP.md` §6 note.

### Published

- Postgres reload: **2,375 sources, 253 documents, 11,876 chunks, 402 technology cards, 1,341
  vendors, 536 equipment classes, 1,095 projects, 458 products, 345 drawings, 252 materials and
  18,680 vectors**. Data-only: no image change.

### Verified

- Build: 2,375 records valid, 1,095 projects. Tests: **3,815 passed, 16 skipped**.
- Live database: `get_project("lng-canada-kitimat")` returns a single 225,000 m3 Phase 2 tank, no
  gaps and the final-cost note; `get_project("drax-beccs")` returns both capacity rows, the Viking
  MoU milestone and the three narrowed gaps; `project_list("LNG Canada")` and `project_list("Drax")`
  rank the expected records first; all 1,095 projects are embedded.
- Live gate: site **303**, PRM **200**, `POST /mcp` without a token **401**.

## [2026.12.07.2] — 2026-12-07 — LNG Canada and Drax BECCS detail

### Added

- **`drax-beccs` project record** — the BECCS retrofit is now a record of its own rather than a gap on
  the station: status **suspended**, about 8 Mt CO2/yr across up to two units, development consent
  granted 16 January 2024, Environment Agency permit variation 14 August 2026, investment paused in
  March 2023, and GBP 47.6 million of development costs impaired in the FY25 results (26 February
  2026). The record keeps three open items: FID/cost/schedule, the CO2 transport and storage route,
  and the carbon-removal support mechanism.
- **LNG Canada detail** — Shell DMR process (`lng-dmr`), the five partner interests (Shell 40%,
  PETRONAS 25%, PetroChina 15%, Mitsubishi 15%, KOGAS 5%), the Phase 2 EPC award to the JGC Fluor
  BC LNG II joint venture and the VINCI tank contract, the announced CAD 33 billion Phase 2
  investment, the CAD 40 billion Phase 1 cost reported at sanction, the MNT Investments tank equity
  option, and expected first LNG in 2031 (IEA tracker assumption; Shell says early 2030s).

### Changed

- **`drax-power-station-biomass`** — the description points to `drax-beccs`; the stale "BECCS status
  unknown" gap is replaced by the CfD strike-price gap.
- **`tools/build.py`** — `project_page` now renders `low`–`high` capacity ranges instead of a blank
  value; this also fixes the generated index for the other project records that use ranges.
- **Docs** — `docs/MCP.md` coverage rows, `docs/ROADMAP.md` §6 note and the README project count.

### Published

- Postgres reload: **2,375 sources, 253 documents, 11,876 chunks, 402 technology cards, 1,341
  vendors, 536 equipment classes, 1,095 projects, 458 products, 345 drawings, 252 materials and
  18,680 vectors**. Data-only: no image change.

### Verified

- Build: 2,375 records valid. Tests: **3,815 passed, 16 skipped**.
- Live database: `project_list("LNG Canada")` returns the record first; `project_list("Drax")` returns
  `drax-beccs` and the station; `get_project("lng-canada-kitimat")` returns `lng-dmr`, the
  225,000–255,000 m3 Phase 2 tank range and both capex entries; all 1,095 projects are embedded.
- Live gate: site **303**, PRM **200**, `POST /mcp` without a token **401**.

## [2026.12.07] — 2026-12-07 — MCP acceptance data and image publish

### Changed

- **`agent/textmatch.py`** — shared word-boundary/token ranking used by both `agent/library.py`
  (SQLite) and `agent/pg.py` (Postgres). The live `list_*` tools now behave like the local ones:
  `urea` no longer matches `bureau`, and `list_drawings(diagram_type="pid")` matches `P&ID`.
- **`agent/pg.py`** — vendor stubs (`"named as a supplier on a page read"`) receive a relevance
  penalty so real licensors and operators rank above sweep placeholders.

### Published

- Postgres reload: **2,375 sources, 253 documents, 11,876 chunks, 18,679 vectors, 402 technology
  cards, 1,341 vendors, 536 equipment classes, 1,094 projects, 458 products, 345 drawings and 252
  materials**.
- Image **`0c69f165904e`** (`sha256:0c69f165904e25ac7f2f7feeb71c140feb57da612d6d74767281749352495bdf`)
  activated; `techlib-app-1` and `hilir-postgres-1` both healthy. The previous image is banked as
  `127.0.0.1:5000/hilir-techlib:rollback`.

### Verified

- Live gate: site **303**, PRM **200**, `POST /mcp` without a token **401**.
- The deployed image carries **81 glossary entries** and **31 standards**; `C3MR` and `NFPA 59A`
  resolve from the image.
- Live database checks: `vendors urea` ranks Casale, CF Industries, Covestro, Koch and Stamicarbon
  above the stubs; `equipment steam` ranks the steam turbine generator first; `drawings pid` returns
  15; `drawings GAS` 20; `drawings CCS` 5; `projects ES` 2; `projects Kimanis` 4.

### Fixed

- The live `techlib.env` is the read-only DSN, and `techlib_owner` does not own the sequences. The
  loader now runs as `postgres` (password in `/mnt/vault/secrets/postgres.env`); the operational
  rule and the idle-`og_mcp_read` lock cleanup are documented in `docs/POSTGRES.md` and
  `docs/DEVELOPMENT.md` §5a.

## [2026.12.06.2] — 2026-12-06 — MCP acceptance fixes: content, ranking and data hygiene

### Added

- **Glossary** — `CCUS`, `C3MR`, `MRV`, `BECCS`, `904L`, `AP-X`, `UASB`, with related card links.
- **Standards** — NFPA 59A (LNG), ASME PTC 46 (plant performance), ASME B31.5 and IIAR 2 (ammonia
  refrigeration).
- **Projects** — LNG Canada, Kitimat (Phase 1 operating; Phase 2 FID 28 September 2026) and Drax
  Power Station (four 645 MW biomass units; BECCS retrofit recorded as a gap, not as operating).
- **Equipment** — steam turbine generator, LNG main cryogenic heat exchanger (MCHE/BAHX) and
  high-pressure CO2 compressor, each with OEM-printed envelopes, vendor model lines and gaps.
- **Materials** — urea-grade 316L (Alleima 3R60), urea-grade 2RE69 (UNS S31050) and 904L
  (UNS N08904). 904L is documented as a severe-acid/chloride grade, **not** a urea-carbamate grade.
- **Costs** — LNG liquefaction capital cost (OIES, USD/tpa) and marginal cost (GECF, USD/MMBtu),
  plus BECCS removal-cost ranges from the IEA (USD/t CO2), each with basis and year.

### Changed

- **`agent/library.py`** — `list_vendors`, `list_equipment`, `list_products`, `list_drawings`,
  `list_materials` and `list_projects` now rank by word-boundary phrase and token coverage instead
  of substring matching. `list_drawings(diagram_type="pid")` also matches records stored as
  `P&ID`/`P&ID` variants. This fixes `urea` matching `bureau` and `P&ID` returning zero.
- **`agent/projects.py`** — the country alias map now covers every code used by the project
  records, so filters such as `ES`, `DE`, `FR` and `CN` resolve to the canonical names.
- **Drawing records** — 20 LNG/FLNG drawings gained `GAS` and 5 amine/SMR drawings gained `CCS`;
  the sector filters now return results instead of zero.
- **Project data** — 456 country values canonicalised (201 distinct values down to 78), with the
  original detail preserved in `location`; 23 duplicate project records merged into their canonical
  records (Kimanis 300 MW, Kimanis Dua, the `ge-` sweep duplicates and Ichthys).
- **Vendor data** — the `GE / GE Energy` stub merged into `ge-vernova`; the Omterra/Siemens Energy
  record now carries the steam-turbine portfolio.
- **README counts** — 1,341 vendors, 536 equipment classes, 1,094 projects, 252 materials.

## [2026.12.06] — 2026-12-06 — documentation: project-engineer search guide and MCP acceptance findings

### Added

- **`docs/MCP.md`** — project-engineer starter queries for CCUS, urea, LNG, biomass and power, the
  search limits measured on the live server (acronyms, typo handling, region/discipline filters,
  `kind="document"`, long `find_figures` phrases), and the coverage gaps an answer must state
  (LNG Canada, Drax, steam turbine/generator, LNG MCHE, CO2 compressor, urea-grade alloys,
  NFPA 59A/ASME PTC 46, LNG/BECCS costs).
- **`docs/USER_GUIDE.md`** — a starter-search table for the same five project types.
- **`docs/ROADMAP.md` §6** — the MCP acceptance follow-up backlog, ordered by user friction.

### Changed

- **`docs/USER_GUIDE.md`** — the refresh note now says manual-only, matching decision #39.
- **`README.md`** — corpus count corrected to 253 collected documents (207 open, 46 restricted);
  the 28 arXiv full texts in `corpus/_inbox/` are staging, not collected.

## [2026.12.05] — 2026-12-05 — the last Neon residue leaves the tree

The data layer moved to `hilir-postgres-1` on 2026-11-29, but the naming, the scaffolding and one
client-visible field still said Neon. Removed.

### Removed

- **`package.json`, `package-lock.json`, `neon.ts`** — `neon init` scaffolding committed on
  2026-10-26 (`b6a67232`). Nothing in the repo, the Workers or CI ever consumed them; the real
  Node packages are `deploy/{backend,frontend,edge,cloudflare}`.
- **`.env.local` and `.neon/`** from the checkout. The file held the Neon **owner** DSN, which the
  vault did not have (it only kept the `og_mcp_read` role in `techlib.env.neon-backup`), so it was
  archived byte-identically to `/mnt/vault/secrets/techlib.env.neon-owner-backup` (mode 600) before
  deletion. The live DSN never came from this file: it is `/mnt/vault/secrets/techlib.env`.

### Changed

- **`agent/api.py`, `agent/server.py`** — the machine-readable backend labels now say `postgres`,
  not `neon`: `/api/version` `layer`, and `library_stats()` `backend` (`"postgres"` /
  `"sqlite-fallback"`). Clients matching the old `"neon"` string must update. `docs/MCP.md` and
  `tests/test_agent.py` follow.
- **`agent/web.py`, `agent/server.py`** — `_neon_first` → `_db_first`, `_neon_degraded` →
  `_db_degraded`, `_with_neon` → `_with_db`. Behaviour unchanged; the helpers only ever gated on
  `pg.configured()`.
- **`agent/web.py` `_db_panel()`** — the unconfigured-database panel told the reader to create a
  Neon project and set a Cloudflare Worker secret. It now points at `docs/POSTGRES.md` and the
  container's `/mnt/vault/secrets/techlib.env`.
- Comments and docstrings in `agent/pg.py`, `agent/README.md`, `tools/load_postgres.py`,
  `tools/provision_userstore.py`, `tests/test_pg.py`, `tests/test_web.py`, `tests/test_mcp_tools.py`
  and both Dockerfiles. `docs/HOSTING.md` keeps its Neon lines because that whole section is
  labelled historical; `docs/POSTGRES.md` keeps its retired-project section by design.

### Fixed

- **`docs/DEVELOPMENT.md` §2** — the venv recipe omitted `vendor/hilir_auth-0.1.0-py3-none-any.whl`.
  Without it `server.py` cannot import and `tests/test_web.py` skips itself silently, which hides
  regressions in the web layer.


## [2026.12.03] — 2026-12-03 — WWT joins the graph, the retired DSN stops crossing the UI hop, and the runbook matches the one-container estate

**Taxonomy is single-sourced.** `agent/graph.py` and `agent/web.py` carried hand-maintained code
lists that had missed WWT. The graph silently dropped every edge whose endpoint did not exist, so
**100 `in_sector` edges** (36 cards, 27 sources, 37 register entries) were missing and the sector
filter could not select WWT at all. Both now read `library.taxonomy_axes()` from `taxonomy.yaml`;
the graph reclassifies the existing `region:WWT` node as `sector:WWT` and adds the missing **100
`in_sector` edges** (node total stays **10,365**, edges **35,920 → 36,020**), and the UI gains the
WWT tile, colour and filter. A regression test now requires every taxonomy code to have a node and
every card/source/register tag to resolve.

**Retired DSN removed from the UI Worker.** `deploy/frontend` still set `x-user-store-dsn` on every
request even though the container has read `USER_STORE_URL` from its own environment since
2026-11-07 (and the backend Worker already strips it). The header and the Worker's unused
`USER_STORE_URL`/`DATABASE_URL` bindings are gone; a static test pins the contract.

**Newest catalog layers reachable.** `/products`, `/drawings` and `/materials` existed but were
absent from the nav and the search-kind filter. They are now linked from the header and home page,
their search results render, and the Postgres search path enriches the same three kinds instead of
dropping them.

**Docs and deploy script reconciled with production.** `docs/DEVELOPMENT.md`, `HOSTING.md`,
`ARCHITECTURE.md`, `AUTH.md`, `POSTGRES.md` and `README.md` now describe the live estate: two
Workers (`og-tech-library-ui` + `og-tech-library-api`; `deploy/edge` is reference-only), one
consolidated `techlib-app-1`, self-hosted `hilir-postgres-1`, current record counts and the archived
STATUS path. `deploy/local-images.sh` builds and ships the single `127.0.0.1:5000/hilir-techlib`
image to `agent@100.125.84.102` instead of two ghcr images to the retired OVH host.

Verified: `tools/build.py` 2,375 records valid; graph build 10,365 nodes / 36,020 edges with 100
WWT `in_sector` edges; `pytest -q tests` **3,777 passed, 28 skipped**; frontend `npx tsc --noEmit`
clean; `deploy/local-images.sh --dry-run` prints the single-image flow.

**Deployed and published 2026-12-03:** UI Worker `og-tech-library-ui` version `fe44f43f-0651-49ae-b589-d08a90655ca1`
(the retired `DATABASE_URL` and `USER_STORE_URL` secrets deleted from that Worker), container image
`6deedc3e1292` (`sha256:6deedc3e1292…`) on `techlib-app-1`. Live checks: `/` 303, `/health` 200,
PRM 200, unauthenticated `POST /mcp` 401.

The data publish ran from the **mini-pc WSL workstation** (not the retired MacBook): the `deploy`
key read the owner DSN from the VPS vault into a transient shell variable, then
`tools/load_postgres.py --embeddings sqlite` reloaded `og` in one transaction. Verified after:
**10,365 nodes, 38,030 edges** (36,020 base + 2,010 `similar_to`), **100 WWT `in_sector` edges**,
`sector:WWT` present / `region:WWT` gone, **18,696 vectors**, and `library.account` still holds its
**6** rows. A pre-load `pg_dump` of `og` was taken outside the repo; no secret was written to disk.


## [2026.11.26.4] — 2026-11-26 — A specification belongs to the record that read it; a keyword-only fallback says so

Two findings from the HILIR health check of 2026-11-26, both in the Technology Library.

**F3 (HIGH) — foreign specifications on equipment records.** `get_equipment` on the Risers class
returned 212 parameters, most of them a solar module's (`STC Pmax`), a genset's (`Quiet Diesel
series frequency`), a compressor's (`KBH - discharge pressure`) and a HART transceiver's — ~82,000
characters of another product's evidence, where an agent could quote a PV efficiency as a riser
limit. Root cause: the 2026-11-26 product-catalogue capture attached each product's printed
parameters to its linked equipment, and 225 of the 449 product→equipment links were never
evidenced (they matched an equipment *type*, not a supplier). Both halves are repaired: the 225
unevidenced links are gone (224 vendor-evidenced links remain, e.g. Cleaver-Brooks → fire-tube
boiler package), and a specification is kept only where its source is a page the record itself
cites — **2,028 foreign specifications removed from 83 equipment records**, 790 reader-proxy URLs
(`r.jina.ai/…`) rewritten to the publisher page, and 22 records now carry `specifications: []` with
the gap that names what is missing instead of a borrowed figure. `get_equipment` on that Risers
record returns 21 parameters, all TechnipFMC/Baker Hughes, and `get_product` on the LONGi module
claims no equipment at all. The rule is decision 44, enforced by `tools/build.py` and
`tests/test_equipment.py`, applied once by `tools/spec_source_repair.py`.

**F4 (MEDIUM) — `vectors: 0` with no explanation.** The health check read the baked-index fallback
(Neon unreachable) as "vector search is off": 207 open documents, 11,876 chunks, `vectors: 0`.
The index is not off — the live Neon layer held 19,729 embeddings at that moment — but the fallback
was silent. `library_stats` now reports `backend`, `semantic_search`, and on the fallback a `note`
with `fallback_reason`; `search` marks every row `"search_mode": "keyword-only"` when the backend it
answered from holds no embeddings. The fallback reason is the Neon error the tool swallowed, so the
next occurrence is diagnosable from the reply itself.

Verified: `tools/build.py` 2,369 records valid; index rebuilt (253 documents, 13,192 chunks);
incremental embed 225 embedded / 19,753 reused / 0 missing; Neon reloaded (253 documents, 11,876
chunks, 18,662 vectors) and read back in SQL — the two Risers records hold 12 and 21
specifications, the LONGi product claims no equipment, 224 evidenced links remain. `pytest -q
tests`: **3,798 passed, 13 skipped**.

**Deploy: shipped** as image `ee69c914ba5b` at 2026-11-26T13:41Z — proven after the fact rather
than assumed: `sha256sum` of `agent/server.py` and `agent/pg.py` **inside the deployed image** is
byte-identical to HEAD, the image's baked Risers record no longer contains a foreign metric, and
live `library_stats` answers with `backend: "neon"` / `semantic_search: true`. (The first ship
attempt in the session was refused — the key is accepted for `agent@15.235.248.33`, not `root@` —
and the deploy followed from the agent account.)

**Reconciled the same day:** the shared Neon was found carrying **restricted full text** — 46
documents with `text_included: true` and 13,192 chunks, i.e. a load that had passed
`--include-restricted`, which is for a database nobody else can read. `sql_query` exposes
`og.document.body`, so that text was readable through a public tool even though `get_document`
withholds it. Reloaded open-only: 46 restricted documents with `text_included: false` and **0**
body characters, 207 open documents, 11,876 chunks, none of them for a restricted document.


## [2026.11.26.3] — 2026-11-26 — MCP skill brought to the live 32-tool surface

The MCP audit of the nine skills (`hilir-skills/mcp-audit.md`, finding 4) found the `techlib-mcp`
skill still describing **26 tools**. The canonical copy in `tenunan-dev/hilir-skills` now names all
32: `list_products`/`get_product`, `list_drawings`/`get_drawing`, `list_materials`/`get_material` and
`list_by_tag` were missing, and the route table had no row for a product line, a diagram, a material
property or a source inventory. It also carries the rules that make those records usable — a product
parameter is valid only with its printed basis **and** its `source_url`, two-variant values stay
separate specs, an unsourced parameter is a gap, a drawing record is a citation and not a copy, and
`list_by_tag` answers "what do we hold" where `search` answers "what does it say". The mirror here
(`skills/techlib-mcp/SKILL.md` and both symlinks) and the `~/.agents/skills` install were re-synced
and carry one digest across all five surfaces (`3ee4729c…`). `docs/MCP.md` and
the server docstrings already described 32 tools; `AGENTS.md` said 30 on one line and 32 on the next
and now says one thing.

Verified live through the ZCode MCP: `library_stats` 458 products / 345 drawings / 249 materials /
2,369 sources; `list_products(query="burner")` 18 rows with `url`+`source_urls`,
`list_materials(query="anode")` 7, `list_drawings(query="amine")` 4 and
`list_drawings(diagram_type="flowsheet")` exactly the 2 rows the table counts,
`list_by_tag(code="CCS")` the CCS inventory. `pytest -q tests`: **3,794 passed, 13 skipped**.
Docs only — no Neon reload, no container deploy.


## [2026.11.26.2] — 2026-11-26 — Primary source links and product detail pages

Every product and equipment parameter now carries `source_url` (12,768 specs in 963 records), and
each description ends with `Primary source: <url>`. MCP listings/search hits expose `url` and
`source_urls`; tool descriptions and `docs/MCP.md` instruct agents to open and cite the OEM catalogue
as the primary source and to report unsourced parameters as gaps. The web product detail page shows
every parameter, its printed basis and an original-datasheet link.

`pytest -q tests`: **3,794 passed, 13 skipped**. Code and records changed: Neon reload + container deploy.


## [2026.11.26.1] — 2026-11-26 — Full parameter capture across product catalogues

Owner review: selected engine pages held only a few parameters. Eight agents re-read all 458 product
source pages and linked datasheets, capturing every printed parameter with its exact basis and URL.
4,000 specs appended to 428 products and linked equipment; 35 new sources; 27 blocked/category-only
pages left as explicit gaps. Wärtsilä 50SG 4->18, MAN E3872 4->20, Everllence 51/60G 3->9 specs.
`pytest -q tests`: **3,794 passed, 13 skipped**. No container deploy.


## [2026.11.25.6] — 2026-11-25 — Targeted evidence gap-fill on GEG core items

Six agents filled the missing categories on the analysed core items. Closed 27 price gaps, 19 project
gaps, 33 patent gaps, 18 drawing gaps, 10 material gaps, 4 standards and 9 reliability figures.
Only "Other commissioning items (bidder to specify)" remains with zero evidence.

Sources 2,225 -> 2,334; vendors 1,306 -> 1,342; projects 1,046 -> 1,116; drawings 334 -> 345;
materials 217 -> 249. `pytest -q tests`: **3,794 passed, 13 skipped**. Neon reloaded; no container deploy.


## [2026.11.25.5] — 2026-11-25 — GEG plant WBS entries re-mapped to core items

Owner review: the project codename was not a location and the BOQ text had been quoted verbatim.
All 78 line items were analysed to their core equipment/system/facility names; the codename was
removed from catalog content; 411 files and all cross-references were renamed; the technology card
and register entry were renamed. Coverage by database category is in
`research/geg-plant-wbs/core-item-analysis.json`. `pytest -q tests`: **3,656 passed, 13 skipped**.
No container deploy.


## [2026.11.25.4] — 2026-11-25 — GEG plant WBS/BOQ supply-chain sweep (not deployed)

Owner-directed research over every line item of the 7-unit gas engine generator plant WBS/BOQ with
SESB 132/33/11 kV connection. Eight evidence-first agents; all new records use existing schemas.

### Audit
sources 2,090 -> 2,225; cards 401 -> 402; vendors 1,250 -> 1,306; equipment 430 -> 505;
projects 998 -> 1,046; products 361 -> 458; drawings 333 -> 334; materials 171 -> 217.
`pytest -q tests` **3,656 passed, 13 skipped**. Three items with zero evidence are logged as gaps.
NOT DEPLOYED: no Neon reload and no container rebuild.


## [2026.11.25.3] — 2026-11-25 — Data centre power and modular gas generation: 10-year retrospective

Owner-directed sweep of data-centre power plants, gas engines and small/modular power systems over
2016–2026, researched by six evidence-first agents and ingested into the library.

### Added
- **97 projects, 125 sources, 59 vendors, 5 drawings, 6 materials** and one technology card with
  431 sourced performance/cost figures and a register entry.
- Coverage: data-centre power architecture and outages, gas-engine technology, named PPAs and
  modular plants, vendors/EPC contractors, dated costs, reliability, standards and patents.

### Verification
`tools/build.py` 2,090 sources / 401 cards / 1,250 vendors / 430 equipment / 998 projects / 361 products /
333 drawings / 171 materials; `pytest -q tests` **3,430 passed, 13 skipped**; Neon reloaded with 9,388 nodes,
33,573 edges and 19,226 vectors.


## [2026.11.25.2] — 2026-11-25 — Mobile production platforms: 20-year retrospective

Owner-directed sweep of mobile production platform technology, projects, vendors, contractors,
costs and reliability over 2006–2026, run by six evidence-first agents and ingested into the library.

### Added
- **122 projects, 153 sources, 117 vendors, 4 drawings, 6 materials** and one technology card with
  583 sourced performance/cost figures and a register entry.
- Coverage: FPSO/FPU, MOPU, semi-submersible production, TLP, spar, FLNG/FSRU; named units in APAC
  and globally; vendors and EPC yards; dated contracts and charter values; reliability, standards
  and patents, with unread full texts logged as gaps.

### Verification
`tools/build.py` 1,965 sources / 400 cards / 1,191 vendors / 430 equipment / 901 projects / 361 products /
328 drawings / 165 materials; `pytest -q tests` **3,267 passed, 13 skipped**.


## [2026.11.25.1] — 2026-11-25 — Twenty-year project, technology and cost retrospective

Owner-directed 2006–2026 retrospective on Murphy Golok, Serampang, West Patricia, Dialog Tarpon,
Tembikai RSC and their peers, researched by five evidence-first agents and ingested into the library.

### Added
- **93 project records, 99 sources, 154 vendors, 3 drawings, 20 materials** and one new technology card
  carrying 278 sourced performance/cost figures with URLs, basis and dollar years.
- Dated evidence includes the 2005 Golok/Serampang discoveries, West Patricia's structural evolution,
  the Tarpon/ZEEPod minimum-facility concepts, Timi/Gorek solar power, MPFM history, and costs from
  2007 to 2026 (conflicting topsides figures preserved, not reconciled).

### Verification
`tools/build.py` 1,812 sources / 399 cards / 1,074 vendors / 430 equipment / 779 projects / 361 products /
324 drawings / 159 materials; `pytest -q tests` **3,021 passed, 13 skipped**; Neon reloaded with 8,574 nodes,
31,425 edges and 18,530 vectors.


## [2026.11.24.12] — 2026-11-24 — Every item in the Mistral-chat WHP list, all categories

Read the shared Mistral chat, extracted all 41 items across its six sections, and researched every
item across equipment, vendor, technology, design standard, patent, reliability, operational history,
price, project, drawing and material categories. Ingested all of it into the library.

### Added
- **41 equipment records, 39 projects, 19 drawings, 28 materials, 67 sources** (26 standards, 19 patents),
  **13 vendors**, and **six technology cards** with 172 sourced performance/cost figures.
- Cards cover WHP well systems, production process, utilities, control/safety/comms, safety/emergency
  and structures/marine, with register entries; figures carry URL, basis and dollar year where applicable.
- Evidence includes Tarpon KMSE/AJK, West Desaru, Shell Timi, IEC 61511/61508, 33/46 CFR, SOLAS/LSA,
  IOGP S-714/721, Kebabangan and read patent pages. Unread PDFs and unpriced items are recorded as gaps.

### Verification
`tools/build.py` 1,713 sources / 398 cards / 920 vendors / 430 equipment / 686 projects / 361 products /
321 drawings / 139 materials; `pytest -q tests` **2,753 passed, 13 skipped**; Neon reloaded with 8,145 nodes,
30,541 edges and 18,160 vectors.


## [2026.11.24.11] — 2026-11-24 — Product catalogs and specifications for all systems

Owner-directed catalog/spec-sheet sweep for every equipment family searched today, ingested into the products and equipment layers.

### Added
- **87 new product lines** (33 enrichments) with printed spec tables, **56 sources**, **23 vendors**, and
  spec tables copied into **95 equipment records**. Coverage: LNG/composite hoses, wet-mate connectors,
  buoyancy modules, fiberglass pipe, BOPs to 25,000 psi, trees, separators, chemical injection packages,
  Howden/Ariel compressors, John Zink flares, Swagelok/Victaulic piping, Cummins/mtu gensets, LONGi/Sungrow
  solar, WirelessHART, Honeywell SIS/flame scanners, Endress+Hauser transmitters and Rittal boxes.
- Blocked PDF/vendor pages were recorded as search-verified candidates with no figures asserted.

### Verification
`tools/build.py` 1,646 sources / 392 cards / 907 vendors / 389 equipment / 647 projects / 361 products /
302 drawings / 111 materials; `pytest -q tests` **2,626 passed, 13 skipped**; Neon reloaded with 7,800 nodes,
29,780 edges and 17,947 vectors.


## [2026.11.24.10] — 2026-11-24 — All platform systems (offshore and onshore)

Owner-directed complete search across all categories for the listed platform systems, ingested across the database.

### Added
- **39 equipment records** (15 enrichments) and **15 materials** (6 enrichments) covering risers, umbilicals,
  pipelines/flowlines, hoses, connectors, BOPs, trees, separators, injection systems, export/injection
  compressors, flare systems, piping, diesel gensets, solar PV/FPV, and wireless/instrumentation/ICSS.
- **132 sources, 20 vendors, 29 product lines, 22 projects and 60 drawing pointers**; four cards extended.
- Evidence includes TechnipFMC, Baker Hughes, OneSubsea/SLB, FieldComm, ISA, Honeywell, Siemens, Yokogawa,
  Howden, Ariel, Cummins, mtu, LONGi and Sungrow, with reachability-checked diagram pointers.

### Verification
`tools/build.py` 1,590 sources / 392 cards / 884 vendors / 389 equipment / 647 projects / 274 products /
302 drawings / 111 materials; `pytest -q tests` **2,603 passed, 13 skipped**; Neon reloaded with 7,616 nodes,
28,860 edges and 17,781 vectors.

### Gaps
API 16A/17 and ISO 13628 full texts, hose pressure ratings (supplier sites blocked), quantified 5G/satellite
latency, and verified project-linked solar/wireless deployments were not found — recorded as gaps.


## [2026.11.24.9] — 2026-11-24 — Project capex and installation cost benchmarks

Owner-directed cost research tied to the platform/substructure/topside findings, with strict price-year discipline.

### Added
- **76 sources**, **30 project capex records/enrichments** and **98 sourced cost figures** on three cards.
- Project capex includes Ichthys USD 34bn (2012), Aasta Hansteen NOK 37.5bn (2018), Troll A NOK 4.15bn,
  Hibernia USD 5.8bn, Kizomba A USD 3.2bn, Prelude USD 10.8–12.6bn, Gorgon USD 54bn, Abadi USD 20.9bn,
  Tangguh USD 8bn, Liwan USD 6.5bn, Malampaya USD 2bn, Yme USD 629.5m and Petronius USD 500m.
- Installation benchmarks include BSEE 2025 decommissioning (USD 24.54–213.85m/platform; HLV mob/demob
  USD 1.58–2.04m; USD 200/t disposal), Valaris jack-up rates USD 112–170k/day, EUR 78k/bucket suction
  saving and NST UKCS GBP 44bn.
- No currency conversion or escalation: figures with no stated price year were kept with an explicit note.

### Verification
`tools/build.py` 1,458 sources / 392 cards / 864 vendors / 326 equipment / 625 projects / 216 products /
182 drawings / 87 materials; `pytest -q tests` **2,474 passed, 13 skipped**; Neon reloaded with 7,153 nodes,
25,853 edges and 17,342 vectors; `find_figures` verified on several cost queries.


## [2026.11.24.8] — 2026-11-24 — All platform substructures, topsides and installation technologies

Owner-directed study of every platform substructure and topside type (small/big, common/rare) and every
installation method with its providers, added across all catalog categories.

### Added
- **72 equipment records** covering fixed steel jackets/minimal/wellhead caissons, concrete GBS/Condeep,
  semi-subs, spars (classic/truss/cell), TLP/mini-TLP/TLWP, FPSO/FSO/FLNG, jack-ups/drillships, barges and
  pontoons, and rare types (compliant/guyed/articulated towers, Arctic caissons, artificial islands, FOWT
  floaters); topside types from UWHP to 35,000 t integrated TLP decks; and 22 installation methods.
- **29 materials, 131 sources, 70 vendors, 26 product lines, 134 named projects, 28 drawing pointers.**
  Four platform/FPSO/wind cards extended. Evidence includes Heerema, Allseas, Mammoet, Trelleborg LMU,
  TheNavalArch jacket launching, IQIP/MENCK hammers, DNV, Offshore Technology and project case studies.

### Verification
`tools/build.py` 1,382 sources / 392 cards / 864 vendors / 326 equipment / 605 projects / 216 products /
182 drawings / 87 materials; `pytest -q tests` **2,454 passed, 13 skipped**; Neon reloaded with 7,012 nodes,
24,997 edges and 17,246 vectors.

### Gaps
Full API/ISO texts, dedicated sources for articulated towers and Aquapod-type floaters, generic jacket/MOPU
envelopes and dollar-dated costs were not publicly readable — recorded as gaps.


## [2026.11.24.7] — 2026-11-24 — Wellhead platform, topsides, subsea and export-to-shore

Owner-directed expansion of the whole wellhead-to-shore system with strict page-read evidence.

### Added
- **61 equipment records** covering wellhead platform structures and wellhead equipment, topside
  processing (separation through sales-specification export), subsea trees/wellheads/manifolds/flowlines/
  risers/umbilicals/control/boosting/processing, and export-to-shore (pipelines, CALM/SPM, onshore terminal).
- **26 materials**, **199 sources**, **49 vendors**, **30 product lines**, **72 named projects** and
  **52 drawing pointers** (wellhead/X-mas tree, platform PFDs, subsea layouts, SCR profiles, CALM/SPM
  arrangements, onshore reception). Four existing upstream/subsea/pipeline cards were extended.
- Evidence includes OneSubsea, TechnipFMC, Baker Hughes, DeepOcean, SPEC Oil & Gas, SLB/Emerson,
  PETRONAS/INPEX/PTTEP/CNOOC project pages and API/ISO/DNV/BSEE standards.

### Verification
`tools/build.py` 1,251 sources / 392 cards / 794 vendors / 254 equipment / 471 projects / 190 products /
154 drawings / 58 materials; `pytest -q tests` **2,149 passed, 13 skipped**; Neon reloaded with 6,474 nodes,
22,499 edges and 16,756 vectors.

### Gaps
API 17/ISO 13628 full texts, dual-bore trees, TTR data, sales-gas composition and bend-restrictor tables
were not publicly readable — recorded as gaps, not estimated.

### Test note
Two search tests were made target-relative after corpus growth changed tie-breaking in the top-10 results.


## [2026.11.24.6] — 2026-11-24 — Civil/structural, jetty/terminal, nearshore and materials layer

Owner-directed expansion covering all categories, plus a new **materials** record type.

### Added
- **50 equipment records** for civil/structural works, jetties and marine terminals, and nearshore/offshore
  platforms — from piling and SPMT heavy lift through fenders, mooring, loading arms and tank farms to
  jackets, monopiles, suction buckets, hammers, scour protection, SHM and inspection.
- **New `catalog/materials/` layer** (`schema/material.schema.json`): 32 engineering materials with
  sourced properties — cement, admixtures, rebar, structural steel, bolts, welding consumables, grouts,
  coatings, FRP, seismic rubber, marine concrete, anodes, ICCP/SACP, geotextiles and rock armour.
- **158 sources, 101 vendors, 37 product lines, 50 named projects, 38 drawing pointers** (PIANC, BS 6349,
  jetty GAs, monopile/jacket arrangements, SPMT and blast-rated building figures). Four CIV cards extended.
- Full integration of materials into build, SQLite/Neon, 2 new MCP tools (32 total), REST, web, graph and tests.

### Verification
`tools/build.py` 1,052 sources / 392 cards / 745 vendors / 193 equipment / 399 projects / 160 products /
102 drawings / 32 materials; `pytest -q tests` **1,941 passed, 13 skipped**; Neon schema applied and
reloaded with 5,913 nodes, 19,293 edges and 16,267 vectors.

### Gaps
Full PIANC/BS 6349/Eurocode design tables, approved intumescent DFT, grating/handrail load tables,
FRP properties and marine-growth prevention data were not publicly readable — recorded as gaps.


## [2026.11.24.5] — 2026-11-24 — Ammonia/urea supporting systems and bulk handling

Owner-directed expansion of the ammonia/urea categories, explicitly including conveyor belts and bulk
material handling, with strict page-read evidence.

### Added
- **43 new equipment records**: ammonia front-end and purification (feed gas treatment, ATR, shift,
  CO2 removal, methanation, refrigeration/storage, waste heat, sour water, flare, controls); urea
  process support (CO2 compression, feed pumps, decomposers, rectification, evaporation, melt handling,
  dust, wastewater, solution handling); **13 bulk-handling classes** (belt/chevron conveyors, bucket
  elevators, screw/drag/vibratory conveyors, screens and crushers, weigh belts, bagging/FIBC filling,
  palletisers, loading stations, silos, warehouses); and **11 utility classes** (cooling water, demin
  water, steam, instrument air, nitrogen, fire protection, gas detection, electrical, workshops, labs).
- **63 sources, 28 vendors, 30 product lines, 18 named plants, 14 PFD/P&ID/schematic pointers**. The 7
  existing core equipment records and the `pch-ammonia-urea` card were enriched.
- Evidence includes Topsoe process/catalyst pages, Casale ammonia and urea processes, Toyo spout-fluid-bed
  granulation, the IEA Ammonia Technology Roadmap, an Elsevier utilities chapter, Wikipedia bulk-handling
  articles, US5096599A (urea effluent hydrolysis) and named plants including Fakfak and Beaumont.

### Verification
`tools/build.py` 894 sources / 392 cards / 644 vendors / 143 equipment / 349 projects / 123 products /
64 drawings; `pytest -q tests` **1,705 passed, 13 skipped**; Neon reloaded with 5,325 nodes, 16,968 edges
and 15,801 vectors.

### Gaps
No OEM catalogue data for cleated belts, UFT granulation specifics, CO2 compressor/ammonia pump
datasheets, or utility flow rates; no USD costs with a stated dollar year. All recorded as gaps.

### Code note
`library.build` now prefers a `catalog.jsonl` under a supplied corpus root, so scratch/test indexes are
isolated from live-catalog growth; the rare-concept search test was given an isolated fixture.


## [2026.11.24.4] — 2026-11-24 — Gas-engine power for data centres

Owner-directed expansion of the power/data-centre categories with strict, page-read evidence.

### Added
- **19 equipment records** for gas-engine power plants and their data-centre integration: prime mover,
  alternator, packaged genset/enclosure, cooling, lube oil, fuel gas, exhaust/emissions, starting and
  instrument air, paralleling controls, switchgear/ATS, waste-heat absorption chiller, foundations and
  vibration isolation, fire/gas detection, drainage and spill containment, data-centre power
  architecture, UPS/flywheel, BESS bridging, load banks and cooling utilities.
- **69 sources**, **20 vendors**, **24 product lines**, **14 named plants** and **16 PFD/P&ID/schematic
  pointers**. The `pwr-gas-engines` and `idc-behind-the-meter-gas` cards were extended.
- Evidence includes the Cummins gas power plant manual, MWM design/installation guide, Schneider/Wärtsilä
  White Paper 286, Wärtsilä 50SG/34SG, INNIO Jenbacher J920, ComAp InteliGen 1000, Uptime Institute Tiers,
  EPA data-centre engine rules and Thermax absorption chillers.

### Verification
`tools/build.py` 831 sources / 392 cards / 616 vendors / 100 equipment / 331 projects / 93 products /
50 drawings; `pytest -q tests` **1,616 passed, 13 skipped**; Neon reloaded with 5,107 nodes, 16,137 edges
and 15,605 vectors.

### Gaps
No independently fetched figures for ABB/Eaton switchgear, cooling-tower duty, starting-air ratings,
gas-train setpoints or measured PUE — recorded on the relevant equipment records rather than estimated.


## [2026.11.24.3] — 2026-11-24 — Supporting boiler systems, product catalog and PFD/P&ID layers

Owner-directed expansion of the boiler work into balance-of-plant systems and two new database categories.

### Added
- **23 supporting-component equipment records** covering feedwater treatment, RO/EDI, chemical dosing,
  sampling, blowdown heat recovery, chemical cleaning, steam traps and condensate return, condensate
  polishing, steam separators, PRV/desuperheating stations, expansion joints, silencers, insulation,
  gas boosters, pilots/ignition, instrument air, SCR reagent systems, circulation and feedwater pumps,
  MCC/VFDs and HRSG bypass dampers.
- **New `catalog/products/` layer** (`schema/product.schema.json`): 69 vendor product lines with
  printed specifications, each citing the vendor page it was read from.
- **New `catalog/drawings/` layer** (`schema/drawing.schema.json`): 35 citable PFDs, P&IDs, schematics
  and flowsheets with publisher, URL, reuse terms and links to equipment and technology cards.
- **176 new catalog sources** for the pages actually read; 50 new vendor records.
- Four MCP tools (`list_products`, `get_product`, `list_drawings`, `get_drawing`) → 30 total; REST and
  web routes for both layers; `og.product` and `og.drawing` tables in the Postgres layer with vectors,
  full-text search and hybrid-search kinds; graph nodes for products and drawings.

### Verification
`tools/build.py` 762 sources / 392 cards / 596 vendors / 81 equipment / 304 projects / 69 products /
35 drawings; `pytest -q tests` **1,550 passed, 13 skipped**; Neon schema applied and reloaded with the
same counts plus 15,431 vectors; product and drawing kind-filtered searches verified directly.

### Gaps
No dedicated gas-fired CFB OEM product page, no named 100%-gas CFB plant, no directly fetched gas-valve-train
datasheet, and several drawing licences need checking with the publisher before reuse — all recorded on
the relevant records.


## [2026.11.24.2] — 2026-11-24 — Gas-fired boiler dataset expansion (full cross-layer set)

Owner-directed expansion of the equipment, source, vendor, project and card layers for gas-fired
boilers and their components. Every fact comes from a page read during the sweep (URL + basis;
USD figures carry a dollar year); missing facts are recorded as gaps, not estimates.

### Added

- **60 catalog sources** — OEM product/datasheet pages (Spirax Sarco Learn About Steam, Cleaver-Brooks,
  B&W, Zeeco, John Zink, GE Vernova, Valmet, ANDRITZ, Miura, ALZETA, Halgo, Honeywell, Fulton, TLV),
  agency/regulator pages (DOE FEMP, EIA, EPA SNCR/CEMS/CFB/Boiler MACT, OSHA) and code references
  (ASME BPVC certification, NFPA 85 at UpCodes, Engineering ToolBox).
- **Technology layer** — register entry and card `pwr-gas-fired-boilers` (PWR, commercial), with eight
  sourced performance figures, nine suppliers, two reference plants and four recorded gaps.
- **Equipment layer (21 new records, 37 → 58)** — boiler types `boiler-gas-fire-tube-package`,
  `boiler-gas-water-tube-package`, `boiler-gas-condensing-hot-water`, `boiler-gas-cfb`; components
  `burner-gas-low-nox`, `duct-burner-hrsg`, `burner-management-safety-system`, `gas-valve-train`,
  `fd-fan-boiler`, `id-fan-stack-fgr`, `economizer-boiler`, `superheater-boiler`,
  `air-preheater-boiler`, `steam-drum-boiler`, `feedwater-deaerator-system`,
  `safety-valves-blowdown-boiler`, `soot-blower-boiler`, `scr-nox-control-boiler`,
  `boiler-controls-oxygen-trim`, `furnace-waterwalls-boiler`, `heat-transfer-tubes-boiler`.
  `boiler-hrsg` was enriched with page-read HRSG fleet, duct-burner and pressure-part sources.
- **9 vendors** and **9 projects** — component suppliers and named installations (Malaysia, Korea,
  Taiwan, UAE, Finland, Japan, US) with sourced capacities and statuses.

### Verification

`tools/build.py` 586 sources / 392 cards / 546 vendors / 58 equipment / 304 projects; index rebuild
15,078 embedded rows, 0 missing; `pytest -q tests` **1,477 passed, 13 skipped**; Neon reloaded and
independently queried with the same counts.

### Known gaps

No installed-cost figure with a dollar year; NOx figures quoted on different O2/excess-air bases;
no named 100%-natural-gas CFB plant; no duct-burner duty ranges, fan/FGR datasheets or code-specific
design limits in the pages read. All are recorded on the relevant equipment records and card.


## [2026.11.24.1] — 2026-11-24 — Full derived-artefact refresh; living docs corrected

No code and no content change: every derived output is regenerated against the 253-document corpus,
and the living documents that still quoted pre-2026.11.23 numbers are corrected. The previous
release edited the corpus; this one removes the possibility of a reader (or an importer) working
from stale outputs.

### Derived artefacts regenerated

| Artefact | Result |
| --- | --- |
| `catalog/*.jsonl`, `catalog/index/*` (`tools/build.py`) | 526 sources valid, 391 cards, 537 vendors, 37 equipment, 295 projects |
| `build/library.db` (`agent/library.py build`) | 526 sources / 253 documents / 13,192 chunks (restricted text included locally) |
| `build/embed-cache.db` (`agent/embed.py --incremental`) | 14,978 rows, 0 missing, all reused from cache |
| Neon (`tools/load_postgres.py --embeddings sqlite`) | 253 documents / 11,876 chunks / 13,662 vectors / 4,355 nodes / 13,028 edges |
| `build/public` (`agent/export_public.py`) | 207 open documents exported, 46 restricted excluded |
| `build/dataverse/*.csv` (`tools/export_dataverse.py`) | 253 documents (207 with text, 46 metadata-only), 526 sources, 391 technologies, 406 register rows, 615 gaps, 26 taxonomy codes |

### Archived

- **`build/dataverse-2026-11-21/`** — the outgoing Dataverse export (six CSVs, generated when the
  corpus held 289 documents), kept verbatim with an `README-ARCHIVED.md` so the owner can tell which
  set a Power Platform import used. `build/` is gitignored; the archive lives beside the current
  export.
- The CSVs are regenerated **without `--include-restricted`** — DATAVERSE.md's default and decision
  24: restricted documents get a metadata row and no body. The 2026-11-21 set had used
  `--include-restricted`; if the target environment is personal and unreadable by colleagues,
  re-run that command and the restriction is restored.

### Living documents corrected

`README.md` (484 sources / 289 documents / 368 cards / 491 vendors / 22 equipment / 239 projects /
"18 tools" → 526 / 253 / 391 / 537 / 37 / 295 / 26), `AGENTS.md` (the "where the work stands" table
and its live-verification line re-dated to 2026-11-24), and `docs/MAINTAINER_MANUAL.md` (the
duplicate-document row now describes the url key rather than the sha256 skip).

No document was rewritten past recognition, so nothing was moved into `docs/archive/`; the archive
gained only the superseded CSV set above.

## [2026.11.23.4] — 2026-11-23 — One corpus document per source URL

The 2026-11-23 tool-surface test left one data item for the owner (N3): the NETL MVA 2017 manual in
the corpus twice. Re-checking the app's open-task list found the item **understated** — a corpus-wide
scan found **12** documents stored twice under the same source URL, and live `search` returned both
copies in one result set. Teaching the URL key about arXiv version suffixes then found **24 more**:
metadata-only records filed beside the full text of the same paper. **36 duplicates removed in all**,
289 → 253 documents.

### Fixed

- **12 duplicate corpus documents removed** (1,702 duplicate open-licence chunks): NETL MVA 2017 and
  Cost & Performance Baseline Vol 1, IEA *CCUS in Clean Energy Transitions*, DOE/NPC Dual Challenge
  Ch 8, DOE SAF *Review of Technical Pathways*, Global CCS Institute CO₂ shipping, NSTA wells
  decommissioning, three arXiv papers and two LEMIGAS SCOG papers. In every pair the copy kept is the
  one with the proper title and the more complete extraction; the dropped copies' unique lines were
  extraction artifacts (mangled equations, mojibake), never content.
- **24 arXiv metadata-only records removed** (46 chunks): each an abstract stored beside the paper
  itself (`content: "metadata-and-abstract"`, 0.8–2.2 KB against a 20–62 KB full text). The corpus
  keeps the full text; the abstract is its opening passage.

### Changed

- **The collector stores one document per source URL** (`collectors/common.py`): `url_key` ignores
  scheme, case, a leading `www.`, a trailing slash and the fragment, so a re-extraction of the same
  PDF is refused instead of written a second time. Previously only the body sha256 was compared, and
  re-extraction changes whitespace. Replacing a revised edition at the same URL now means removing
  the old file and its manifest line first (decision 40).
- **`url_key` lives in `agent/urlnorm.py`** and is imported by both the collector and the build gate,
  so the write-side guard and the gate cannot drift; on arXiv it also drops the version suffix
  (`abs/ID` and `abs/IDv3` are one document), which is what found the 24 metadata records.
- **`tools/build.py` fails a build** in which two indexed documents share a URL
  (`agent/library.py::duplicate_documents`), so a hand-added copy cannot reach a publish.

### MCP surface

- Server **instructions** gained a paragraph on the invariant ("the corpus holds one document per
  source url"), and the `list_documents`, `get_document`, `search` and `library_stats` descriptions
  now say that a url appears once, so a `path` is a stable handle and an absent document is absent
  rather than stored under a second copy. `docs/MCP.md` and the `techlib-mcp` skill say the same.

### Published

- Rebuilt index (253 documents / 13,192 chunks, of which 1,316 belong to restricted documents and
  never enter Neon), embeddings reused from cache, Neon reloaded: **253 documents / 11,876 chunks /
  13,662 vectors** = 13,624 − 1,702 − 46, exactly the duplicate documents. Live: `library_stats`
  253/11,876, one copy per search result. The data change needs no deploy (the server reads Neon).
- **Containers shipped** (first attempt failed on a full host): both images built locally (api
  `sha256:d2aa37872594…`, ui `sha256:d0625c4bbea7…`), the instruction text grep-verified inside the
  API image before shipping. At 99% free the load died mid-extraction with no service impact; the
  owner pruned to 57%, `deploy/local-images.sh --ship-only` then shipped both in one stream,
  containers recreated `healthy`, gate `mygis 303, techlib-origin 403, tlea-origin 403`. The
  instruction/description text is now served from the verified image (`docs/STATUS.md` has the
  recovery detail and the rollback line).

### Tests

- New `tests/test_corpus.py` — the live corpus holds one document per url, the check reports a
  planted duplicate, URL variants (including `abs/IDv1`) are one document, and `corpus/_inbox`
  staging never counts; `tests/test_collectors.py` — a re-extraction of the same URL is refused
  while scheme/case/`www.`/slash/fragment variants are, and an arXiv abstract is not stored beside
  its paper. `pytest -q tests` → **1,437 passed, 13 skipped**.

## [2026.11.23.3] — 2026-11-23 — Tool surface: bounded `list_gaps`, a complete `db_catalog`, and routing that names every tool

All 26 tools re-tested live against the 2026-11-19 findings document; the record is
`docs/MCP-TEST_2026-11-23.md` and the response
`docs/RESPONSE-2026-11-19-tooltest_2026-11-23.md`.

### Changed

- **`list_gaps` is bounded**: `limit` (default 100, cap 1000). One sector still returned 30+ rows
  with near-identical TRL text, and the unfiltered set is several hundred; the description now says
  to narrow by `sector`/`field`/`reason_code` instead of raising the limit. `/gaps` in the web UI
  reads the dataset directly, so the page still shows every row.
- **Server instructions** now route to `compare_technologies(technology_ids=…)`, `list_documents`
  and `get_register_entry` (all three existed but were unmentioned), state how `search` ranks
  (concept coverage, rare-term qualifiers, `kind` narrowing inside the ranking), and explain how to
  read a long document (`get_document` paging, `text_included: false`).

### Fixed

- **`db_catalog` was incomplete**: `og.project` was missing entirely (295 rows, used by
  `list_projects` and `search`), `search_concept`/`search_term` were listed under *functions*
  although they are tables, and `search_text` was absent from the four curated tables' column
  lists. Anyone writing SQL for projects was guessing.
- **The publish summary over-reported vectors** — it printed the count carried from the baked index
  (16,902) rather than stored in Postgres (15,410; the difference is restricted passages that never
  enter Neon).
- **`/gaps` read the MCP tool** and so inherited its new cap; it now reads the dataset directly, so
  the page cannot silently lose rows to a display limit.
- **Test hygiene**: `test_gaps_page_shows_register_entries_without_a_card` relied on a header left by
  an earlier test on the module-scoped client and 401'd when run alone; it authenticates explicitly.

### Verified

- `pytest -q tests` → **1,430 passed, 13 skipped**.
- Live: all nine 2026-11-19 findings confirmed closed (glossary PUE/WUE, document paging, `db_catalog`
  schema, no duplicate Malaysian projects, Kasawari milestones corrected, blanks marked `stub`,
  vendor stubs, gap counts on comparisons, the amine search card first); the three suggested tools
  all exist.
- Container re-shipped (api `sha256:9b9230d6a3b6…`, ui `sha256:8d1b2c6ba7f2…`; gate
  `mygis 303, techlib-origin 403, tlea-origin 403`) after pruning 18.2 GB of stale local build
  cache (the first attempt died with `no space left on device` mid-`COPY`, while
  `local-images.sh` still reported exit 0 because its output was piped to `tail`).
- Live after the ship: `list_gaps(sector="WWT", limit=3)` returns exactly three rows; `db_catalog`
  lists `og.project` with `search_text`, and both search tables appear under tables.

## [2026.11.23.2] — 2026-11-23 — A product code finds its card: rare terms rank as qualifiers

### Fixed

- **A bare product or process code did not lead its result** — the one limitation recorded in
  `2026.11.23`: `search("KS-1 solvent")` put the amine card 4th behind solvent-deasphalting, because
  the keyword pool's #1 was outvoted in fusion by a common word's vector neighbourhood. `ts_rank_cd`
  has no document-frequency term, so "solvent" (693 records) counted as much as "KS-1" (13).
  Fixed with a **third rank pool**: concepts whose rarest term appears in at most 1% of records
  (floor 8) are treated as qualifiers, and records carrying them enter the fusion with their own
  rank. Rarity is measured per load into the new `og.search_term`, not listed by hand, so a code
  nobody has thought about behaves the same way.

### Added

- `og.search_term(term, df)` — document frequency per term, copied from the baked index (the same
  raw-token form the query is tokenised to; `ts_stat` was tried first and rejected because it
  returns *stemmed* lexemes, so "amine" would look unknown next to "amin").
- `library.build` now writes `term_df` into the SQLite index; `agent/library.rare_groups` applies the
  same cut-off, so the two paths pick the same qualifiers from the same numbers.
- `tools/load_postgres.term_df(path)` carries the figures to Postgres.

### Verified

- Production frequencies: `ks` 13, `sulfinol` 31, `benfield` 4, `mdea` 81, `cryogenic` 130 are
  qualifiers; `amine` 419, `solvent` 640, `boiler` 590, `carbon` 3,964 are not.
- `pytest -q tests` → **1,430 passed, 13 skipped** (including a causation test: with the code's
  frequency set to common, the same query returns the other card, and one that drops `term_df` and
  still gets answers — a stale index degrades instead of raising).
- Live on `techlib-api.hilir.app`: `KS-1 solvent` → `ccs-amine-post-combustion` **first** (0.0615);
  `MDEA` → `gas-amine-agr`; `Benfield` → `gas-hot-potassium-carbonate`; `cryogenic capture` →
  `ccs-cryogenic`; `carbon capture amine` and `boiler blowdown` unchanged.
- Containers re-shipped on retry (the first attempt hit `ssh: connect to host … port 22: Connection
  refused` while the VPS disk was at 91%; the service stayed up because the fix is DB-side):
  api `sha256:b98e957f933f…`, ui `sha256:a32550ac5e39…`; gate
  `mygis 303, techlib-origin 403, tlea-origin 403`.

## [2026.11.23] — 2026-11-23 — Concept-aware search: coverage ranking, one index text, per-kind pools

### Fixed

- **`search("carbon capture amine")` could not find the card named *Amine solvent post-combustion
  capture*** (finding TL-S1, reproduced live: the card was 6th with `kind="all"`). The card matches
  two of the three words; the word it lacks is `carbon`, because the card — correctly — is written
  in CO2. The keyword pool ordered by `ts_rank_cd` alone, which has no title weight and no coverage
  term, so every card that happened to say "carbon" (BECCS, DAC, biochar, molten carbonate) scored
  0.4–0.6 against its 0.3. The keyword pool now orders by **concept coverage, then density**, and
  the query is expanded through concept groups, so `carbon` also searches `co2`. Verified live: the
  card is now **#1** for `carbon capture amine`, `post-combustion amine capture` and
  `KS-1 amine solvent`.
- **The Postgres index carried only `name || category || principle`** while the SQLite index carried
  aliases, applications, key equipment, supplier names, maturity and cost/performance metrics — so a
  card's own supplier and process names ("KS-1 solvent", "KM CDR") found it on the baked index and
  **not at all** on Neon. The four curated tables now carry a `search_text` column holding exactly
  the string the SQLite index holds (`technologies.search_text`, `library.vendor_text` /
  `equipment_text` / `project_text`), and a `tsv` generated as
  `setweight(name,'A') || setweight(search_text,'B')`.
- **The SQLite fallback fused one global rank pool** and sorted by a raw substring count over
  `title+text+tags`, so a corpus document titled *Compendium of Carbon Capture Technology 2024*
  claimed all three words from its title: `search("carbon capture amine", kind="all", limit=50)`
  returned **47 chunks, 1 vendor, 2 unrelated cards** and no relevant card. Keyword and vector
  pools are now per kind (50 candidates each, mirroring `og.hybrid_search`); the same query returns
  24 cards, 8 vendors, 8 projects, 8 chunks.
- **`search(kind=…)` came back empty for equipment, projects and passages on the Neon path.** The
  kind was filtered *after* a global top-k, and the curated kinds outscore equipment and projects,
  so `search("boiler blowdown", kind="equipment")` returned nothing while the SQLite path listed
  four boiler records. `hybrid_search_kind(…, kind_filter)` now filters inside the ranking; the
  7-argument `hybrid_search(…)` remains as a wrapper, so a schema apply never breaks a running
  client.
- **A query with no words (`"!!!"`) returned the nearest vectors** on the Neon path (arbitrary
  cards); both paths now return `[]`. `CO₂` also folds to `CO2` on both engines.

### Added

- **`catalog/search-concepts.yaml`** — the query-side concept groups, read by both paths
  (`agent/library.py`) and seeded into **`og.search_concept`** by the loader. One group today:
  `carbon = carbon, co2`.
- `agent/technologies.search_text(card)` — the card's index text, one string for both paths.
- **`docs/RESPONSE-TL-S1_2026-11-23.md`** — the written response to the finding: reproduction, where
  the reported diagnosis and its proposed fix do not hold (measured), root cause, what changed,
  verification, and the recorded limitation.
- Subscript folding: `CO₂` tokenises like `CO2` on both engines.
- Tests: concept coverage and vocabulary bridging on the SQLite fixture; a parity test that asserts
  the acceptance query on both layers plus the card's full text in the Postgres index.

### Changed

- `tools/load_postgres.py`: seeds `og.search_concept` on every load, writes `search_text` for
  technology/vendor/equipment/project, and `card_search_text` → **`card_embed_text`** (the embedding
  input is unchanged on purpose — re-embedding would move every card in the vector ranking for no
  gain).
- MCP `search` description, `docs/MCP.md`, `docs/POSTGRES.md` and the `techlib-mcp` skill now say
  how the ranking works and how to phrase a query (concepts, not phrasing; qualify a bare product
  code).

### Verified

- `python tools/build.py` → **526 records valid**; `pytest -q tests` → **1,427 passed, 13 skipped**.
- Neon reloaded: 526 sources / 289 documents / 13,624 open-licence chunks / 391 cards / 537 vendors /
  37 equipment / 295 projects / 406 register / 4,391 nodes / 13,205 edges / 16,902 vectors;
  `og.search_concept` seeded (`carbon:carbon`, `carbon:co2`).
- Live on `techlib-api.hilir.app` (ZCode MCP): `carbon capture amine` → `ccs-amine-post-combustion`
  first (0.0426), `gas-amine-agr` second; `KS-1 solvent` now returns the card (4th, was absent);
  `KS-1 amine solvent` → first.
- Containers re-shipped: api `sha256:896a58f241ba…`, ui `sha256:cbb76fb9c32e…`; VPS gate
  `mygis 303, techlib-origin 403, tlea-origin 403`.

### Known limitation

- A **bare product code** is the one query the fusion does not lead with: "KS-1" is a keyword #1 but
  the 384-dim bi-encoder puts solvent-deasphalting cards ahead of it, so `KS-1 solvent` returns the
  card 4th. Qualifying it with the concept (`KS-1 amine solvent`) puts it first. Documented in
  `docs/MCP.md`; an IDF-weighted keyword score is the way to close it if it matters.

## [2026.11.21] — 2026-11-21 — Agent skill for using the MCP

### Added

- **`skills/techlib-mcp/SKILL.md`** — the `techlib-mcp` agent skill: connect (stdio /
  hosted HTTP / REST), route the question, the four rules, and the working habits that
  keep answers honest. Canonical home is **`tenunan-dev/hilir-skills`** (house rules:
  frontmatter exactly `name` + `description`, third-person description with use-when
  triggers and a Do-NOT boundary naming the sibling skills; pushed as `be4c2d5`); the copy
  here is a synced mirror, and `.claude/skills/techlib-mcp` / `.github/skills/techlib-mcp`
  are relative symlinks to it so Claude Code and Copilot discover the same file. Update
  the skill in hilir-skills, then re-sync — do not edit the mirror in place.

## [2026.11.20] — 2026-11-20 — Full techlib audit closed: callback XSS, hilir-auth 0.5.4, ranking parity, paged documents, merged duplicates

### Security

- **Reflected XSS in the sign-in-failed page (verified live, then fixed).** `deploy/frontend` interpolated `result.error` raw; hilir-auth's `callback` returns the caller-controlled `?error=` parameter **before** state validation, so `/auth/callback?error=<b>bold</b>` rendered markup from a URL. `escapeHtml` now escapes it (live probe returns `&lt;b&gt;`).
- **`@tenunan-dev/hilir-auth` 0.5.3 → 0.5.4** in all three Workers, per the 2026-11-20 Access standard (failed token exchanges relay the provider's RFC 6749 §5.2 code instead of the invented `token_exchange_failed_*`). The estate note "VPS servers pick it up on rebuild" does not apply to Workers — they deploy from this repo.
- **UI-host 401s now carry the RFC 9728 challenge** (`/api/stats`, `/api/version`), matching the API host and the container: `Bearer resource_metadata="…"`, with `error="invalid_token"` only when a credential was presented.
- **`deploy/backend` `npm test` was unrunnable as committed** (plain `node --test` + ESM cannot resolve `./proxy`) — the suite HOSTING.md names as the API-door gate. Imports now carry explicit `.ts` extensions; **5/5 pass**, two new tests cover the container-hop header shaping (retired DSN header dropped, client `x-api-key` never overrides a verified bearer, a verified estate key re-attached as Bearer).

### Ranking and data correctness

- **Neon `og.hybrid_search` had none of the SQLite fallback's boosts** — the root cause of "carbon capture amine" surfacing a membrane vendor, an enzyme project and a urea condenser while the amine card stayed outside the top 3. The function now applies `TECHNOLOGY_BOOST 1.3` and the source-region boosts (sea 1.25, apac 1.15) exactly as `library.search` does. Applied live; the same query now returns six technology cards first, amine included.
- **`og.refresh_similarity` (a DELETE+INSERT write path) was executable by `og_mcp_read`** — Postgres grants EXECUTE to PUBLIC by default and `db/readonly.sql` never revoked it. Revoked live.
- **`_range` crashed on a schema-valid figure with no `low` and no `high`** (`TypeError` in `f"up to {hi:g}"`), which would have taken down `compare_technologies`, search rows and markdown rendering. Now renders "no range recorded".
- **Malaysian duplicates merged** (Neon 299 → 295 projects): PFLNG Satu ×3 → one operating record (the copy that said "proposed" was wrong), PFLNG Dua ×2 → one, Kasawari ×2 → one record carrying gas + CCS, both sector codes, one status. The Kasawari milestone the old record called "start-up (per card source)" was the **FID** — relabelled from the source, and the injection timeline corrected (gas since Aug 2024, CO₂ injection not started as of April 2026, target as early as 2027). Card `reference_plants` updated to the surviving ids.

### MCP surface

- **`get_document(path, offset=0, limit=20000)`** — paged in characters, `total_chars` returned. The corpus holds a 2,138,151-character document; one uncapped call was unusable for an agent.
- **`list_documents(source_id=None, sector=None, limit=50)`** — the documents index (path/title/source/reuse_level/text_included), previously only reachable through the web UI.
- **`get_register_entry(entry_id)`** — single register entry by `code/slug-of-name`.
- **`compare_technologies(technology_ids=[...])`** — named cards side by side in the given order.
- **Blanks now read as gaps, not oversights**: `compare_technologies` rows carry `gaps`; project rows carry `gaps` + `stub`; equipment rows carry `gaps`; vendor rows carry `stub` (set true on `honeywell` and `honeywell-analytics`).
- **`db_catalog` states the `og` schema** with a worked example (`select count(*) from og.source`) — `og.sources` (plural) was the tester's error.
- **Glossary gained PUE, WUE, SRU and DLE** (the description named PUE/WUE/SRU/DLE; the file held none) and the docstring dropped MERCON, which the library never defined.
- **Neon row parity**: chunk rows carry the source's real `permitted_use` (was hardcoded "unstated"), equipment search rows carry `spec_metrics` (was `[]`).
- **REST**: `/api/documents` without `path` serves the index, with `offset`/`limit`; a restricted/unknown document answers **403** instead of 200-with-error-body; `/api/register/{entry_id}` added; `technology_ids` on `/api/technologies`; openapi enums gain IDC, WWT, ELE, CIV and kind `project`; the `discipline`/`region` filter caveat is documented.

### Safety and hygiene

- **Stdio now defaults to excluding full-text-restricted text** (`EXCLUDE_RESTRICTED = True`; `--include-restricted` opts out on either transport). Previously only HTTP mode set it.
- **The container's key verifier logs HTTP 429 distinctly** ("the verifier is rate-limiting us") instead of folding it into a generic key failure — Access rate-limits `/api/v2-introspect` at the edge since 2026-11-20, and the 60 s negative cache means one 429 locks a key out for that window.
- **Deploy footgun removed, same class Access closed 2026-11-19**: `deploy/edge` claimed BOTH live custom domains though it is not deployed (live probes: the PRM path 404s on the UI host). Its `routes` block is gone, its `AUDIENCE` corrected to the two-origin list, stale secrets and `src/authz.ts` references replaced. HOSTING.md now names the live pair (`og-tech-library-ui` + `og-tech-library-api`) as the only deploy targets.

### Verified and deployed

- pytest **1,424 passed, 12 skipped**; backend `npm test` **5/5**; `tsc --noEmit` clean. Neon reloaded (526 sources / 391 cards / 537 vendors / 37 equipment / 295 projects / 406 register / 16,902 vectors). Workers deployed (`og-tech-library-ui` `0cb6c392…`, `og-tech-library-api` `268bb7e4…`); containers shipped and healthy (api `118d022ee121`, ui `142453003dc5`), gate `mygis 303, techlib-origin 403, tlea-origin 403`. Live-verified: XSS escape, both 401 challenges, AUTH.md probe block, the paged document (total_chars 2,138,151, window 20,000), the PUE glossary entry, Honeywell stubs, `db_catalog` schema note, the merged Kasawari record, the ranked amine search, and a stub-flagged Malaysian project. Audit detail: `docs/AUDIT-techlib_2026-11-20.md`.

## [2026.11.18.5] — 2026-11-18 — MCP/data audit after ETS work: `library_stats` gained projects and register; separator vendor list completed

### Found and fixed

- **`library_stats` on the Neon path omitted `projects` and `register`** while the SQLite fallback included both — an agent asking "is the data current?" saw one fewer layer and different keys depending on which backend served the call. `pg.library_stats()` now returns `projects` and `register` and counts project embeddings in `vectors` (verified: 299 projects, register 406, vectors 16,906).
- **`wwt-oily-water-separators.vendors` listed only WesTech and Veolia** while its `vendor_models` carried Panam and FRC — the two model-line OEMs are now in the vendors list, so `list_vendors`/`get_vendor` cross-references match the equipment record.

### Audited clean

- `find_figures` returns the new ETS cost figures (verified the WAO 9.75M USD figure by `technology_id`); `compare_technologies(sector="WWT")` shows all four ETS cards with the "Industrial effluent treatment (ETS)" category and the TRL 8 on spent caustic; `list_vendors`/`get_equipment`/`taxonomy()`/glossary all surface the new records.

### Verified and deployed

- pytest **1,428 passed, 12 skipped**; Neon reloaded; **deployed** api `a6dbf562bc4c`, ui `e43c1d948fdf`; gate `mygis 303, techlib-origin 403, tlea-origin 403`; live `library_stats` shows all nine count keys including projects and register.

## [2026.11.18.4] — 2026-11-18 — ETS gaps closed with sources: TRL 8 for WAO, four cost figures, seven suppliers, seven model lines

### Added

- **TRL closed where a citable source exists**: wet air oxidation is **TRL 8** per Concawe Report 6/25, Table 20 ("Wet Air Oxidation — TRL 8 — Spent catalyst/caustics"); `concawe` added as a source record. For API/CPI separators, equalisation and stormwater, no citable TRL exists — the gaps stay open but now carry the searched provenance (Concawe, the IEA guide dataset and the World Bank/IHS report all checked).
- **Four sourced cost figures**: WAO system USD 9.75 million for a 10-gpm unit (2001-02 Zimpro ROM, chemical-neutralent duty — the refinery-duty gap is narrowed, not deleted); stormwater wet-pond BMP USD 35,000-75,000 per acre treated (2019 USD, EPA fact sheet) and detention storage USD 17.5-84 per m³ (EPA 832-F-01-005); equalisation basin and pumping USD 3.0 million (Montecito MBR retrofit TM6, 2022 dollars).
- **Suppliers closed**: Technip Energies (proprietary MP-WAO) and Merichem (Kenox WAO, MERICON portfolio) join the spent-caustic card — the Siirtec-Nigi gap is resolved as "absorbed into Baker Hughes, no WAO claim found"; HUBER (equalisation tank brochure) and Fluence (Aspiral scope) close the equalisation supplier gap.
- **Seven vendor model lines** on `wwt-oily-water-separators`: six Panam series (API hopper, FB, OS, OSE, OSF, TPI) with flow ranges, and the FRC CPI (up to 6,000+ GPM, 2.97-288 m² separation area). `panam-environmental` and `frc-systems` added as vendor records; WesTech and Monroe are custom-engineered and recorded as such in the gap.

### Verified

- Build **526 sources / 391 cards / 537 vendors / 37 equipment / 299 projects**; pytest **1,428 passed, 12 skipped**; Neon reloaded (16,906 vectors); live-verified the spent-caustic card through the hosted service (TRL 8, cost figure, four suppliers, narrowed gap).

## [2026.11.18.3] — 2026-11-18 — ETS combined into WWT as WWT/ETS: taxonomy, four lifecycle cards, equipment, vendors, sources

### Decision (industry-practice basis)

- **Effluent Treatment System/System (ETS/ETP) is the industrial application of wastewater treatment, not a separate discipline** — IPIECA's refining water best practices, Veolia's industrial-wastewater framing and the Indian ETP/STP/CETP vocabulary all treat it as industrial wastewater with industrial streams (desalter effluent, sour water, spent caustic, contaminated stormwater). The sector code stays `WWT`; the display identity is now **"Wastewater treatment / Effluent treatment (WWT/ETS)"**, with `taxonomy()` subtopics extended (industrial-effluent-ets, oily-water-separation, equalisation-stormwater).

### Added

- **Terminology**: 10 glossary entries — ETS, ETP, WWTP, STP, CETP, API 421, CPI, WAO, IGF, ZLD.
- **Four lifecycle cards** under a new register category "Industrial effluent treatment (ETS) — collection to discharge": `wwt-api-cpi-separators` (API 421 150-micron threshold, ≤100 mg/L design effluent, CPI to ~60 micron, 45-min residence, 0.015 m/s velocity cap), `wwt-spent-caustic-treatment` (WAO: sulfide >99.9% destroyed from 8,500 mg/L to <1, 130–260 °C and 7–86 barg windows by caustic type), `wwt-equalisation` (12–24 h retention; IPIECA "a day or so" for desalter effluent) and `wwt-contaminated-stormwater` (first-flush 25–50 mm capture).
- **Equipment**: `wwt-oily-water-separators` (API/CPI class) with the same sourced specifications.
- **Vendors**: `thermax`, `va-tech-wabag`, `praj` (industrial ETP/ZLD) and Linde's WAO added to the existing record; SUEZ extended with the MBR/UF cards.
- **Sources**: `epa-effluent-guidelines` (40 CFR 419, public domain) and `cpcb` (India discharge standards); the existing `ipieca` record extended with the WWT sector and the refining-water best-practices PDF.
- **Cross-link**: `ref-sour-water-stripping` now names its place in the ETS train (equalisation → API/CPI → biological).

### Changed

- **Produced-water cards consolidated**: `wwt-produced-water-treatment` merged into `ups-produced-water-treatment` (the 10–30 mg/L oil-in-water figure, Frames/CETCO suppliers, the Pengerang reference plant and both gaps moved); the register line removed; vendors and the Pengerang project repointed. Produced water is now recorded once, in upstream facilities.

### Verified

- Build **525 sources / 391 cards / 535 vendors / 37 equipment / 299 projects**; pytest **1,426 passed, 12 skipped**; Neon reloaded (16,903 vectors); **deployed** api `ff9cd4c65a2e`, ui `1e5b5ca93802`; gate `mygis 303, techlib-origin 403, tlea-origin 403`; live-verified taxonomy(), the ETS glossary entry and the new API/CPI card through the hosted service.

## [2026.11.18.2] — 2026-11-18 — MCP descriptions audited agent-first; nine stale or thin descriptions rewritten

### Changed

- Every tool docstring audited from an agent's point of view (what it returns, what the parameters mean, what an empty result means). Nine were insufficient and are rewritten: `search` (kinds list is exact — anything else returns empty; a wrong sector code silently returns empty, so call `taxonomy()` first; limit caps at 50; rows are lean summaries), `list_equipment` (the stale "(starting with boilers)" replaced with the real breadth — 36 classes including ammonia/urea), `list_technology_register` ("about 300" → 400+ entries, codes via `taxonomy()`), `library_stats` (now names technologies/vendors/equipment/projects and explains the Neon-vs-baked-index difference), `get_project` (capex with dollar year added to the field list), `list_projects` (rows are summaries — capex and milestones live in `get_project`), `get_document` (full-text-restricted text is withheld by design, not a fetch failure), `list_by_tag` (inventory-vs-search purpose and row contents), `list_vendors` (brand-alias guidance inline). `get_source` names its fields.
- The same two stale strings in the REST OpenAPI (`/api/register`, `/api/stats`) updated for parity.

### Verified

- pytest **1,419 passed, 12 skipped** (descriptions are strings; no behaviour change).
- Deployed: api `336e6496dfe2`, ui `8d4cdecdcaca`; gate `mygis 303, techlib-origin 403, tlea-origin 403`; live OpenAPI confirms the corrected strings.

## [2026.11.18.1] — 2026-11-18 — MCP realignment: `search(kind="project")` actually works, and `list_projects` gains a country filter

### Fixed

- **`search(kind="project")` returned empty on the live path.** The tool docstring and the SQLite fallback both promised projects, but the Neon `hybrid_search` union never included the `project` table, and `pg.search_library` dropped the kind from its kind list with no enrichment branch. Found by testing the hosted service after the 2026-11-17 content work. Fixed in `db/schema.sql` (project branch in the union, project admitted through the reuse-level pass-through) and `agent/pg.py` (project kind + a project enrichment branch rendering status, country, location and capacities).

### Added

- **`list_projects(country=...)`** across MCP, REST (`/api/projects?country=`) and the web projects page. The filter canonicalises mixed record spellings through `projects.country_matches` — "US", "USA" and "United States" all match; a two-letter code matches only through the alias map, never as a stray substring ("ES" no longer matches "United **s**t**at**es" — a bug caught by the new tests during the first cut).

### Verified

- 3 new tests in `tests/test_mcp_tools.py` (search finds projects, country filter, static guard on the schema's project branch); pytest **1,419 passed, 12 skipped**.
- `db/schema.sql` applied to Neon (function body verified to contain the project branch).
- Deployed: api `3ff265770d33`, ui `21f4397e63ea`; gate `mygis 303, techlib-origin 403, tlea-origin 403`; live-verified `search("Donaldsonville ammonia", kind="project")` returns both plants with capacities, and the country filter passes the new tests against the baked index.

## [2026.11.17.9] — 2026-11-17 — last four content gaps: urea capex, ASU energy, model lines, NA trade

### Added

- **Urea-plant-only capital cost**: USD 42.9 million for a 460 kt/yr reference urea plant (about USD 93 per t/yr derived), from an open 2025 techno-economic thesis citing Green Chemistry 2024; price year not stated in the source. The costs gap was narrowed to independent corroboration with an explicit dollar year.
- **ASU specific energy**: 245 kWh per tonne of contained oxygen (>99.5% purity, conventional cryogenic ASU, Linde/IEAGHG 2009) on the `air-separation-unit` equipment record, with the oxygen-vs-nitrogen basis made explicit; the remaining gap is now nitrogen-basis kWh/t N2.
- **26 per-vendor model lines** across all eight ammonia/urea equipment classes: Topsoe S-200/S-300 and radiant-wall reformer, KBR 105-D converter and KRES, Uhde A30/A20 converter and primary reformer, Linde NOVON/LION/SPECTRA/INSPIRE/LOGO, Air Liquide SIGMA/Yango/APSA, Air Products cryogenic ASU, plus Stamicarbon LAUNCH MELT/pool/prilling/granulation, Toyo ACES21/ACES21-LP/VSCC/spout-fluid, Casale HYPER-U/SPLIT FLOW LOOP/GREEN GRANULATION and Saipem Snamprogetti lines.
- **North American trade figures** on `pch-ammonia-urea`: US ammonia imports 1.9 Mt N and exports 1.1 Mt N (2025e), 5% net import reliance, Canada 49% / Trinidad 47% of import sources (USGS MCS 2026); US seaborne urea imports 4.75 Mt in FY2025-26 (Argus citing US Census, summary only); Canadian ammonia exports to the US 0.959 Mt (2019, Fertilizer Canada).

### Note

- **UN Comtrade, USITC DataWeb and trade.gov** remain unavailable (licence restriction, JS shell and CAPTCHA respectively); no trade figure was estimated from them.

### Published

- Build 523/388/532/36/299; pytest **1,416 passed, 12 skipped**; Neon reloaded (15,116 chunks, 16,894 vectors).

### Artifacts

- All derived artifacts regenerated after the final content pass: `catalog/*.jsonl` and `catalog/index/*` via `tools/build.py`; `build/library.db` and `build/embed-cache.db` via `agent/library.py build` and `agent/embed.py --incremental` (0 missing); Neon reloaded; `build/public` via `agent/export_public.py` (239 open documents exported, 50 restricted left out); and `build/dataverse/*.csv` via `tools/export_dataverse.py --include-restricted` (388 technologies, 523 sources, 289 documents with text). `build/` is gitignored — the Dataverse CSVs are local outputs for the owner's import, not repository content.

## [2026.11.17.8] — 2026-11-17 — mining pass: IEA Roadmap, EPA emissions, GCCSI status, market benchmarks

### Added

- **`pch-ammonia-urea` now carries the IEA Ammonia Technology Roadmap figures**: global demand 185 Mt (2020) rising to 230 Mt (2050 SDS); ~70% of ammonia used for nitrogen fertiliser; urea ~55% of ammonia demand; average direct CO2 intensity 2.4 t CO2/t NH3 with a by-route table (SMR 1.8, ATR 1.6, coal 3.2, CCS routes 0.1-0.2, electrolysis 0); 2020 average energy intensity 46 GJ gross / 41 GJ net per t NH3; North America production 21 Mt rising to 23 Mt; gas-SMR reference-plant capex USD 1,675 million for 875 kt/yr (2021).
- **National market context** on the same card: US nitrogen production 13,816,258 t N (2024) and Canada 3,571,100 t N (2024) from FAOSTAT; urea benchmark USD 420/t (Middle East FOB, October 2026) and US Henry Hub gas USD 2.96/mmbtu from the World Bank Pink Sheet.
- **`h2-green-blue-ammonia` costs filled**: electrolysis LCOA USD 525-1,170/t NH3 (2021), electrolysis plant capex USD 2,065 million for 875 kt/yr, and the 10-115% near-zero-route cost premium; direct CO2 intensity 0-0.2 t CO2/t NH3 for electrolysis and CCS routes.
- **EPA GHGRP 2023 reported emissions on six plants**: Donaldsonville 9,475,266 t CO2e; Koch Enid 2,379,962; Nutrien Geismar 1,666,091; LSB El Dorado 1,027,772; LSB Pryor 427,703; Beaumont (OCI site) 723,476 — each with its EPA facility ID and subpart-PP status.

### Changed

- **GCCSI cross-checks recorded in project notes**: Blue Point as "Under Evaluation" in the Nov-2024 report (pre-dating the April 2025 FID), LSB El Dorado as "Lapis Energy El Dorado" (0.45 Mtpa CO2, deep saline), Redwater as "WCS Redwater" (0.3 Mtpa CO2, EOR, operational 2020), and a separate CF Donaldsonville clean-ammonia project distinct from the operating complex.

### Note

- **UN Comtrade yielded no figures**: the public page is a JS shell and the licence prohibits automated downloading, so the trade half remains a recorded gap rather than an estimate.

### Verified

- `tools/build.py`: 523 sources, 388 cards, 532 vendors, 36 equipment, 299 projects; `pytest -q tests`: **1,416 passed, 12 skipped**.

### Published

- Neon reloaded from the local index; SQL verification: `og.source` 523, `og.technology` 388, `og.vendor` 532, `og.equipment` 36, `og.project` 299, `og.chunk` 15,116 (100% vectorised), `og.technology_figure` 1,168, `og.register_entry` 403, `og.node` 4,369, `og.edge` 15,075 (the loader's 13,135 plus `similar_to` edges). All four NA producer records and seven NA project records present. No container rebuild needed for a data change.

## [2026.11.17.7] — 2026-11-17 — fertiliser source layer: eight verified-open sources added, and OSTI unblocked

### Added

- **Eight source records** verified reachable and licence-checked on 2026-11-17: `epa-class-vi` (Class VI CO2 injection permits), `faostat` (FAO fertilizer production/consumption), `un-comtrade` (ammonia/urea trade; licence prohibits automated download, so catalog-only), `world-bank-pink-sheet` (monthly urea and gas prices, CC BY 4.0), `canada-cer` (Canadian energy data), `enhance-energy` (Alberta Carbon Trunk Line operator), `farmdoc-daily` (US anhydrous ammonia and crop economics) and `usda-ers` (fertiliser market and nitrogen-import analysis).

### Changed

- **152 technology cards corrected**: the gap `where` entries that cited OSTI.GOV as `access: blocked` now say `open`, because OSTI returns HTTP 200 and its DOE/NETL reports are reachable. The stale label had propagated from an earlier session.

### Verified

- `tools/build.py`: **523 sources**, 388 cards, 532 vendors, 36 equipment, 299 projects.
- `pytest -q tests`: **1,416 passed, 12 skipped**; incremental embed **8 embedded, 16,886 reused, 0 missing**.

## [2026.11.17.6] — 2026-11-17 — ammonia/urea: costs, stoichiometry, six US/Canadian plants and eight equipment classes

### Added

- **Five source records** for the fertiliser layer: `ifa` (International Fertilizer Association), `tfi` (The Fertilizer Institute), `aapfco`, `usgs-mcs-nitrogen` (USGS Mineral Commodity Summaries nitrogen chapter, public domain) and `fertilizers-europe` (EFMA successor).
- **Koch Fertilizer** vendor record (Wichita, Kansas; five US production facilities plus one in Canada; more than 12 Mt/yr distributed).
- **Six North American plant project records**: `nutrien-geismar` (US; 0.6 Mt/yr ammonia, 0.4 Mt/yr urea), `nutrien-redwater` (Canada; 1.0 Mt/yr ammonia, 0.7 Mt/yr urea, low-carbon ammonia to the Alberta Carbon Trunk Line), `lsb-el-dorado` (US; 493,000 t/yr ammonia plus a 400–500 kt/yr CO2 blue-ammonia CCS project), `lsb-pryor` (US; 246,000 t/yr ammonia), `koch-enid` (US; 1,700 and 1,900 t/d ammonia, 4,000 t/d urea) and `woodside-beaumont-new-ammonia` (US; 1.1 Mt/yr, first ammonia December 2025).
- **Eight equipment classes** opening the ammonia/urea equipment layer: `ammonia-synthesis-converter`, `steam-reformer`, `air-separation-unit`, `urea-reactor`, `urea-co2-stripper`, `urea-carbamate-condenser`, `urea-prilling-tower` and `urea-fluid-bed-granulator`, each with sourced specification ranges.

### Changed

- **`pch-ammonia-urea` deepened**: urea stoichiometry (0.567 t NH3 and 0.733 t CO2 per t urea), urea steam 570–800 kg/t and Stamicarbon <566 kg HP steam/t; ammonia BAT energy 29.3 GJ LHV/t; ammonia-plant capex 1,390–2,415 USD/(t NH3/yr) for gas reforming, 1,640–2,855 with CCUS and 3,190–5,540 for coal with CCUS (2024); gas-based ammonia production cost 110–340 USD/t (dollar year not stated). The card now carries **seven North American reference plants** instead of none. The costs gap was narrowed to the urea-plant-only capital cost, which remains unrecorded.

### Verified

- `tools/build.py`: 515 sources, 388 cards, 532 vendors, 36 equipment, 299 projects.
- `pytest -q tests`: **1,416 passed, 12 skipped** after `agent/library.py build` and an incremental embed pass (35 embedded, 16,851 reused, 0 missing).

## [2026.11.17.5] — 2026-11-17 — ammonia/urea: North American producers and the two US plants filled in

### Added

- **Three North American nitrogen-producer vendor records**: `cf-industries` (world's largest ammonia producer; Donaldsonville complex with six ammonia and five urea plants, nearly 8 Mt/yr nitrogen products), `nutrien` (more than 7 Mt/yr gross ammonia nameplate across 11 nitrogen facilities in Canada and the US plus Trinidad) and `lsb-industries` (Oklahoma City; El Dorado, Cherokee and Pryor plants; blue-ammonia and El Dorado CCS programmes). Each is an operator record with cited sources.
- **North American reference plants on two cards**: CF Industries Donaldsonville on `pch-ammonia-urea` and the Blue Point Complex (Louisiana) on `h2-green-blue-ammonia` — the first US entries on those cards.

### Changed

- **`cf-donaldsonville` project enriched** with location, a nearly 8 Mt/yr nitrogen-products capacity, the CF Industries owner link, and `pch-ammonia-urea` in its technologies.
- **`blue-point-complex-cf-industries-jera-mitsui-jv-louisiana` project enriched** with structured 1.4 Mt/yr ammonia and 2 Mt/yr CO2 capacities, the USD 4 billion capex with dollar year 2025, an April 2025 FID milestone and the CF 40% / JERA 35% / Mitsui 25% ownership split, all from the IEA GHR 2025 source already on the record.

### Note

- Remaining NA gaps: Koch Fertilizer, OCI and Ascend producer records (Koch's site is JavaScript-only, OCI returned 508 and Saipem/Maire are captcha- or block-gated on 2026-11-17), additional US plants as project records, and the ammonia/urea equipment classes.

## [2026.11.17.4] — 2026-11-17 — MCP surface widened to 24 tools, with an agent routing guide

### Added

- **`find_figures`** — every cost and performance figure on the cards, one row per figure with metric, range, unit, year, basis and source url; filters by kind, sector, card, text and unit.
- **`taxonomy`**, **`list_glossary`** / **`get_glossary_term`**, **`list_standards`** / **`get_standard`** — the reference layers that were only reachable through SQL before.
- **Six REST endpoints and OpenAPI entries** mirroring the new tools, so non-MCP clients get the same functions.
- **[docs/MCP.md](docs/MCP.md)** — the agent-facing manual: the four rules, question→tool routing for all 24 tools, a parameter-and-shape reference, three worked answers, the REST mirror, and troubleshooting.

### Changed

- **MCP instructions rewritten** into a routing guide with explicit rules: cite the url, respect `reuse_level`, never state a figure without its basis, report a gap instead of estimating, and treat register maturity as indicative until a card exists.

### Deployed

- api `699b9db070c7`, ui `32d76b078d98`; gate `mygis 303, techlib-origin 403, tlea-origin 403`; `/api/openapi.json` live-verified to advertise all six new paths.

## [2026.11.17.3] — 2026-11-17 — performance drained: 105 figures, gaps 130 → 2

### Added

- **One hundred and five performance figures** across power and storage, rotating equipment and gas processing, petrochemicals and materials, data centres and civil works, upstream, midstream and instrumentation — each from a cited source (EIA, NREL, IEA, IRENA, ISO, NORSOK, API, IEC, licensors, peer-reviewed).
- The library now carries **871 performance figures** across 388 cards.

### Changed

- Performance gaps **130 → 2**. The two that remain are blocked by cause: the BASF/SABIC/Linde electric steam cracker has published design targets but no measured run data, and the Benfield hot-potassium-carbonate card needs a licensor-neutral simulation the BRE comparison does not provide.

## [2026.11.17.2] — 2026-11-17 — performance pass 1: 23 figures across CCS, hydrogen and refining

### Added

- **Twenty-three performance figures with cited sources**, closing as many gaps: Allam cycle capture and efficiency, biochar 100-year durability, calcium looping and CLOU energy penalties, water-lean and enzyme solvent regeneration energy, high-purity compression energy, MCFC separation rate, oxyfuel cement SPECCA, Sleipner injection rate, syngas capture efficiency, cement carbonation depth, urea CO2 demand, biogas reforming yield, co-electrolysis power and stack life, liquid hydrogen boil-off, RWGS conversion, alkylate octane, FCC naphtha octane loss, RFCC capture rate, HEFA SAF GHG intensity, digital-twin savings and visbreaking conversion.

### Changed

- Performance gaps **130 → 107**; the library now carries **766** performance figures across 388 cards.
- Two entries are weaker and labelled: the 30% digital-twin saving is a cross-sector review bound, and the compression figure is derived from NETL's quoted power and flow rather than stated as specific energy.

## [2026.11.17] — 2026-11-17 — the process class drained: 116 cards cited, gaps 119 → 3

### Added

- **A cited process sequence on 116 more cards**, in seven parallel research batches spanning upstream, CCS, hydrogen, petrochemicals, refining, gas processing, materials, digital/instrumentation, midstream and safety. Sources are licensors (Topsoe, Air Liquide, Lummus, Axens, thyssenkrupp, Siemens Energy, Linde), agencies (IEA, NETL, IEAGHG, USGS, DOE, PNNL, SINTEF, Fraunhofer, DNV, ABS), standards bodies (API RP 535/555/1130, Std 617, ASME V, ISA/IEC 62443, IOGP S-715/CFIHOS, DNV-ST-F101, HSE HSG176) and peers-reviewed work.

### Changed

- Process gaps **142 → 133 → 119 → 3**. The three that remain are the ones already narrowed for cause: pipeline field coatings outside IOGP S-715 (needs ISO 21809), powership shore-connection detail Karpowership does not publish, and frac packing, which SPE PetroWiki does not cover.
- This settles the previous entry's question: the 131 "boilerplate" gaps were citable after all — 116 of 119 closed in one session.

## [2026.11.16.10] — 2026-11-16/17 — process sample-audit: 15 cards, 14 cited, one narrowed

### Added

- **Citable process sequences on 14 of 15 sampled cards**: USGS OFR 2006-1024 (basin modelling workflow), IEA Bioenergy Task 40 (BECCS chain), thyssenkrupp Uhde (urea train), Wärtsilä (BOG reliquefaction cycle), Nordsol (bio-LNG chain), IOGP S-715 (coating and lining application), CMG (spatial history matching), OneSubsea (subsea electrification), an open-access biochar pyrolysis review, a Celanese acetic-acid flowsheet, HPCL direct crude cracking, PCE (APC/RTO stack), API 15S RTP construction, and Ohioline algal fuels.

### Changed

- **A correction to the previous entry's framing**: these boilerplate gaps are not merely provenance flags — 14 of 15 were citable, at roughly 15 cards per research run. Process gaps 142 → 133 → 119.
- One card narrowed, not closed: IOGP S-715 excludes pipeline and flowline coatings, which is half of what `mat-coatings-linings` covers; that half stays open pending ISO 21809.
- Two sources are weaker than the rest and say so in the card: a CO2-storage vendor case standing in for an oil-field workflow, and a purification patent standing in for a licensor process description.

## [2026.11.16.9] — 2026-11-16 — process provenance: 11 cited, 9 gaps closed, 131 exposed as boilerplate

### Added

- **Process sources cited on eleven cards**, each with a note naming what the source actually documents: ExxonMobil fluid-bed MTG, NORSOK D-010 chapter 9 barrier philosophy, Linde MFC cascaded cycles, Houdry Catadiene, Caterpillar PV/battery/diesel dispatch, Westinghouse microreactor deployment, GE TM2500, the ORC cycle, Karpowership's connection model, SPE PetroWiki sand control, and the IBP/ANP abandonment guideline.

### Changed

- Nine process gaps closed; two narrowed because the source is partial (PetroWiki has no frac packing; Karpowership publishes no cable or protection detail). Process gaps 142 → 133.

### Found

- **131 of the 142 process gaps are the same sentence** — "process steps and equipment are general engineering practice, not taken from one source". They are provenance flags rather than missing data, and closing them is a modelling decision for the owner, not 131 research tasks.

## [2026.11.16.8] — 2026-11-16 — cost pass 2: power, gas, CCS and data centres

### Added

- **Fifty cost entries across 50 cards**, agency-first: EIA/Sargent & Lundy overnight capital (advanced reactors, aeroderivative and heavy-duty gas turbines, SMR, lithium-ion BESS), NREL ATB (hydropower, 2023 USD), INL (microreactors), IEA-PVPS (floating PV), World Bank (HVDC per km), IEAGHG and GCCSI (amine, MCFC, enzyme, calcium looping, compression, CO2 shipping, electroreduction), NETL, OIES (FLNG), World Bank (micro-LNG), Methanol Institute, plus vendor/analyst figures where nothing better exists.
- **Cost gaps 265 → 238**; 171 cards now carry 272 cost figures.

### Changed

- **Twenty gaps narrowed, not closed**, where the published number answers a neighbouring question: LCOE instead of capex (tidal, powerships), module cost instead of plant capex (perovskite), per-kW-of-IT instead of per-kW-of-cooling (D2C, rear-door), equipment-only instead of installed (UPS), coal oxyfuel instead of cement, IGCC pre-combustion instead of natural-gas AGR.
- Scope traps recorded in the basis rather than smoothed: LAES per kW not per kWh, VPP as a 40–60% cost ratio, undated ORC and molten-salt figures, Kasawari from secondary commentary.
- A 2026 trade range for modular engine plants was found and **rejected again** (no methodology), keeping that gap open and consistent.

### Fixed

- Six cards failed the dollar-year test because undated USD figures lacked the phrase it looks for; the basis text was corrected rather than the year invented.

## [2026.11.16.7] — 2026-11-16 — 57 reference plants; project layer 241 → 293

### Added

- **Fifty-seven named reference projects linked to cards**, each with capacity, year, status and a source page: power (Keadby 2, Hamriyah, Velika Ciglena, Fântânele-Cogealac, Karpowership, Next Pool VPP), hydrogen (Enapter, Air Products Edmonton, Korskro, GoBiGas, GoBiGas-scale HTL, Ensus Wilton, FirstElement Oakland, CF Donaldsonville), CCS (CHEERS, Quest, OCOchem, Covestro, Mission Zero, DMX Dunkirk, Resolute, CarbFix2, Aquistore, Northern Lights), gas processing (Gorgon, Snøhvit, Lubmin, Ichthys, Shah, Quest Kirishima, Rolande) and midstream (Trans Mountain, Hawtah RTP, Gagarin Prospect, FPSO Egina, Islay ETH-PiP, Yamal–Europe, TAPS, BRUA, Christophe de Margerie, MGC Antwerpen, US SPR, Sullom Voe, Bergermeer) plus data-centre power (GW Ranch, Google–Kairos, Lancium Abilene).
- **Fifty-two new project records**; five existing ones (Quest, CarbFix, Northern Lights, Snøhvit, Google–Kairos) were extended rather than duplicated. Projects 241 → **293**.

### Changed

- **Seven "plants" are recorded as announced, commissioning or under construction, and one as suspended** — GoBiGas is mothballed, the Powertech trailer is a product unveiling, not a deployment. Conflicts are shown rather than averaged: Quest 1.0 vs 1.2 Mt/yr, Snøhvit 750k vs 700k t/yr, Shah 9,900 vs 9,200 t/d sulfur, Bergermeer 4.1 vs 4.3 bcm, Sullom Voe tank/capacity figures, Karpowership 470 vs 450 MW, Bisha 29.5 vs 20 MW, Velika Ciglena 17.5 gross vs 10 net.
- Reference-plant gaps **147 → 90**.

### Fixed

- Milestones were written as `year`/`name` when the schema requires `event`/`date`; 50 records failed validation and were normalised before publishing.

## [2026.11.16.6] — 2026-11-16 — TRL from the IEA guide; silent gaps made explicit

### Added

- **Twenty-three TRLs with cited IEA Clean Energy Technology Guide rows**, covering CO2 storage monitoring, MCFC capture, mineralisation, biogas upgrading, pressure-vessel hydrogen storage, first-generation biofuels, heat-pipe SMRs (as the closest class to microreactors, stated as such), ORC, LH2 carriers, salt-cavern storage, acid-gas removal, mini-LNG, GTL, CNG/LNG vehicle fuel, satellite methane monitoring, flare gas recovery, digital twins, UHV, solar-plus-storage and anaerobic digestion. Cards with a TRL: 107 → **132**.

### Changed

- **95 cards that carried no TRL and no gap now state why.** The IEA guide's scope is energy-transition technology, not oil-and-gas process units or data-centre hardware, so those cards name what was searched and carry the rule "do not infer a TRL from commercial maturity". Recorded TRL gaps therefore rose 203 → 256: the backlog did not grow, it stopped being invisible.
- Rejected three tempting automated matches that were different technologies wearing the same words (nitrogen reduction for CO2 electroreduction; LOHC for compressed tube trailers; AD *without* upgrading for the biogas-upgrading card).

### Fixed

- My own backfill read a stale index and left 23 cards holding a TRL *and* a TRL gap; a consistency query caught it and it was cleaned before publishing.

## [2026.11.16.5] — 2026-11-16 — the electrical sector: 15 cost figures, ELE vendor queue emptied

### Added

- **Fifteen sourced cost figures across the ELE cards** (10 gaps closed, 5 narrowed): transmission lines by voltage with terrain adders (MISO, 2023 USD), UHV/EHV substation bays and per-MVA (ACER, 2023 EUR), HV switchgear bays, MV feeder bays (MSEDCL 2024-25), transformers per MVA by class (MISO), substation relay room with SCADA (Western Power), gas turbines open and combined cycle (EIA/Sargent & Lundy overnight capital), standby power per kVA, the Ex-rated equipment premium (+150–300%) and subsea umbilicals (~$1M/km).
- **GSO and TNB as operator/utility records** — GSO is a ring-fenced entity inside TNB operating the Peninsular grid under s.22A of the Electricity Supply Act 1990, not an independent vendor.

### Corrected

- **Hyundai Electric was already registered** as "HD Hyundai Electric" from an unverified 2026-11-13 citation, which is why the card's supplier name never matched and the queue kept listing it. The record is now verified from the working domain (hyundai-electric.com fails TLS), carries the "Hyundai Electric" alias, and the duplicate I first wrote was deleted.

### Published

- Neon reloaded: 510 sources / 289 documents / 15,116 chunks / 388 cards / **528 vendors** / 241 projects; 4,575 nodes, 13,395 edges, 16,811 vectors.

## [2026.11.16.4] — 2026-11-16 — the data-centre vendor cohort; IDC queue drained

### Added

- **Fifteen vendor records** closing every remaining IDC queue name: Asperitas, Boyd, Caterpillar, CoolIT Systems, Enel X, GRC, GridBeyond, LiquidStack, Motivair, Munters, NVIDIA, STULZ, Submer and Uptime Institute, plus one Legrand record carrying Raritan, Server Technology and Starline Power as aliases. Vendors 511 → **526**; the IDC queue is empty.

### Corrected

- **Motivair is a Schneider Electric company** (75% closed 28 Feb 2025, 25% due 2028), not Chart Industries — the earlier attribution was wrong on every page read.
- **LiquidStack was acquired by Trane Technologies** (completed 3 Mar 2026) and **CoolIT is being acquired by Ecolab** (agreement 20 Mar 2026, about $4.75bn, completion unconfirmed); **Boyd's thermal business went to Eaton** for $9.5bn; **Enel X is reorganised rather than sold**, with North American demand response now under Enel North America.
- Attributions that no page supports are flagged rather than smoothed: Boyd's cold-plate/coolant-loop role is unconfirmed (its data-centre content is EMI/RFI shielding), and **Asperitas is trading and funded**, not insolvent — that premise was checked in English and Dutch and not corroborated.

### Published

- Neon reloaded: 510 sources / 289 documents / 15,116 chunks / 388 cards / **526 vendors** / 241 projects; 4,583 nodes, 13,399 edges, 16,809 vectors. SQL-verified, including all 15 new IDC vendors.

## [2026.11.16.3] — 2026-11-16 — wastewater cost fills; only sourceless gaps left open

### Added

- **Twenty-five cost figures across the wastewater sector**, each from a page read this session: SBR (installed $/gal, 1998 USD), trickling filters (construction $/mgd, ~1990), BNR (retrofit capital $/mgd by size, 2006), DAF, MBBR, aerobic granular sludge (NIS/m3/d, 2020), lamella clarifiers, nanofiltration and ultrafiltration ($/gpd, 2018), RO reuse train ($/gpd, 2013), forward osmosis (EUR/m3), advanced oxidation ($/1,000 gal), ozone ($389,000 per mgd, 1998), chlorination (capital + O&M, plus a derived chemical-only $0.017–0.066/m3), brine concentration by MVC ($3.6–6.1/m3, 2024), ZLD ($0.64–1.41/bbl, 2025), sludge drying, incineration, thickening, struvite recovery and headworks screening.
- **Derived figures are labelled as derived and show their arithmetic** — the activated-sludge electricity cost, the chlorination chemical cost, the UV and headworks $/m3/d normalisations, and struvite $/kg P. Where a source omitted the design flow (the EPA UV fact sheet), no $/m3/d was invented.

### Published

- Neon reloaded with the session's data: 510 sources / 289 documents / 15,116 chunks / 388 cards / **511 vendors** / 403 register entries / 28 equipment / **241 projects**; 4,568 nodes, 13,366 edges, 16,794 vectors (45 newly embedded, 0 missing). No container rebuild — the containers read Neon live.
- **The scheduled `refresh` job was still firing**: GitHub runs schedules from the default branch, so removing the crons on a feature branch did nothing and a run failed on `main`. All three workflows are now disabled at the platform level (`gh workflow disable`), which is branch-independent.

### Changed

- **Costs gaps 300 → 275**; on WWT cards 31 → 7. The seven that remain each state exactly what is missing and why: no source prices an IC reactor or a de-oiling produced-water train per unit; UASB and IC figures sit behind a bot-blocked Wiley paper; a chlorination chemical cost needs a dose; sludge-digestion capital per dry tonne is unpublished; pinch-study fees are confidential.
- `pwr-modular-engine-plants` keeps its costs and TRL gaps after a third search, now with the evidence named: EIA's AEO2025 capital-cost report has no reciprocating/modular line, the DEA catalogue page 404s, ESMAP's study is 403, and no agency grades modular packaging separately from engines.

## [2026.11.16.2] — 2026-11-16 — vendor queue corrected; 12 WWT vendors; gas-engine and CHP gaps closed

### Added

- **Twelve wastewater vendor records**, each from pages read: Gradiant, Kemira, Modern Water, Oasys Water, Mitsubishi Chemical Aqua Solutions, Frames Group, CETCO, Aqua-Aerobic Systems, Hydro International, GHD, Headworks BIO and Primozone. Vendors 499 → 511; the WWT coverage queue is empty.
- **Gas-engine costs, two independent figures**: EPA Catalog of CHP Technologies (total installed, 2013 USD, 100 kW $2,900 → 9.3 MW $1,433) and US DOE's 2023 fact sheet (2020 USD, 35 kW $4,250 → 4.5 MW $2,000). Recorded separately with their dollar years rather than averaged — the two agencies differ by ~25% at the small end.
- **Two named CHP reference plants with project records**: Dresden-Reick (94 MW electrical / 84 MW district heating, 2022) and Bremen swb (105 MW / 93 MW, delivery mid-2022 — a delivery date, not a stated COD).
- TRL 9 with cited sources for gas engines (DOE "mature technology", 2,700 US sites) and for cogeneration (IEA ETP Clean Energy Technology Guide, trigeneration/CCHP row).

### Fixed

- **The vendor coverage queue was overstating the backlog by 19 records.** `name_key` compared exact normalised names, so `Bauer` never matched `BAUER Maschinen`, `Flottweg` never matched `Flottweg SE`. Word-boundary prefix matching in either direction now applies to both the queue and the coverage statistic: the queue fell from 56 to 37 names on that change alone, and the "cards with a directory vendor" figure rose 352 → 357.
- ADI Systems and Biothane were Veolia brands sitting in the queue; they are now aliases on the Veolia record, with `wwt-anmbr` and `wwt-uasb` added to it, instead of duplicate company records.

### Changed

- `pwr-modular-engine-plants` keeps its costs and TRL gaps, but with precise reasons: no open source states a modular-vs-conventional $/kW delta, and no agency assigns a TRL to the packaging as distinct from the engine. The process gap closed, with its provenance recorded in the card notes.

## [2026.11.16] — 2026-11-16 — GitHub out of the deploy path; containers build on the Mac

### Changed

- **GitHub is repo storage only** (decision #39). The owner's Actions quota is exhausted, so no workflow may run on a push, a tag or a schedule: `validate.yml`, `refresh.yml` and `images.yml` are all `workflow_dispatch` only. `refresh.yml` keeps its collection commands in the file header so they can be run locally; `images.yml` is marked superseded but kept as the reference recipe for the two Dockerfiles.
- **Containers ship Mac → VPS, no registry.** New `deploy/local-images.sh` builds both images for `linux/amd64` with the ghcr tags the VPS compose already references, streams them in one `docker save | gzip | ssh 'gunzip | sudo vps load'`, then activates with `sudo vps up techlib` — never `vps deploy`, which pulls ghcr's `:latest` over the loaded image. That frozen ghcr pair is the rollback path while nothing publishes there.
- A local build is cheap: the two Dockerfiles share identical final stages, so the api image reuses the ui layers, and every dependency resolves to a manylinux x86_64 wheel, so nothing compiles under emulation. The pair builds in a few minutes, not the tens feared. The 4 GB VPS still never builds them.
- Docs swept for the new path: `AGENTS.md`, `docs/HOSTING.md`, `docs/DEVELOPMENT.md` §5c, `docs/ARCHITECTURE.md`, `docs/STATUS.md`, `README.md`, and the `validate`-failure troubleshooting row that no longer applies.

### Fixed

- **A moved checkout no longer 404s every document.** `build/library.db` records the corpus root as an absolute path, so moving `~/Documents/VibeProject` → `~/VibeProject` made `library.get_document` resolve every document against a deleted directory. It now falls back to the checkout's own `ROOT` when the baked root does not resolve.
- The move's two other casualties: 30 `.venv/bin` console scripts pointed at the venv's original `og-tech-sources` path (bad interpreter) and were repointed at the venv's own `python3`; 37 `.pyc` files carried the old absolute path in their code objects, which made pytest import every module from the deleted tree — caches cleared.

### Deployed

- api `sha256:808e2f5b8025…`, ui `sha256:5d2804494ce1…`, both `Up (healthy)` after `sudo vps up techlib`; gate `mygis 303, techlib-origin 403, tlea-origin 403`; PRM 200, MCP 401 with a proper `www-authenticate` challenge, bad token 401, UI `/` 303 → `/login`; VPS disk 54% → 57%.

## [2026.11.14] — 2026-11-14 — the gap register made visible; 15 cards filled; 10 IDC cards authored

### Added

- **Ten IDC cards** — AI load profiles, PUE/WUE benchmarking, utility feed and on-site substation, MV switchgear and busway, rack power distribution, air cooling, rear-door heat exchangers, free cooling and economisers, immersion cooling, and on-site solar plus storage. Each rests on sources read this session: the IEA *Energy and AI* report, the Uptime Institute 2025 survey, Vertiv, ABB, Starline, Server Technology and Submer. Register uncovered 17 → 7.
- **`/sources` shows document coverage**: a Docs column, a with-documents count and a coverage filter. 483 of 510 catalogued sources hold no full text, and nothing on the site said so.
- **`/register` marks uncovered entries** with a warn pill and filters by card state; uncovered rows previously read identically to covered ones.
- Authored summaries for the 28 arXiv full-text documents, which carried raw conversion stubs ("Full-text conversion of arXiv X. Abstract: …") as their summary.

### Changed

- **`/gaps` now includes register entries with no card.** The page passed `include_no_card=False`, so the 20 IDC technologies with no card — the library's biggest structural hole — were invisible on the only page meant to show gaps. Groups are ordered by triage weight: uncovered entries first, then the cards carrying most open inputs.
- **Three duplicate IDC register rows removed** and their original topics linked to the existing cards by alias. An earlier session had appended rows matching its cards instead of linking the originals, which left those originals permanently uncovered.
- **CIV audited**: all ten CIV cards held zero gaps while carrying no cost, no TRL, almost no performance data and no reference project — the only sector with an empty register. 29 real gaps now recorded.

### Fixed

- Costs recorded on 15 cards from sources actually read: 11 on electrical cards reusing the owner-accepted export-price figures already held on the equipment records, and 13 EPA fact-sheet figures across 8 WWT cards (package plants, SBR, MBR, belt filter press, multi-stage digestion, incineration, gravity thickening, ozone). Two ELE and two WWT costs gaps close outright.

## [2026.11.13.9] — 2026-11-13 — Switchgear datasheets verified in-browser; all six electrical classes priced

### Added

- **Datasheet values for all four MV switchgear families**, read from the manufacturers' own pages in an interactive browser: **Eaton Xiria 630** (3.6-24 kV, 630 A, Ipk 50 kA, Icw 20 kA/1 s or 3 s, IAC AFLR 21 kA/1 s, LSC2/PM, IP3X, -25 to +40 C, SF6-free vacuum, M2 10,000 ops), **Schneider RM6** (IEC 62271-200, to 24 kV, 630 A busbar/LBS, CB 200 A transformer / 630 A feeder, 21 kA/1 s, IAC 20 kA AFLR, LSC 2A/PM), **ABB SafeRing/SafePlus** (to 40.5 kV, 630 A, 20 kA/3 s at 24 kV and 25 kA/3 s at 12/36/40.5 kV, SF6 sealed-for-life over 30 years at under 0.1 %/yr leakage, SF6-free Air variant).
- **MTM production range** from their Products page: distribution 100 kVA-3,000 kVA to 33 kV, power 5 MVA-90 MVA to 150 kV, overall 300 kVA at 0.433 kV to 90 MVA at 132/33 kV, plus CSU and 3D wound-core lines.
- **Protection relay prices** from a 2026 relay price guide: single-function overcurrent USD 120-900, full IEC 61850 bay controller USD 4,000-12,000 (a documented 30x spread across 96 manufacturers).

### Changed

- **Owner instruction 2026-11-13: foreign export price lists are an accepted price basis.** All six electrical equipment classes now carry a price with a dollar year and an explicit FOB/export basis, replacing "indicative only" wording. Malaysian landed cost is stated separately where known.

### Fixed

- ABB SafeRing range corrected from an earlier search summary: it reaches **40.5 kV and 25 kA**, not 24 kV/21 kA.

## [2026.11.13.8] — 2026-11-13 — Electrical equipment: datasheets read, prices found

### Added

- **Datasheet data for all six electrical equipment classes**, read from the manufacturers' own documents where reachable: ABB MNS 3.0 Catalogue (PDF read: Ie to 6,300 A, Ipk 220 kA, Icw 100 kA, Ue 690 V, IP30-54, Form 4, 2,200 mm sections) and Siemens SIVACON S8 catalogue (PDF read: 7,000 A busbar, Icw 150 kA, Ipk 330 kA, IP54) for LV assemblies; Siemens 8DJH datasheet (PDF read: 7.2-24 kV, 630 A busbar, 25 kA/1 s to 17.5 kV, LSC 2, partition class PM, IAC A FL/FLR 21 kA 1 s, SF6 sealed for life) and the ABB SafeRing catalogue for MV; the Malaysian JKR/CIDB distribution-transformer loss schedule (1,000 kVA 11 kV/433 V Dyn11 ONAN: 1,600 W no-load, 6,100 W load, with the 750-2,500 kVA tiers) for transformers; SEL-421 and SIPROTEC 7SA operating times (0.8 cycle high-speed distance; ~11 ms trip; IDMT within 5% ± 15 ms) for relays; IEC 60840 class grades for cables.
- **Prices for all six classes**, each with a dollar year and an explicit indicative-versus-quoted basis: LV sections USD 1,000-5,000; MV RMUs USD 2,000-7,000 plus the **TNB 11 kV motorised RMU supply award to EPE Switchgear at RM113.31 million over two years** (Bursa filing); transformers USD 7,000-20,000 for 1,000 kVA with the Malaysian landed expectation of MYR 80,000-150,000; HV breakers USD 40k-95k at 145 kV, USD 85k-150k at 245 kV and USD 200k-520k per three-phase set at 550 kV; cables USD 26.50-34.00/m for 19/33 kV 95 mm2 copper, with tender-derived USD 8,100-44,000/km at 11-33 kV; relays left honestly unpriced (quotation-only).

### Fixed

- Duplicate vendor caught by the uniqueness test: a `sel` record was created when `selinc` already existed; the duplicate was removed and the relay model lines repointed.

## [2026.11.13.7] — 2026-11-13 — Electrical vertical: 415 V to 500 kV, Malaysia-compatible

### Added

- **Five lifecycle cards across the Malaysian voltage range**: ele-lv-distribution (415/240 V: main switchboard → motor control centre → boards, 30 mA RCD), ele-mv-distribution (11 kV and 33 kV intake, RMU-fed substations), ele-transmission-lines (132-500 kV towers, conductors, OPGW, distance protection, patrol maintenance), ele-uhv-substations (275-500 kV switchyards, transformer banks, reactive compensation, IEC 61850), ele-grid-connection (GSO-owned grid code: impact study, compliance, connection agreement, commissioning).
- **TNB-sourced performance data** throughout: supply ranges by maximum demand (415 V to 1,000 kVA; 11 kV 1,000-5,000 kVA; 33 kV 5,000-25,000 kVA; 132/275 kV above 25,000 kVA), fault levels (20 kA at 11 kV, 25 kA at 33 kV, 31.5-40 kA at 132 kV, 40-50 kA at 275 kV, 50 kA at 500 kV) and per-tier voltage tolerances.
- **Six electrical equipment classes**: LV switchboards, MV switchgear and RMUs, power and distribution transformers, HV circuit breakers, protection relays and IEDs, power cables (0.6-275 kV).
- Sources: TNB (licensee), Suruhanjaya Tenaga (regulator) and the Grid System Operator (grid-code owner) registered with their roles; vendor HD Hyundai Electric added (**492 vendors**).

### Changed

- **Twelve existing electrical cards deepened**: they carried no performance entries, gaps or references. Each now has Malaysian voltage and fault-level figures, an honest cost gap and TNB/GSO sources.

## [2026.11.13.6] — 2026-11-13 — WWT register closed + neon glow on diagrams

### Added

- **Five WWT cards close the register**: trickling filters/RBC, chlorination-dechlorination, sludge thickening, brine concentration and selective salt recovery, water minimisation/pinch. Every WWT register entry now has a card — **33 WWT cards**, 373 total.
- Source record `westech` (WesTech Engineering).

### Changed

- **Block-diagram neon glow (owner request)**: node outlines glow teal (`--info` drop-shadow) and arrows glow petroleum gold (`--client`, marker fill matched), both following the live design tokens so light mode stays correct. Strokes raised to 2 px.

## [2026.11.13.5] — 2026-11-13 — Block-diagram theme fixed to the estate design (owner feedback)

### Fixed

- Owner flagged the card block diagrams as ugly: Mermaid's default lavender theme rendered on the dark estate background. The diagram now reads as part of the card — Mermaid `base` theme with `themeVariables` pulled from the live Flare Triad CSS custom properties at render time (`--card` node fill, `--text` node text, `--border2` strokes, `--muted` arrows, `--bg` edge-label background, `--panel`/`--border` clusters), so dark-first and light mode both stay on-palette with no toggle. The diagram box itself is transparent (was the code `pre` inset) and scales to card width. Content unchanged; presentation only, no routes or auth bytes touched (D40 presentation-only rule).

## [2026.11.13.4] — 2026-11-13 — WWT phase 3: project records

### Added

- **4 project records**: changi-water-reclamation-plant (operating, ~237,000 m3/d, DTSS Phase 1 conveyance 2019), tuas-water-reclamation-park (greenfield under construction, ~800,000+ m3/d, co-located NEWater + sludge-energy concept), pantai-2-stp-kuala-lumpur (operating, ~1.4 million PE, SEA's largest underground STP), pengerang-integrated-complex-effluent (operating, RAPID refinery 300,000 bbl/d context — the WWT↔REF industrial link).
- Card reference_plants back-refs added on five WWT cards (with sources — the drift-test pattern from the 2026-11-12 back-ref round). Catalog: **239 projects**.

## [2026.11.13.3] — 2026-11-13 — WWT phase 2: 25 more cards, 10 equipment classes, 19 vendors

### Added

- **21 more WWT technology cards** (physical/chemical: screening-grit, DAF, coagulation-precipitation, lamella/Actiflo, produced-water; biological: activated sludge, SBR, MBBR/IFAS, BNR; anaerobic: UASB/EGSB (Paques flow), AnMBR, sludge digestion; membrane/reuse: MF/UF pretreatment, NF, forward osmosis, potable reuse schemes (PUB NEWater framing); disinfection/AOP: UV, ozone-BAC, AOP; sludge: dewatering, drying/pyrolysis, incineration; resource/ZLD: struvite recovery (Ostara Pearl flow), ZLD (Aquatech flow)) — every card carries its structured `process_steps` block diagram, licensor-first where a licensor owns the process.
- **Duplicate caught by the register-link gate**: biogas upgrading already existed as `h2-biogas-upgrading` — the WWT draft was deleted and the H2 card upgraded with the licensor-first DMT/Pentair PFD instead.
- **10 WWT equipment classes** (decision #33 pattern): wwt-membrane-systems, wwt-daf-units, wwt-aeration-systems, wwt-sludge-dewatering-equipment, wwt-uv-reactors, wwt-ozone-generators, wwt-anaerobic-digesters, wwt-biogas-upgraders, wwt-evaporator-crystallisers, wwt-clarifiers-thickeners.
- **19 vendor records**: Xylem, Evoqua, Nitto/Hydranautics, Flottweg, HUBER SE, Cambi, Xergi, DMT, Aquatech, WesTech, Trojan, Paques, Kubota (water), Royal HaskoningDHV (Nereda), Ostara, Metito, Ranhill Utilities, Indah Water Konsortium, PUB Singapore — existing Veolia/Suez/DuPont/Toray/Pentair/Alfa Laval/Andritz linked to the new equipment classes. Catalog: **491 vendors / 22 equipment classes / 368 cards**.

### Fixed

- dmt-cleartec.com unreachable from Mac; DMT facts pinned to dmt.nl (live). Nitto/Hydranautics site unreachable from Mac — record honestly unverified, browser-pass flagged.

## [2026.11.13.2] — 2026-11-13 — WWT sector opened: taxonomy, register, four flagship cards with licensor PFDs

### Added

- **New sector: WWT (wastewater and water reuse)** — 10th sector in `taxonomy.yaml` (subtopics physical-treatment, biological-treatment, anaerobic-treatment, membrane-and-reuse, disinfection-advanced, sludge-and-biogas, resource-recovery); sector enums extended in the technology, source, project and equipment schemas.
- **Register**: 34 WWT entries across seven areas, licensor-first sourcing recorded (Paques BIOPAQ IC, Royal HaskoningDHV Nereda, Kubota SMU, DuPont FilmTec/Hydranautics, Aquatech ZLD, Ostara struvite).
- **Four flagship technology cards, each with a licensor-first process flow diagram** (the card page renders the Mermaid block diagram from `process_steps`):
  - `wwt-membrane-bioreactor` — Kubota Submerged Membrane Unit flow (screen→bioreactor→flat-plate membrane tank→permeate, RAS loop).
  - `wwt-anaerobic-internal-circulation` — Paques BIOPAQ IC two-stage internal-circulation flow (gas-lift loop, no external recirculation pumps).
  - `wwt-aerobic-granular-sludge` — Royal HaskoningDHV Nereda cyclical flow (fill/reaction→fast granule settling→decant→waste).
  - `wwt-ro-reuse-train` — NEWater-style advanced-purification train (MF/UF→cartridge→RO→UV/AOP→mineralisation) with licensor membrane equipment.
- Sources: paques, kubota-membrane, royalhaskoningdhv, dupont-water registered (unverified drafts, pages read 2026-11-13).
- Catalog: **344 technology cards**; 1,212 tests green.

## [2026.11.13.1] — 2026-11-13 — Discovery-draft verification sweep, AirTrunk phase dates from primary pages

### Added

- **Verification sweep of the discovery drafts (block A6)**: all **80 source records registered during the 2026-11-11 queue drain** (plus the batch 4–5 drafts) were checked against their live sites by five parallel passes; **65 became `verified`** (catalog now **299 verified / 185 unverified** — the remainder are bot-walled or unreachable sites recorded honestly, e.g. alberta-open-data Cloudflare-blocked, chemical-engineering-progress 403, sciencedirect/onepetro bot-walls). Terms read and recorded for each: EC portals reconfirmed CC-BY-4.0 (2011/833/EU), World Bank DataBank CC-BY-4.0 verbatim, IATA's no-generative-AI clause, FRED's three-tier licence (scraping/AI-training prohibited), ccsknowledge's open licence, CEC's attribution terms.
- **`full-text-with-attribution` added to the source schema** `reuse_level` enum (a real state: reuse permitted with credit, often non-commercial) and applied to ccsknowledge / cec-reports / fred.

### Fixed

- **Stale URLs corrected** from the sweep: asme-bpvc, iso-14687 (→69539), iso-19880 (→71940), ens-technology-catalog, eu-ccs-guidance (→ op.europa.eu publication page), northern-lights (→ /newsroom/), spe-atce (→ atce.org), usgs-mcs (→ mcs2026), wgc (→ wgc2028.com), digital-refining (→ .com), danimer-sec (→ correct CIK 0001779020). Global Syngas Technologies Council renamed from its pre-2021 name.
- Field corrections: fred (automated_access prohibited, permitted_use personal-non-commercial), gas-processing-news → access mixed, gasworld → mixed, the-chemical-engineer → mixed, uigi licence quoted + full-text-restricted, lbl-emp-ppa licence proprietary (Berkeley Lab ©, not public-domain), national-ccc licence proprietary + full-text-restricted, eesc-journal hybrid (mixed/full-text-restricted), caafi full-text-restricted, csi-sssguide recorded dead (stays unverified), stal recorded as a subject/URL mismatch (stays unverified, needs re-sourcing).
- **airtrunk-malaysia-platform rebuilt from primary pages read 2026-11-13**: per-campus specs (JHB1 150+ MW/20 data halls/PUE 1.15/132 kV; JHB2 scalable to 270+ MW/275 kV — "about 280" corrected; JHB3 138+ MW; JHB4 142+ MW, both 275 kV dual feed from JHB2), seven dated milestones from 19 Jan 2023 (entry) through 30 Apr 2026 (JHB3/4, MYR 12bn) and 29 Jul 2026 (USD 2.325bn JHB2 green financing, 30 lenders incl. first IFC; largest single-asset DC green financing in Malaysia); JHB1's remaining ~100 MW phases construction started 9 Aug 2024 (initial tranche mid-2025); recycled-water scheme with Johor Special Water (Apr 2025). Gap narrowed to contracted offtakers (confidential).

## [2026.11.12.4] — 2026-11-12 — AirTrunk per-campus detail, CRAH equipment class, Rittal

### Added

- **airtrunk-malaysia-platform** updated with per-campus splits: JHB1 (150+ MW, opened July 2024, AI-ready with a large direct-to-chip liquid-cooling deployment), JHB2 (~280 MW, USD 2.3bn green financing), JHB3+JHB4 (~280 MW, announced April 2026) — 700+ MW across four Johor Bahru campuses, ~USD 6.8bn total.
- Second data-centre equipment class: **crah-room-cooling** (CRAH/CRAC + pumped-refrigerant economisers; Liebert DSE 50–165 kW, water-free versus ~4M gallons/yr of chilled-water use at 1 MW IT load).
- Vendor: **Rittal** (Friedhelm Loh Group; IT racks, PDUs, IT cooling, RiMatrix S modular data centres) — directory now 472.

### Fixed

- **Cyberjaya mislabel corrected**: AirTrunk's four Malaysian campuses are all Johor Bahru (JHB1–JHB4); the earlier record's Cyberjaya reference was plan prose, not source data.

## [2026.11.12.3] — 2026-11-12 — DC contractor cohort and first IDC equipment class

### Added

- Four data-centre contractor/EP records: Holder Construction (Atlanta, Data & Telecom practice), Fortis Construction (PNW, emerging-energy/technology unit), Mace Group (UK, Technology and Manufacturing market; March 2026 split into Consult and Construct), Rosendin Electric (largest US employee-owned electrical contractor). ISG was reviewed and deliberately NOT registered — it entered administration in September 2024, the UK's biggest construction collapse since Carillion, with loss-making data-centre contracts a named cause; a collapsed-contractor note belongs in project records, not a live vendor directory.
- First data-centre equipment class: **ups-data-centre** (decision #33 pattern) with the Liebert EXL S1 model line (100–1200 kW, parallel to ~9.6 MW) and the equipment schema's sector enums extended to IDC/ELE/CIV.
- Catalog: **471 vendors / 9 equipment classes**.

## [2026.11.12.2] — 2026-11-12 — IDC card set complete: power, UPS, grid and siting

### Added

- Four sourced cards completing the first IDC set: **behind-the-meter gas** (GE Vernova 14-day TM2500 installs, 7HA.03 430 MW, the ~46-project/56 GW self-build boom), **UPS systems** (Liebert EXL S1 100–1200 kW scaling to ~9.6 MW), **grid interaction** (Enel X Digital Realty sub-0.5 s frequency response; Microsoft battery-sharing), and **siting & power procurement** (AirTrunk Malaysia 700 MW+ corridor).
- Project record: **airtrunk-malaysia-platform** (Johor + Cyberjaya, 700+ MW, under construction).
- Catalog: 340 cards / 235 projects.

## [2026.11.12.1] — 2026-11-12 — Projects become a first-class entity; IDC sector opens

### Added

- **Project/plant entity** (`schema/project.schema.json`): owners, contractors, offtakers, capacities, capex, dated milestones, technology links — **234 records seeded from the cards' reference plants** (deduped across cards), wired into build, SQLite search (`kind = "project"`), MCP (`list_projects` / `get_project` — 18 tools), REST `/api/projects`, web `/projects`, Postgres `og.project` with graph `project:` nodes (`uses_technology` / `built_by` / `offtaker_of` edges), and the embedding chain.
- **IDC sector (data centres)**: taxonomy + schema enums + 25 register entries covering siting, power supply (BTM gas, SMR/fuel-cell PPAs), power distribution, cooling, heat reuse, grid interaction, construction and DCIM. First two sourced cards: **direct-to-chip liquid cooling** (Vertiv CoolChip CDU 70 kW–2.3 MW range read from the product page) and **SMR + fuel-cell PPAs** (Google–Kairos 500 MW master plant agreement; Equinix–Bloom 100+ MW across ~19 sites).
- Two project records: **google-kairos-power-smr-fleet** (FID) and **equinix-bloom-fuel-cell-programme** (operating).
- Six data-centre vendor records: AirTrunk (Malaysia platform 700 MW+), Equinix, Digital Realty, DPR Construction, Mercury Engineering, Anord Mardix — directory now 467.

### Fixed

- og.project applied to production via owner DSN (first attempt landed in `public` because the DDL was unqualified — always qualify `og.` when applying DDL outside psql).

## [2026.11.11.5] — 2026-11-11 — Discovery queue drained: catalog to 484 sources

### Added

- 31 more source drafts, completing the citation-mining and event-sweep queues: World Nuclear Association, RFF, Congress.gov, EC DG CLIMA, CINEA, Federal Register, ROSAP (DOT), CAAFI, IATA, CCSI Toolset, ccsknowledge, Illinois State Geological Survey, Calgon Carbon, JDIH ESDM (Indonesia), and 17 trade-media/vendor/association titles including CHEManager, Chemical Processing, Gas Processing News, Gasworld, GeoExpro, LNG Prime, The Chemical Engineer, Turbomachinery International, TaiyangNews, Vicat, STAL and the Gasification & Syngas Technologies Council.
- Catalog now **484 sources**.

### Closed

- **Discovery queue empty**: all 169 queued candidates triaged across eight batches — 60 new drafts, 58 dedupe-registrations, 45 rejections, 2 blocked-owner (S&P Global, Statista — subscription). Plan block A3 marked done.

## [2026.11.11.4] — 2026-11-11 — Discovery triage batches 3–7: catalog to 453 sources

### Added

- 42 new unverified source drafts from the discovery queue, including high-value open sources: LBNL EMP wind PPA prices, Danish Energy Agency Technology Data, eCFR (PHMSA pipeline safety), World Bank DataBank, FRED, USGS Mineral Commodity Summaries, PMC/Europe PMC, Siemens/Mitsubishi Power news, National Carbon Capture Center, Northern Lights, Net Zero Teesside, Alberta open data, BPK regulations (Indonesia), SIRIM (Malaysia), and six journals plus three conferences and three standards bodies (ISO 19880/14687, ASME BPVC — paid, record-only).
- Catalog now **453 sources**.

### Fixed

- Discovery queue: 100 of 169 queued candidates triaged (mostly duplicate registrations and unnameable phrases; 55 remain).

## [2026.11.11.3] — 2026-11-11 — Continuous pass: project-evidence gaps closed, triage batch 2

### Added

- Reference-plant entries with verified facts: Rongke Power Dalian 100 MW/400 MWh vanadium flow battery (grid-connected 29 Sep 2022, world's largest at the time), Fervo Energy Cape Station (500 MW under construction, GeoBlock 1 COD 30 Sep 2026, ~900 MW contracted), Energy Vault EVx Rudong 25 MW/100 MWh (operating under SGCC).
- Source record: Construction Industry Institute (CII, UT Austin) as an unverified association draft — catalog now 408 records.

### Closed

- Discovery triage batch 2: 14 more citation-mining candidates decided (mostly dedupes against existing records and unnameable phrases); 26 of 169 triaged overall.

## [2026.11.11.2] — 2026-11-11 — Tier-2 browser pass published: blocked vendors, IRENA terms, first cost fills

### Added

- 4 vendor records via the interactive browser: Dräger (safety/gas detection), Furse (ABB earthing and lightning protection), Kiewit (Cloudflare challenge passed in-browser; EPC), LS Cable & System (minimal record, site under maintenance) — directory now 461 records.
- 2 IRENA publications collected with summaries: Innovation Outlook Renewable Methanol 2021 and Renewable Power Generation Costs in 2023 executive summary.

### Changed

- IRENA source record: terms page read 2026-11-11 (attributed use permitted, per-publication terms govern) — the 2026-10-23 "check manually" note closed.

### Fixed

- Cost gaps closed with verified figures: offshore wind fixed-bottom (IRENA 2023: 2,800 USD/kW installed, 41% capacity factor, 0.075 USD/kWh LCOE) and CO2-to-methanol (IRENA 2021: e-methanol 820-2,380 USD/t by CO2 source, bio-methanol 327-764 USD/t).

## [2026.11.11.1] — 2026-11-11 — Tier-1 content pass published: vendor queue batch + corpus intake

### Added

- 21 vendor records: ASC/Anvil, B&K Vibro, Carboline, Carpenter & Paterson, CCC (Compressor Controls), Chromalox, Aker Solutions, DEHN, Eurecat, Heerema, Hempel, Honeywell Analytics, IBM (Maximo), IFS, KROHNE, Lisega, MSA Safety, Nalco Water (Ecolab), Nidec, Seatrium, WEG — directory now 457 records; Yokogawa extended to seven cards.
- 12 collected documents with authored summaries (NETL cost baseline vol 1 rev 4 + MVA best practices, IEA CCUS in Clean Energy Transitions 2020, NPC Dual Challenge ch 8 CO2-EOR, DOE SAF pathways review, Global CCS Institute CO2-shipping 2025, two LEMIGAS SCOG EOR papers, NSTA wells-decommissioning overview, three arXiv full texts) — corpus now 287 documents.
- 3 unverified source drafts from discovery triage: Chemical Engineering Progress, Danimer SEC filings, DigitalRefining.

### Fixed

- `to_markdown` strips NUL bytes on both the PDF and HTML paths (pypdf broken-font mappings produced an undecodable document; the loader rejects NULs).
- Card typo: `LISGA` → Lisega on the pipe-racks card.

### Published

- Neon reloaded: 407 sources / 287 documents / 14,948 chunks / 334 cards / 457 vendors / 8 equipment / 3,720 nodes / 13,140 edges / 16,154 vectors. Containers redeployed from CI `images` run 42864857287; VPS health gate green.

## [2026.11.07.6] — 2026-11-07 — Sign-in redirect loop fixed: valid-but-unprovisioned identities get a 403 page

### Fixed
- **techlib.hilir.app "too many redirects" (2026-11-07, owner's Safari):** a valid Access bearer
  whose email had no row in `library.account` made `gated()`/`admin_gated()` 303 to `/login`,
  where Access silently re-issued the same identity — an infinite loop. The gates now check
  whether the forwarded bearer *verifies* (`agent/web.py` `_sign_in_will_not_help`): a verified
  token with no row answers a **403 "No access here" page**; only the anonymous case still
  redirects to `/login`. Test contract updated (`tests/test_web.py`: 403, no `location` header,
  plus the anonymous-redirect case). Root cause and the hop-timing diagnostic recipe are recorded
  in `docs/STATUS.md` (2026-11-07 evening entry) and
  [docs/AUTH.md](docs/AUTH.md) (failure signatures).

### Added
- The two Access users that had no `library.account` row
  (`faisal.muthalib@gmail.com`, `faisal_amuthalib@petronas.com.my`) were provisioned via the
  documented `userstore.create_account()` inside the running container, unblocking the owner
  before the code fix rolled out.

## [2026.11.08.6] — 2026-11-08 — Doc-coverage batch 4: wikipedia complete

### Added
- 40 more wikipedia documents — the cited-article set is now complete (70 of 71 listed: the one
  remainder resolved to a section fragment, not an article). Spanning the full library: flow
  meters, compressors, drilling, FPSO/LNG carriers, heat exchangers, pinch analysis, simulation,
  and energy-transition topics (grid-forming inverters, virtual power plants, sodium-ion,
  Suiso Frontier).
- Corpus 235 → 275 docs / 13,070 chunks; Neon reloaded (14,252 vectors).
- Doc-coverage next frontier: the cited mixed/paywalled sources (offshore-mag, honeywell-uop,
  sintef, ogj, ptq) on manual/browser paths.

## [2026.11.08.5] — 2026-11-08 — Doc-coverage batch 3: 20 more wikipedia articles

### Added
- 20 more wikipedia documents (CC BY-SA): gas detector, SCR, SNCR, HAZOP, PRA, MPC, DCS, ICS, gas
  chromatography, TDLAS, SIS, FBE coating, duplex stainless, cladding, NDT, FRP, RBI, cathodic
  protection, RTP, oil tankers — all with hand-written summaries.
- Corpus 215 → 235 docs / 12,191 chunks; Neon reloaded (13,373 vectors). 30 of 71 cited wikipedia
  articles now stored.

## [2026.11.08.4] — 2026-11-08 — Doc-coverage batch 2: the 10 most-cited wikipedia articles

### Added
- 10 wikipedia documents (CC BY-SA, full-text-open) for the articles carrying the most card
  citations: artificial lift, SCADA, oil platform, EOR, hydraulic fracturing, SAGD, predictive
  maintenance, digital twin, ISO 15926, IIoT — each with a hand-written summary.
- Corpus 205 → 215 docs, 11,776 chunks; Neon reloaded (12,957 vectors).

## [2026.11.08.3] — 2026-11-08 — Doc-coverage batch 1

### Added
- Three collected documents for card-cited sources with zero docs (manual-intake recipe, hand-written
  summaries): ge-vernova gas turbine product page, Axens home, SLB home. Corpus 202 → 205 docs.
- Doc-coverage priority list computed and recorded in the roadmap: 58 card-cited sources still
  without documents, ranked by card citations (wikipedia 79, offshore-mag 12, honeywell-uop 11,
  sintef 10, ogj 10); most remaining are mixed/paywalled → manual/browser paths.

## [2026.11.08.2] — 2026-11-08 — Costs fill pass 1 (CCS + H2, 10 cards)

### Changed
- **10 cards gained evidence-fetched cost figures** (no invented numbers; every figure quoted from
  a page actually read):
  - CCS chain from the IEA commentary *Is carbon capture too expensive?* (2019 levelised, US-based,
    incl. compression): concentrated streams 15–25 USD/t (gas-amine-agr), dilute streams 40–120
    USD/t (ccs-amine-post-combustion), onshore pipeline 2–14 USD/t (mid-co2-pipelines), onshore
    storage below 10 USD/t (ccs-depleted-field-storage, ccs-saline-aquifer-storage).
  - H2 chain from the IEA Global Hydrogen Review 2024 executive summary: renewable-vs-fossil cost
    gap 1.5–8 USD/kg (4 electrolysis/SMR cards), renewable hydrogen today ~4–18 USD/kg implied
    (alkaline, PEM, green-blue ammonia).
- Cost gaps: 230 → ~220; remaining sectors (IRENA/NETL-backed) need the browser/staged session.

## [2026.11.08] — 2026-11-08 — Standards registry + thin-sector batch

### Added
- **Standards registry** (roadmap 2.3a): 27 first-class records in `catalog/standards.jsonl`
  (IEC 60079/60076/60034/60502/60332/61508/61511/61850/62271/62040/62305, API 610/617/618/670/661/
  2218/RP 752-753/620-650, ISO 13709/19902/19904, ASCE 7, EN 1993, ASME B31.3, NFPA 70E, UL 1709),
  each with org, scope and links to cards/equipment; served at `/standards` with org + text
  filters; integrity tests (unique designations, org_source_ids resolve, related ids resolve).
- **8 thin-sector cards** (roadmap 2.2c): prc-dynamic-simulation-ots, prc-catalyst-management,
  mat-corrosion-monitoring-inhibition, mat-cui-corrosion-under-insulation, hse-methane-detection-ldar,
  hse-flare-management-recovery, dig-cmms-work-management, dig-cloud-scada-remote-operations —
  all linked to new register entries.

### Changed
- Roadmap 2.2d closed: all 333 register entries have cards. 2.2a (costs) annotated: primary cost
  sources block plain fetch — needs the staged/browser session.
- Counts: 404 sources / **334 cards** / 436 vendors / 8 equipment.

## [2026.11.07.5] — 2026-11-07 — Vendor round, glossary, first verified-figure fills

### Added
- **15 discipline vendors** (436 total): SEL, Eaton, nVent, Vertiv, Prysmian, Mammoet, Sarens,
  Yinson Production (Malaysia), MODEC-restored, RedGuard, Woodward, Bently Nevada, Pepperl+Fuchs,
  R. Stahl, Bauer, Keller, Cummins, Endress+Hauser, Yokogawa — each linked to the new discipline
  cards with cited evidence.
- **Glossary layer**: 60 authored term/expansion entries (`catalog/glossary.jsonl`) with
  related-card links, served at `/glossary` with a filter box; integrity tests (unique terms,
  dangling-link check).
- **First verified performance figures** on discipline cards (evidence-fetched, not guessed):
  ele-transformers (Hitachi Energy UHVDC/735-765 kV unit counts), civ-floating-structures-fpso
  (MODEC 59 units in 20 countries).

### Fixed
- MODEC vendor record restored after an accidental overwrite; near-duplicate Nexans record
  removed (the original `nexans` record already covered it); missing categories added
  (Mammoet/Sarens/Bauer/Keller).

## [2026.11.07.4] — 2026-11-07 — Quick-win features live: compare, export, charts, filters, API reference

### Added
- **Compare view** `/compare`: multi-select 2–4 technology cards, side-by-side sector/maturity/
  TRL/applications/equipment/suppliers/figures/reference counts; deep-linkable `?ids=a,b,c`.
- **CSV export** `/export?kind=technologies|vendors|sources|equipment` (attachment download).
- **Home distribution charts**: cards-by-sector/discipline and by-maturity CSS bars linking to the
  filtered list pages.
- **Discipline + region search filters** on /search (backend `search(discipline, region)` already
  existed; the UI selects thread them through Neon hybrid_search and the SQLite fallback).
- **API reference** tab `/database/api`: REST endpoint table generated live from `openapi_spec`.

### Fixed
- CI `Validate catalog` was red on every push since the equipment layer (2026-10-30): the workflow
  ran pytest without `agent/library.py build`, so tests reading `build/library.db` could not open
  the file. The SQLite build step is now in the workflow (first green run be7acb5).

### Shipped
- Batch-1 publish completed: Neon reloaded (404 sources / 326 cards / 12,625 vectors), container
  images rebuilt (Flare Triad redesign + discipline code changes shipped together), both VPS
  containers Up, live matrix green (PRM 200, MCP wrong-bearer 401, UI 303, /health 200).

## [2026.11.07.3] — 2026-11-07 — One combined roadmap

### Changed
- **docs/ROADMAP.md is now the library's single plan** (decision #38): the standing
  source-discovery effort, the discipline layer (batch 1 done, 27 cards), thin-spot fills
  (costs, reference plants, thin sectors), new layers (standards registry, glossary) and product
  features (compare, export, charts, filters, playground, saved items, ask) sequenced and aligned
  under one register/evidence/publish standard.
- docs/DISCIPLINE_EXPANSION_PLAN.md superseded: body archived verbatim at
  docs/archive/2026-11-07_DISCIPLINE_EXPANSION_PLAN_v1.md, living file is a pointer.

## [2026.11.07.2] — 2026-11-07 — Discipline expansion: ELE, CIV, INS deepening (27 new cards)

### Added
- New cross-cutting discipline codes **ELE** (Electrical engineering) and **CIV** (Civil and
  structural) in `taxonomy.yaml`, the technology/source schema enums, the knowledge graph and the
  web sector filter; INS subtopics widened (field instrumentation, F&G, machinery control,
  vibration monitoring, control valves).
- **12 ELE cards**: HV/MV switchgear and distribution, protection relaying, transformers,
  motors and VSDs, emergency/standby/UPS power, hazardous-area Ex equipment, on-site gas turbine
  generation, electrical heat tracing, power and control cable systems, power management/SCADA,
  earthing and lightning protection, subsea power and umbilicals.
- **10 CIV cards**: plant structural steel, modular construction and IBS (CIDB Malaysia angle),
  pipe racks and supports, foundations and piling, fixed platform topsides/substructures, FPSO and
  floating production, blast-resistant buildings, fireproofing/PFP, seismic design, heavy lift and
  temporary works.
- **5 INS cards**: field instrumentation, fire and gas detection, turbomachinery control, machinery
  vibration monitoring, custody transfer metering.
- 27 matching register entries; 4 new sources (`selinc`, `hitachi-energy`, `iecex`, `hse-uk`).
- `docs/DISCIPLINE_EXPANSION_PLAN.md` (plan + tracking) and decision #37.

### Changed
- Counts: 404 sources, 326 technology cards (was 299), 421 vendors, 8 equipment. Cards carry no
  invented figures — evidence-free numbers were dropped during authoring (decision #33 rule
  applied to the discipline layer).

## [2026.11.07] — 2026-11-07 — Security audit follow-ups: DSN header retired, safeNext bypass fixed, containers drop root

### Changed
- **The per-request `x-user-store-dsn` header is retired.** The containers read
  `USER_STORE_URL`/`DATABASE_URL` from their own compose env (they always carried it);
  `agent/userstore.py` loses `set_dsn_from_header`, and the ASGI/web gates no longer adopt a DSN
  from request data. The backend Worker drops any client-supplied value and no longer sets the
  header; the frontend Worker keeps setting it from its own secret until its file clears the
  Mimosa edit gate (the container ignores it either way). Rationale: a credential-bearing DSN in
  a request header is not an industry-acceptable pattern, and the header added no capability.
- **Containers run as a non-root user** (`useradd --system --uid 10001 library` + `USER library`
  in both Dockerfiles) — CIS Docker hardening; nothing in the images needs root.
- **`@tenunan-dev/hilir-auth` 0.5.3** (estate package, published by tag `auth-v0.5.3` in
  hilir-access): `safeNext()` now rejects the backslash protocol-relative bypass — WHATWG URL
  parsers fold `/\` into `//`, which made `/\evil.com` a same-origin-looking redirect to an
  external origin after sign-in (OWASP-documented). Workers bumped to `^0.5.3` and typechecked.
- Stale comments corrected: the backend Worker header no longer describes the deleted API-key
  design; `images.yml` now says the ghcr images are public (matching HOSTING.md); both Dockerfile
  headers describe the current env-based secret flow.

### Fixed
- `pypdf` floor raised to `>=6.21.4` (venv upgraded to 7.0.0): the collector parses untrusted
  PDFs and 6.21.2 carried 10 open CVEs (Mimosa's dependency summary, identified with pip-audit).

### Verified
- `tools/build.py` 400/299/421/8; `pytest -q tests` 857 passed, 12 skipped; backend `npm test`
  3 pass; `tsc --noEmit` clean in all three Workers; the installed hilir-auth 0.5.3 dist rejects
  `//evil.com`, `/\evil.com` and `/\` while keeping `/dashboard`, `/2026/x`, `/`.
- Live after deploy: the HOSTING/AUTH curl matrix (reported in STATUS.md).

### Fixed (deploy day)
- The frontend Worker deploy surfaced and cleared an **orphaned Durable Object namespace**
  (`og-tech-library-ui_LibraryUI`, dead pre-rebuild object) that blocked every upload; and the
  deploy itself revealed the worker's auth vars lived only on the live deployment, not in
  `wrangler.jsonc` — they were wiped and every UI path crashed. The three vars are now committed
  in `deploy/frontend/wrangler.jsonc` (a deploy without them wipes the live ones — noted in the
  config), and the missing `HILIR_CLIENT_SECRET` was restored from the estate record's
  copy-don't-regenerate source. Full curl matrix green after the fixes.

## [2026.11.06] — 2026-11-06 — Documentation to the new estate; agent-agnostic development runbook

### Added
- **`docs/DEVELOPMENT.md`** — the agent-agnostic runbook for picking up work: environment, a routing
  table for every kind of change, the three publish paths (data / Worker code / container image),
  the gate commands, post-deploy verification, shared-tree rules and a session-close checklist.
  Linked from `AGENTS.md` and `README.md` (decision #36).
- `AGENTS.md`: a "Where the work stands" block with current counts and the live verification
  result, the DEVELOPMENT and AUTH rows in "Read next", and the permission boundary restated.
- `docs/STATUS.md`: the 2026-11-06 handover (estate topology, auth acceptance model, the nine live
  auth checks, open items) and a session log entry; the 2026-10-30 handover is kept below it.

### Changed
- Documentation rewritten to the post-migration estate (decision #35): `README.md` (counts
  400/299/421/8/202, sixteen tools, two Access doors, layout, roadmap), `docs/ARCHITECTURE.md`
  (overview diagram, vendors/equipment layer, auth component table, 16 tools, Neon-first on every
  tool, three Workers + two containers, `images.yml`), `docs/USER_GUIDE.md` (Access sign-in, a
  cloud-agent connection table with the two credential shapes, equipment tools and page, `/admin`),
  `docs/POSTGRES.md` (`hybrid_search` seven-argument signature; `library.account` is an identity
  link and `hash`/`library.api_key` are vestigial), `agent/README.md` (equipment and vendor tools,
  `techlib-api.hilir.app/mcp`, Access sign-in), `docs/HOSTING.md` (branch-agnostic image trigger, the
  machine-gate test command, the data-publish shortcut).
- `HILIR-ACCESS-INTEGRATION.md`: the stale `sk-`/Service-Binding guide archived verbatim to
  `docs/archive/2026-11-06_HILIR-ACCESS-INTEGRATION_v2026.11.03.md`; the living file is now a
  pointer to `docs/AUTH.md`.
- Completed/snapshot banners: `docs/FRONTEND_BACKEND_SPLIT_PLAN.md` (complete and live; auth half
  superseded) and `docs/HUMAN_ACTION_KIV.md` (2026-10-28/29 snapshot, not a live backlog).
- Regenerated `catalog/catalog.jsonl`, `catalog/index/*`, `catalog/vendors.jsonl`,
  `catalog/equipment.jsonl` — the records were already committed at 400/421/8 but the generated
  outputs had been built from an older state.

### Verified
- `tools/build.py` → 400 records valid, 400 unique ids, 299 technology cards, 421 vendor records,
  8 equipment records; `pytest -q tests` → 857 passed, 12 skipped.
- Live: the three API-door checks and six UI-door checks in `docs/HOSTING.md` / `docs/AUTH.md` all as
  expected (PRM 200, challenge header without an `error` member, wrong bearer 401, `/` 303 →
  `/login`, `/health` 200, unauthenticated `/api/stats` 401, `/login` with `resource=`, `/logout`
  end-session).

## [2026.11.03] — 2026-11-03 — Discovery batch 5, verification batch 3, three equipment records, OSTI full-text policy

### Added
- Discovery batch 5 (decision #30): vendors `hengli-petrochemical`, `nayara-energy`, `soluforce`, `pln`; source `aer` (Alberta Energy Regulator); bp enriched with the Cativa licensor role. Queue at 169 queued / 7 rejected.
- Equipment layer (decision #33): `turbine-gas-industrial`, `pump-centrifugal`, `compressor-centrifugal` — specifications carry session-verified citations (shared with the source cards where a previous session fetched the OEM page) and per-model vendor ranges are recorded as gaps where the fetch ladder could not reach the pages. Equipment 5 → 8. Neon reloaded (12,594 vectors).
- OSTI collector: report-style products under uncontrolled distribution store full text as a **private reference copy**; journal articles stay metadata-and-abstract. Four offline tests pin the policy (backend backlog #8 closed).

### Changed
- `tools/build.py` tolerates equipment records without vendor model lines (schema-optional).
- `tools/apply_verification.py` log entries missing `checked_on` backfilled from the findings' dates (41 entries).
- h2-view access corrected `open` → `mixed` (news free; magazine and H2 Intelligence paid) after live verification.

## [2026.11.02.2] — 2026-11-02 — Neon-first MCP tools complete, search licence fix, retired worker deleted

### Changed
- Every MCP `get_*`/`list_*` tool now reads Neon first (baked index as automatic fallback), so a
  publish reaches **all** tools without a deploy. Full-record parity: `og.vendor` and `og.equipment`
  gained `record jsonb` (full catalog record), so `get_vendor`/`get_equipment` serve sources,
  aliases, notes and `last_reviewed` straight from the database. Neon reloaded (12,586 vectors).
- MCP `search` honours `discipline`, `region` and `reuse_level` on Neon: `hybrid_search(q, qvec, k,
  sector, discipline, region, reuse_level)` mirrors the SQLite filter semantics (old 4-arg overload
  dropped).
- The retired pre-split worker `og-tech-library` and its container application were **deleted**
  (they held no domain and served nothing); rollback steps documented in HOSTING.md.
- `deploy/frontend/src/hilir-auth.ts` re-synced to the same module as the backend.

### Fixed
- **Licence:** Neon-backed search could surface snippets of `full-text-restricted` passages (the
  SQLite path excludes them; the Neon path did not). `hybrid_search` now excludes them at the
  source join — live-verified 0 restricted results. Database pages and `/documents` were already
  gated; only search was affected.

### Deployed
- Backend `412f7dd9-68ad-4dbe-be20-f27a69e71068` (MCP `get_vendor` returns the full Wärtsilä record
  with sources; `search(discipline=ROT)` returns sources only; leak probe 0). Frontend `764696f1`.

## [2026.11.02] — 2026-11-02 — Access consumer re-sync, identity logging, key-audience check, domain de-dup

### Changed
- `deploy/backend/src/hilir-auth.ts` re-synced to canonical upstream `b5ed348`: sk- keys now expose their owner (`userId`) and the key's own id (`keyId`) from introspection; `authenticate()` returns `{kind, userId, keyId, scopes}` for `sk-` keys. JWT verification, the 60 s result cache and fail-closed introspection behaviour are unchanged.
- Machine requests and denials now log the actor (`userId`, falling back to `keyId`) as one-line JSON in Workers logs. An authenticated principal without `catalog:read` is denied as **403 forbidden** naming the scope (anonymous or unusable credentials stay 401).
- `deploy/cloudflare/wrangler.jsonc` (retired pre-split worker `og-tech-library`) no longer declares the `techlib.hilir.app` route: the Cloudflare workers/domains API attaches that domain to `og-tech-library-ui`, and exactly one worker may hold it. Rollback steps in HOSTING.md.

### Added
- Key-audience check on `techlib-api`: a machine key issued for another service is rejected (403 `forbidden`, `reason: audience`). Expected audience is the `AUDIENCE` var (default `techlib`). A key with an empty audience is now also rejected (`detail: missing`): Access requires an audience on new keys and all pre-restructure keys were revoked, so there is no legacy population to keep open. `denied_audience` audit lines carry `detail`, `expected` and `actual`.
- `deploy/backend/src/authz.ts` (pure identity/authorization rules) and 24 `node --test` unit tests; `npm test` / `npm run typecheck` in `deploy/backend`.

### Fixed
- MCP `library_stats` reported the container's baked fallback index (`vectors: 0`, open-licence-only document count) while REST `/api/stats` reported Neon — the two now agree: the tool reads Neon first (decision #34) and falls back to the index only without a database.

### Deployed
- Backend worker version `406d02ed-0b1f-4c31-afa4-57ebb0ce8b16` (container image unchanged). Live-checked: master key 200, anonymous 401, garbage `sk-` 401, OAuth `/mcp` path intact, audit lines visible in `wrangler tail`.

## [2026.10.31.4] — 2026-10-31 — Split deployment live at techlib.hilir.app + techlib-api.hilir.app

### Deployed
- Decision #34 cutover complete. Frontend `og-tech-library-ui` (session-cookie web UI, Neon live reads) at techlib.hilir.app; backend `og-tech-library-api` (MCP + REST, API-key/OAuth) at **techlib-api.hilir.app** — MCP endpoint `https://techlib-api.hilir.app/mcp` (owner-confirmed P0.3/P2.5). Secrets on both: LIBRARY_API_KEY, DATABASE_URL, USER_STORE_URL. Verified live: both /healths; Neon drift stamp 399/202/11466/299/417/5/306 + 12,586 vectors on both sides; /mcp handshake and search end-to-end; /login both forms; /search semantic. Dry-run publish (temp vendor) went live on both containers in ~1.5 min with zero deploys, then removed cleanly — the §4 update flow is proven.
- `/__embed` retired (P3.1, owner call: no remaining callers — both containers embed queries locally); AI binding removed from the backend Worker; embed_client kept as a graceful no-op fallback.

### Fixed
- `/api/version` 500 in the first backend image (psycopg date objects are not JSON-serialisable — isoformat now); frontend `/search` was keyword-only (the page's query embedder now uses the server module's local-model helper; both split containers embed locally).

### Changed
- The pre-split single Worker `og-tech-library` no longer holds a route; it stays deployed as the instant rollback (redeploy `deploy/cloudflare/` to reclaim techlib.hilir.app). MCP registration on the owner's Mac re-pointed to techlib-api.hilir.app/mcp; the claude.ai connector re-add is the owner's browser-side step.
## [2026.10.30.7] — 2026-10-30 — Equipment catalog layer opens with boiler (decision #33)

### Deployed
- Living Version `093f26ba-03ef-419b-a7d2-a726f5a30a88` (container image `sha256:07108a86…`), live-verified 2026-10-31: `/api/stats` 417 vendors / equipment 5 / 11,447 vectors; `/api/equipment`, `/equipment` and the widened vendor search are live. Docker-build operational note: two prior deploy attempts died on pip read-timeouts from files.pythonhosted.org inside the builder and one looked hung while legitimately embedding — expect the in-image embed to peg the Mac for hours (amd64 emulation); native amd64 CI builds are the fix (auto-deploy token still owner-held).

### Added
- `schema/equipment.schema.json`: one record per equipment class — specification ranges with basis and source, vendor model lines, technologies that use the class, sources and recorded gaps.
- Five boiler records in `catalog/equipment/`: packaged fire-tube (Cleaver-Brooks CBLE 50–800 HP to 300 psig; Miura EX 100–300 BHP, 84–85% HHV, NOx to 5 ppm options; 5-minute cold start), industrial water-tube package (B&W FM/HCFM/PFM/TSSG: 10,000–1,200,000 lb/h, 250–2,400 psig, saturated–1005°F; D-/O-type; Coen/JZHC burner pairing), HRSG (EPA TSD steam-cycle efficiencies by configuration; B&W HRSG systems/components; Cleaver-Brooks 1–60 MW turbine HRSG), circulating fluidized-bed (Sumitomo SHI FW: 500+ units, ultra-supercritical 257 bar/603 °C, <50 ppm SOx+NOx with in-furnace capture, 98% availability; B&W IR-CFB; BFB sizes) and electric/electrode (Bosch ELSB 350–8,300 kg/h to 24 bar >99%; Cleaver-Brooks Model S 12–2,250 kW).
- New vendor records `miura` and `bosch-industrial` (vendors 415 → 417); Babcock & Wilcox, Sumitomo SHI FW, Cleaver-Brooks and John Zink (Coen) enriched with sources and product lines read on 2026-10-30.
- Wiring parallel to vendors: `tools/build.py` writes `catalog/equipment.jsonl` + `catalog/index/equipment.md`; MCP tools `list_equipment`/`get_equipment` (16 in total); REST `/api/equipment`, `/api/equipment/{id}`; web page `/equipment` with spec tables, Library nav entry and the search-kind filter; Dockerfile index stage gains `agent/equipment.py`.
- `tests/test_equipment.py` (schema, link resolution, basis presence, index/search round-trip).

## [2026.10.31.3] — 2026-10-31 — Frontend/backend split: Phase 2+3 code (deploy pending owner domain call)

### Added
- `deploy/frontend/` + `deploy/backend/`: two Workers and two slim containers for the split (decision #34). Frontend `og-tech-library-ui` (techlib.hilir.app): session-cookie model, forwards UI paths + key-held `/api/stats`, `/api/version`, `/api/openapi.json`, 404s the rest; `/equipment` is now in the UI-prefix sync. Backend `og-tech-library-api` (api.hilir.app, the plan's written default — not confirmed): API-key edge check + OAuth `/mcp`, `/__embed` kept pending P3.1. Forwarding is explicit path+query to a synthetic internal origin (no caller-URL pass-through). Both TypeScript-clean.
- `deploy/docker/Dockerfile.frontend` + `.backend`: neither runs an embed step (R1); the SQLite fallback index builds in-image in seconds and the fastembed model cache warms for runtime query embedding only; restricted documents never enter the images.
- Drift stamp (R4): `pg.drift_stamp()` + `/api/version` (Neon first, `sqlite-fallback` layer tag otherwise), in the OpenAPI spec and the frontend Worker's key-held forwards.
- Graceful degradation (R5): pages show a "live database unreachable — fallback index may be stale" notice when a configured Neon read fails (per-request flag + `_page` banner + test).

### Changed
- MCP/REST `search` reads Neon `hybrid_search` first (local fastembed query vector, sector filter) with the SQLite index as fallback; `/api/stats` reads Neon first too.
- `server.http_app(with_web=False)` + `LIBRARY_WEB=off`: the backend container mounts no UI routes (tested).
- Docs sweep: HOSTING.md (split section: deploy steps, secrets, degradation, rollback), ARCHITECTURE.md (Neon as the live read layer, incremental publish pipeline, split hosting), plan §7 log. USER_GUIDE.md intentionally untouched until the cutover deploys.

### Not deployed
- The live cutover (P2.4) waits on the owner's P0.3 confirmation of the backend domain. The production single-Worker deployment is untouched; `deploy/cloudflare/` remains the rollback config.

## [2026.10.31.2] — 2026-10-31 — Frontend/backend split: Phase 0 audit + Phase 1 (web reads Neon) landed

### Added
- Phase 0 audit (`research/frontend-split/read-paths.md`): every web.py handler mapped to today's data source and its Neon counterpart, verified against live Neon; gaps found and closed.
- `agent/pg.py` catalog-read layer for the web UI: `library_stats`, `tech_cards`/`tech_card`, `vendor_rows`/`vendor_row`/`vendor_names`, `card_names`, `coverage_queue`, `source_rows`/`source_row`, `document_row`, `gap_rows`, `register_rows`, `equipment_rows`/`equipment_row`, `search_vector_count`, `search_library` (hybrid_search + per-kind enrichment).
- The web pages now read **Neon first with the SQLite index as automatic fallback** (`web._neon_first`): home, search, technologies, vendors (incl. coverage queue from og), equipment (detail incl. sources from og.equipment), register, sources, documents (full text from og.document.body), gaps, source pages. Offline tests stay green.
- `tests/test_render_parity.py` (gated on `TEST_DATABASE_URL`, scratch-only): 11 content-parity tests across every page, including byte-identical document text. Verified 11/11 against a throwaway pgvector container (test_graph db tests 8/8 too).
- `agent/embed.py --incremental` (R6): vectors cached by (kind, ref) + text hash in `build/embed-cache.db`; only new/changed rows embed; `--kind`/`--ref` narrow by-id; a model change wipes the cache; an existing vectors table is adopted on first run. A one-supplier publish embeds in seconds.

### Changed
- Postgres schema (idempotent upgrades in `db/schema.sql`): `document.body` (open-licence text only, restricted stays NULL), `vendor.aliases`, `equipment.sources`, `source.embedding` + generated `tsv`; `hybrid_search(q, qvec, k, sector)` gains the `source` kind, an optional sector filter and **per-kind rank pools** (a global pool let 11k passages crowd cards, vendors, equipment and sources out of every result — fixed); the old 3-arg overload is dropped. Neon reloaded in one transaction: 12,586 vectors preserved.
- The Postgres loader now chunks with the summary prefix exactly like `library.build`, so chunk ids (and vectors) match one-to-one across the SQLite and Neon layers; the 27-chunk drift between the layers is closed.

## [2026.10.31.1] — 2026-10-31 — Frontend/backend split plan approved (decision #34)

### Added
- docs/FRONTEND_BACKEND_SPLIT_PLAN.md: two containers (web UI + API) over shared Neon; sync inherent (no deploy for data changes); embeddings only in the publish pipeline (incremental embed R6); equipment layer included; phases 0-3 with sequencer research/frontend-split/state.json and a ready new-session prompt (§6).

## [2026.10.31.0] — 2026-10-30 — Second-level nav row; external links new-tab; layer-split Dockerfile

### Changed
- Header: three links (Library, Database, Account); the active group's items render as the tab-style second-level row under the header on every page (replaces the dropdowns; Sign out back in the bar). External links open in a new tab (rel=noopener).
- Dockerfile layer split: the embed stage consumes only catalog/open-corpus/taxonomy + library/technologies/vendors/embed — UI and API code changes no longer re-run the ~25-minute embed on deploy (OMP_NUM_THREADS=4 in the stage).

## [2026.10.30.5] — 2026-10-30 — JEREH vendor record plus supplier links on six cards (owner request)

### Added
- `catalog/vendors/jereh.json`: Yantai Jereh Oilfield Services Group (002353.SZ) — oilfield equipment/EPC group whose fast-growing power business covers the Power2Go mobile gas turbine genset line-up (8-45 MW), gas reciprocating gensets (3 kVA-3,300 kVA), SGT-A05 packages and the FTAI J&F Power Systems JV (USD 1.465 bn initial genset order for an international cloud provider, 2026-07-22). Seven read sources cited.
- JEREH added to the supplier lists of pwr-mobile-gas-turbine-plants, pwr-aeroderivative-turbines, pwr-gas-engines, pwr-cogeneration-chp, pwr-lithium-ion-bess and ups-hydraulic-fracturing.
- Vendor count is 415; `catalog.jsonl`, `vendors.jsonl` and indexes regenerated.

## [2026.10.30.5] — 2026-10-30 — Vectors baked into the image; dropdown auto-close

### Fixed
- vectors: 0 on the hosted stats (owner report): the image built the keyword index only, so hosted keyword fusion never had stored vectors and the semantic badge was misleading. The Dockerfile now runs agent/embed.py at build (fastembed added to requirements-agent.txt): /api/stats shows 11,440 vectors + the embedding model, the container embeds queries locally (exact parity), and the edge /__embed stays as fallback. The /search badge now reflects real fusion.
- Header dropdown menus auto-close on outside click, link click and Escape (f-string braces escaped — the first cut broke test collection).

### Changed
- Deploy `32b6d112` live-verified (build embed added ~35 min to the image build — the publish cycle is slower now; vectors also need no Mac embed before deploy for the hosted copy).
- Concurrent session noted: JEREH vendor record (415 vendors).

## [2026.10.30.4] — 2026-10-30 — Semantic search via Workers AI edge embeddings (decision #32); categorized web nav

### Added
- Edge `/__embed` route (master-key gated) running `@cf/baai/bge-small-en-v1.5` through the new Workers AI binding — query vectors for hosted search fusion, same 384-dim model family the index was built with.
- `agent/embed_client.py`: query-vector client (local fastembed first, then the edge service; literal-host allowlist, redirects refused, bounded cache; failures fall back to keyword-only and are never cached). Wired into the MCP `search` tool, `/api/search`, the `/search` page (now with a semantic/keyword badge) and `/database/search` (hybrid_search gets its qvec hosted). `requests` added to requirements-agent.txt.

### Changed
- Header nav grouped into Library and Database dropdown menus plus an Account menu with sign-out (pure `<details>`, no JS); home page gains Library and Database tile sections.
- Tests: embed_client suite (allowlist, cache, failure modes, local-first) and two query-vector fusion tests — 839 passed.

## [2026.10.30.3] — 2026-10-30 — Handover refresh; Neon and search-mode status

### Changed
- docs/STATUS.md Handover rewritten to the current state (399 sources, 202 documents, 299 cards, 414 vendors, 830 gaps) with numbers checked against the repository; the Current numbers table updated to match.
- Neon status stated plainly: embeddings finished, last reload 2026-10-30 holds 12,577 vectors and 413 vendors (one behind the repo); hosted `search` and `/database/search` are keyword-only because the image ships no embedder.
- Decisions 14, 23 and 25 now name https://techlib.hilir.app instead of the retired techlibrary.tenunan.com.

## [2026.10.30.2] — 2026-10-30 — Coverage queue closes empty; queue behaviour change (decision #31)

### Added
- Vendor `qatargas` (QatarEnergy LNG; aliases Qatargas, RasGas) and Foster Wheeler/Amec aliases on `wood`. Vendors 413 → 414.

### Changed
- `tools/build.py` and `agent/web.py` coverage-queue logic (decision #31): '/'-compounds split and matched part by part; descriptive phrases moved to a "Card notes" section. The queue is empty — every named supplier on all 299 cards is in the directory. Short-form aliases added to blue-planet/carboncure/planetary (card-string mismatch class).
- Deploy `ea521ee2` live-verified (399 sources / 414 vendors; /vendors shows empty queue + notes).

## [2026.10.30.1] — 2026-10-30 — Vendor queue closure + categories refinement; catalog 399, vendors 413

### Added
- 23 vendor records closing the named-vendor coverage queue (incl. boiler OEMs Babcock & Wilcox, Cleaver-Brooks, Sumitomo SHI FW per owner request; fusion/CSP/floating-solar/utilities cluster; Alfa Laval, Koch-Glitsch); alias fixes for ihi/drax/yokogawa/worley/mitsubishi-power. Vendors 394 → 413; remaining queue = non-vendor placeholders only.
- 5 sources (METI Green Innovation Fund, MIT CCS Project Database, World Bank GFMR flaring partnership, EAGE, Petroleum Research journal). Catalog 394 → 399.

### Changed
- A4b: vendor `categories` refined by two serial flash batches — 200 of 413 records corrected.
- A6: 14 more source records verified (batches 1-2); EUBCE record corrected to free-registration (proceedings behind a free account at etaflorence.it/proceedings).
- A9: 10 event/standards candidates queued (SPE ATCE, WGC, ISO 19880/14687, ASME BPVC, SIRIM…); republish deploy 82aeca5c live-verified.

## [2026.10.29.8] — 2026-10-29 — Runbook execution: A2/A3/A4/A5/A6/A8/A11, catalog 394, vendors 394

### Added
- tools/discover_sources.py (+6 tests): channel-1 miner, 172 candidates queued; tools/categorise_vendors.py: rule-based categories backfill of all 390 vendor records; vendor schema gains optional `categories` enum (12 values) + presence test.
- 23 sources registered via A3 batches 1-3 (IADC, CISA ICS, Hydraulic Institute, FM Global, CanmetENERGY, CERI, EHB, Energy Intelligence, IEA Bioenergy, IEA PVPS, IMO/MARPOL, INL, NREL ATB, DOE H2 records/HDSAM, DOE Wind Market, EPA AP-42, Maritime Executive, Ship & Bunker, NFOGM, Plastics Recyclers EU, SG MPA, NERSA, GSQ Queensland); 8 vendors (fluor, wood, petrofac, worley, bechtel, mcdermott, cooec, cpecc) + Kanadevia Inova alias fix.
- A8 OpenAlex sweep: 8 high-frequency venues queued as candidates; A5 audit clean; A6 batch 1 verified 8 records (incl. aep-journal rename fix, aker-carbon-capture dead domain).

## [2026.10.29.7] — 2026-10-29 — Plan v3: rewritten as a precise agent runbook

### Changed
- docs/SOURCE_DISCOVERY_PLAN.md restructured into an operational runbook any zero-context agent can execute: entry protocol, driving-file shapes, standing rules with full schema/enum reference and documented traps, flash-max worker contract with prompt template, per-block procedures A2–A12 with exact commands, state-update and candidate-outcome protocols, parked owner-only list. Scope unchanged from v2.

## [2026.10.29.6] — 2026-10-29 — Source discovery plan v2: autonomous sequencing, 43 seeded candidates, categorization stream

### Changed
- docs/SOURCE_DISCOVERY_PLAN.md rewritten (owner direction): continuous multi-agent execution without owner intervention — blocks A1–A12 tracked in a committed sequencer (research/source-discovery/state.json), human-dependent items parked behind, temporary failures retried and re-sequenced after every block outcome.
- research/source-discovery/ (candidates.jsonl queue + state.json) now versioned (gitignore exception); inbox stays local.

### Added
- Block A1 done: 43 candidates mined from gap where-hints (34 sources incl. IADC, IMO, INL, EPA AP-42/GHGRP, World Bank GGFR, EAGE, Maritime Executive, Ship & Bunker; 8 vendors incl. BP, Hengli, Rongke retry, Kanadevia rename fix).
- Categorization work stream: vendor `categories` enum (A4), source_type audit (A5), verification sweep of 193 unverified records (A6); equipment index proposed, undecided.

## [2026.10.29.5] — 2026-10-29 — Korean and Japanese plant-EPC cohort; plan gains vendor-coverage section

### Added
- Nine contractor records: `samsung-engineering` (Samsung E&A — TA'ZIZ methanol, Jubail refinery package), `hyundai-ec` (Al-Zour, first Korean EPC US nuclear win), `sk-ecoplant` (ex-SK E&C), `daelim`, `gs-ec` (USD 7.2 bn Saudi gas-plant expansion with Samsung E&A), `kepco-ec` (APR1400 design/E&C), `doosan-enerbility` (turbines/HRSG/nuclear forgings), `jgc` (LNG-dominated EPC, PFLNG Satu, PNG LNG, JGC-Toyo fuel-ammonia alliance) and `toyo` (ammonia-plant EPC leader). `chiyoda` broadened from H2 licensor to full LNG/refinery EPC. Vendors 378 → 390.
- docs/SOURCE_DISCOVERY_PLAN.md: new "who can supply, build, construct and maintain" vendor-coverage section with the regional cohort log (CN done, KR/JP done) and next cohorts (Western EPC, NOC engineering arms).

## [2026.10.29.4] — 2026-10-29 — Chinese EPC/supplier coverage: Wison, Sinopec, Sinopec Engineering registered

### Added
- Vendor records `wison` (Wison Engineering + Wison New Energies — FLNG/FPSO EPCIC from the Nantong yard, Baleine Phase 3 FPSO EPCIC, Tango FLNG, Shell-licensed DMR FLNG collaboration), `sinopec` (operator/developer/supplier; Kuqa green hydrogen; licensor via source sinopec-tech) and `sinopec-engineering` (SEG, HKEX 2386 — epc/licensor; SATORP expansion and Kazakhstan butadiene EPC). Vendors 378 → 381.
- Closes the owner's check: the vendor layer already models who can supply/build/construct/maintain (roles + products + per-technology links in search, MCP, REST, web, Neon and the graph); the gap was Chinese-EPC coverage.

## [2026.10.29.3] — 2026-10-29 — iRecruit candidate resolved: source `irecruit` registered

### Added
- Source record `irecruit` (irecruit.co — US construction/AEC recruiting firm; its free 2026 reports — data-center cost per MW benchmarks, salary guides, nuclear/SMR and renewables construction — are tier-3 market context on PWR cards). Catalog now 371 records; all four owner-named candidates registered; candidates queue and plan table updated.

## [2026.10.29.2] — 2026-10-29 — Source discovery plan; EUBCE, Gas Turbine World, USP&E registered

### Added
- docs/SOURCE_DISCOVERY_PLAN.md (decision #30): the standing programme for finding sources the catalog does not know — five channels (corpus citation mining, OpenAlex/Crossref venue analysis, vendor provenance, event/standards sweeps, owner inbox) into one triage queue with access-class collection rules; Wave 0 scoped (discover_sources.py, vendor crawl, first EUBCE batch, first OpenAlex run).
- Source record `eubce` (conference, open-access proceedings via ETA-Florence, tier 1) and source record `gas-turbine-world` (Pequot handbook, paywalled, summary-only, manual extracts only). Catalog now 370 records.
- Vendor record `uspe-global` (frontier-markets power-station EPC/rental/operation; 378 vendors total).
- Owner inbox `research/source-discovery/inbox.local.txt` + candidate queue `candidates.jsonl` (gitignored working files).

### Changed
- docs/STATUS.md backlog now leads with source discovery as the main effort; docs/DECISIONS.md #30; AGENTS.md read-next table points at the plan.

## [2026.10.29.1] — 2026-10-29 — Wave 4 verified: 91 process gaps closed, register 905 → 830

### Changed
- Flash workers restored (agent model-account fix); four serial verification batches ran per-page article checks over the 111 Wave-4 kept leads, closing 91 general-knowledge process gaps whose attached Wikipedia authorities genuinely cover the card's process descriptions (each closed gap cites its article as a marked secondary source). 20 honest keeps with per-article scope shortfalls recorded.
- 28 arXiv full-text PDFs downloaded and converted to corpus-markdown drafts in corpus/_inbox/arxiv-fulltext/ (intake next session).

## [2026.10.27.14] — 2026-10-28 — vendor directory complete (378), Wave 4 executed, citation binding, terms-check pass

### Added
- Vendor directory completed across all 15 sectors (205 → 378 records); the coverage queue now lists only non-vendor category placeholders.
- Wave 4 executed in two passes: 132 verified open process-authority leads attached to general-knowledge gaps, then automated secondary-source cross-checks closed 18 (the 111 below threshold keep the lead and a verification action).
- 14 new catalog source records for the most frequently-cited uncatalogued URLs (catalog now 368 records).
- Automated terms-check pass over all 26 flagged sources (6 fetched with findings recorded, 20 confirmed needing browser sessions).

## [2026.10.27.13] — 2026-10-28 — vendor directory +71: UPS and H2 sectors fully covered

### Added
- 134 new vendor records (71 → 205): the entire UPS coverage queue (SLB, Halliburton, Weatherford, NOV, Nabors, SBM Offshore, MODEC, MISC, BiSN, Wellstrom, Exedra, Axter, Interwell, seismic contractors, NOCs and operators) and the entire H2 queue (electrolyser makers Nel/ITM/Enapter/John Cockerill/HydrogenPro/PERIC/LONGi/nucera, fuel cells Ballard/Bloom/Toyota, storage Hexagon Purus and HyStock, liquefaction Kawasaki, crackers Hazer/Monolith/BASF, DRI Midrex/HYBRIT/Stegra, e-fuels INERATEC/Infinium/Velocys, industrials Air Liquide/Air Products/Linde/Topsoe/Johnson Matthey/KBR/Casale/Yara). Aliases matched to every card supplier string; the coverage queue now lists only genuinely unrecorded names.

## [2026.10.27.12] — 2026-10-28 — Wave 3 complete: all 36 sector batches swept, 1,012 → 921 open gaps

### Changed
- All 15 sectors swept (CCS-2/3, H2 all four batches, ROT/MAT/INS/DIG/LNG/HSE/PRC included; 153 closures in the wave). Highlights: Carbfix injection below USD 25/t, MCi Myrtle ex-situ plant, UNDO basalt trials, Verdox 1 GJ/t electro-swing, Sleipner and Northern Lights storage references with costs, ammonia marine world-firsts (Singapore 2024), biogas-upgrading energy by route, Stegra Boden, natural-hydrogen cost estimates (IEAGHG), e-fuel cost ranges, STH efficiency records, PCHE design envelope, OSC/OSDU licence resolved (Apache-2.0), Sakhalin-2 DMR trains, PFLNG Satu, and OEM supplier entries across compressors, pumps, valves, heat exchangers, NDT, FRP, RBI, APC, DCS, OT security, analysers, SIS, IIoT, AI-maintenance and process simulation. Every kept gap now carries a dated clause recording what was searched.

## [2026.10.27.11] — 2026-10-28 — Wave 3 continues: 1,012 → 957 open gaps

### Changed
- Wave 3 sector sweeps extended: PCH, GAS and MID sectors complete plus CCS-1 (register 1,012 → 957). Highlights: Motunui methanol-to-gasoline (14,500 bpd, 1985), Pearl GTL conversion scale, helium supply by plant (USGS), Hammerfest all-electric LNG, NGV fleet numbers (DOE AFDC), Mont Belvieu NGL hub, Northern Lights four 7,500 m3 LCO2 carriers, HyDeploy 20% hydrogen blends, LNG newbuild price (~$248m, Clarksons 2025), Suiso Frontier first LH2 shipment, TAPS first drag-reducer use (1979), Porthos 55 km CO2 pipeline, Allam-cycle status resolved negative (no utility-scale plant; NET Power hub withdrawn), Exomad Green biochar, CarbonCure mineralisation figures.

## [2026.10.27.10] — 2026-10-28 — Wave 3 sector sweeps begun: 1,074 → 1,012 open gaps

### Changed
- Wave 3 of the gap-closure plan started: the whole UPS sector (six batches) and PWR batches 1–2 swept by web research, 62 gaps closed with dated sources (Asgard subsea compression, Clair Ridge LoSal, Johan Sverdrup electrification, nanofluid-EOR first field trial, HTR-PM, JERA Hekinan ammonia co-firing, Hywind Tampen, Hornsdale grid-forming, ±1,100 kV UHVDC, MEOR field costs, Dubai WTE, Noor CSP, CAES references, and more); about 90 kept gaps gained dated search-evidence clauses. Executed inline after the flash subagent provider became unavailable.

## [2026.10.27.9] — 2026-10-28 — gap-closure Waves 1–2 executed: 1,118 → 1,074 open gaps

### Changed
- 44 card gaps closed with quoted, corpus- or web-sourced figures: amine reboiler duty 2.4–2.7 GJ/t CO2 from the NETL Baseline stream tables, six operating BECCS plants from the Global CCS Institute 2026 status, UKCS P&A cost benchmarks (GBP 4.95m/well 2025) and named plug-technology suppliers, PEM stack lifetime settled at 40,000 h (newer DOE record resolves the conflicting-source gap), Kasawari CCS start-up conflict resolved (no injection yet; first injection targeted 2027), CCGT costs from AEO2026 (1,086 USD/kW single-shaft, 2025$), salt-cavern H2 storage costs (2.30 USD/kg levelized, 51m USD capex per cavern), CO2-EOR utilisation 0.3–0.6 t CO2/bbl, ATR-CCS reference plants and 2024 LCOH ranges from the IEA Global Hydrogen Review, TRL citations from the July 2026 ETP guide (depleted-field storage 8, CO2 compression/pipeline 9, CO2 shipping 7–8, instrumented air 9), LEMIGAS polymer-flood recovery figures, and eight dated status re-checks (Longlaville, Seville, Sukowati, Siluria OCM, Fram Sør, oxyfuel cement, PureCycle operating rate, e-cracking checked — nothing published). Kept gaps gained dated search-evidence clauses; the ETP guide's absence of upstream O&G rows and the abstract-only state of the arXiv and OSTI corpus files are recorded per gap.
- Fixed wrong data on ups-well-plug-abandonment: the H-11 cost entries carried the paper's 2066 projections (USD 505,737.59 / 1,170,558.11); corrected to its 2026 calculations (USD 179,276.30 SNI / USD 414,945.09 NORSOK).

## [2026.10.27.8] — 2026-10-28 — per-user API keys; account page

### Added
- Accounts get API keys: self-service at `/account` (create with a label — the raw `hlt_…` key is shown once, only its sha256 stored; revoke; last-used shown) and admin-wide management at `/admin` (mint for any account, revoke any). A key acts as its owning account — same role and rights, recorded in analytics — and works on the web UI, REST and MCP via `x-api-key`. Keys cascade-delete with the account; revocation is immediate.
- The edge worker passes `hlt_` keys through to the container (which resolves them against the account store) and injects the `USER_STORE_URL` DSN per request (`x-user-store-dsn`), so container instances predating a secret rotation still see the current DSN; a client cannot inject its own.

## [2026.10.27.7] — 2026-10-27 — admin view: roles, account management, login data and analytics

### Added
- Roles: `LIBRARY_USERS` entries take an optional trailing `|admin` (default `user`); the library key always has admin rights. `user` sessions get 403 on admin pages.
- `/admin`: account list with roles and source, account creation with a default password, account deletion (revoking sessions within the account-cache window), plus login data (who, when, success/failure, IP) and analytics (sign-ins and failed attempts over 7 days, views and searches per day, most-viewed pages). An Admin link appears in the nav for admins.
- Durable store for accounts created on the page and all activity events: Neon schema `library` (`db/library.sql`, deliberately outside the reload-truncated schema `og`), written through the least-privilege role `library_app` via the new `USER_STORE_URL` secret (provision or rotate with `python tools/provision_userstore.py`). Sessions are now only valid while the account still exists. Without the secret the library runs env-only: accounts come from the `LIBRARY_USERS` secret, the admin page says creation and analytics are unavailable, and no events are recorded.

## [2026.10.27.6] — 2026-10-27 — gap closure plan

### Added
- `docs/GAP_CLOSURE_PLAN.md`: the programme for closing the 1,118 open card gaps — a 13-method toolbox in escalation order (local corpus mining, semantic search, web fetch/search, blocked-host mirrors, alternate reader, search agent, Wayback, browser use, computer use, manual inbox, catalog binding, flash workers, publish ops), seven waves starting with offline mining of the already-collected 2026-10-25 documents, and the flash-worker task contract with build/pytest gates per batch.

## [2026.10.27.5] — 2026-10-27 — login page no longer discloses account internals

### Fixed
- The public `/login` page no longer mentions the `LIBRARY_USERS` secret name, the internal docs path or how the key is used by agents (`x-api-key` header). Both sign-in forms (email + password, and the library key) always render per the owner's preference; with no accounts configured, an email attempt fails exactly like a wrong password (generic 401 after the damping delay), so the page reveals nothing about account state.

## [2026.10.27.4] — 2026-10-27 — renamed to HILIR Technology Library

### Changed
- The app is now **HILIR Technology Library**: web UI page titles and header brand, REST OpenAPI title, `/health` service banner, OAuth consent page, MCP server `name` (`hilir-tech-library`), and the README title. The web-session HMAC label changed, so existing browser sessions re-login once. The GitHub repository is now `tenunan-dev/hilir-tech-library` (old URLs redirect); schema `$id`, collector user agent and doc links follow, as do the local config folder (`~/.config/hilir-tech-library`) and the local clone folder. Deliberately unchanged: the Cloudflare Worker name `og-tech-library` (renaming would create a new Worker and lose its secrets/routes), the Neon schema `og` and role `og_mcp_read` (database internals), and historical mentions in archives.

## [2026.10.27.3] — 2026-10-27 — OCR for the two scanned standards; vectors and Neon reloaded

### Added
- The two Scribd scans with no text layer were OCR'd into the corpus with Apple Vision (en-US + id-ID, accurate mode): SNI 13-6910-2002 (266 pp, bilingual Indonesian/English) and SKK Migas PTK-040/2023/S9 Rev.02 (41 pp, whose cover confirms the subject is Abandonment and Site Restoration in post-operation activities — record name updated). Corpus is 174 documents; the OCR wording follows the recognition.
- Vectors rebuilt over the full index (11,725 rows) and Neon reloaded with `--include-restricted`, so the six Scribd-derived documents are searchable semantically in the database layer too; hosted Worker redeployed (`edd3422f`, 354 sources). The reload also surfaced NUL control bytes in two older corpus documents (extraction debris) — stripped corpus-wide and hashes resynced. Note for the next embed run: cap fastembed's thread pool (`threads=4`); the default pool thrashed for two hours without finishing on the Mac under load.

## [2026.10.27.2] — 2026-10-27 — Scribd-hosted references collected (PDF + text layer)

### Added
- Six new sources for documents cited by the two SCOG vol. 49 no. 3 papers that are publicly reachable only as Scribd copies: SNI 13-6910-2002 (BSN drilling safety standard, 266 pp scan), NORSOK D-010 Rev. 4 Well Integrity Updates (14 pp, text layer), SKK Migas PTK-040/2023/S9 work procedure (41 pp scan), the Azeez 2019 TU Crete MSc thesis on torque and drag (73 pp, text layer), Eren, Caglayan & Kök 2017 (IJOGCT 16(3), text layer) and Samuel & Gao 2014 Horizontal Drilling Engineering (one-page anonymous preview only). Catalog is 354 sources.
- Four of them carry text layers and entered the corpus as documents (172 total); all six PDFs (assembled from the viewable page images) plus their text-source HTML files live in `corpus/_inbox/<source-id>/` with `.url` sidecars. Scribd blocks plain HTTP clients (JavaScript challenge) and premium-gates downloads, so everything came in through the browser + manual-inbox path with `automated_access: prohibited` recorded from the Global Terms of Use.

## [2026.10.27.1] — 2026-10-27 — named accounts for the web UI; deployed to techlib.hilir.app

### Changed
- Old domain retired on the owner's decision: `techlibrary.tenunan.com` removed from the Worker's custom domains and DNS (version `948621c4`); **https://techlib.hilir.app is the only home, including /mcp**. Old links no longer resolve.

### Added
- Multiple-user sign-in: `/login` accepts an email + password in addition to the library API key. Accounts live in the optional `LIBRARY_USERS` secret as `email|name|scrypt-hash` entries (created with `python agent/users.py entry`); password hashes are salted scrypt, never stored or committed. Account sessions are stateless signed cookies (`v2|payload|hmac`, 30 days) so revocation is just removing the entry from the secret; the key path is unchanged for agents and the owner. Failed sign-ins sleep 0.5 s.
- Deploy `d8f51240`: the vendor layer, graph network, atlas and database tabs went live on https://techlib.hilir.app on the owner's request (2026-10-26.5 features + 2026-10-26.4…).

## [2026.10.26.5] — 2026-10-26 — vendor layer in every surface; graph atlas and network view

### Added
- Vendors are searchable everywhere: the SQLite index gains a `vendor` kind (FTS + vectors, sector-filterable via the linked cards), Postgres gains an `og.vendor` table in `hybrid_search`, and the knowledge graph gains `vendor:` nodes with `supplies` edges (record → cards) and `alias_of` edges (free-text card supplier org → its curated record). MCP tools: `search(kind="vendor")`, `list_vendors`, `get_vendor` (14 tools). REST: `GET /api/vendors`, `GET /api/vendors/{id}`.
- Web UI, database graph: `/database/graph` is now an interactive force-directed network on canvas — search a node with autocomplete, filter relations, click for a details drawer, double-click to expand a neighbourhood, pan and zoom; the previous table walk stays as the no-JavaScript fallback.
- Web UI, atlas: `/database/map` draws the whole knowledge graph as a constellation — one bubble per node kind sized by its live count, one drifting dot per real node, ribbons for the relations between kinds; clicking a bubble opens the network view at that kind's most connected node.
- Web UI, `/vendors`: the directory with roles, products and linked cards, plus the live coverage queue of supplier names not yet recorded.
- Postgres helpers behind the views: `node_row`, `node_search`, `neighborhood` (center + walk + edges in one payload), `graph_overview`, `top_node` — all bound-parameter only, ids validated before they reach SQL.

## [2026.10.26.4] — 2026-10-26 — unrestricted acquisition policy; catalog-sweep integration

### Changed
- Owner decision #29: acquisition is unrestricted — agents may fetch and store any publicly reachable content regardless of licence, terms or robots preferences; `licence` and `reuse_level` are recorded labels, not gates. AGENTS.md rules 1, 2, 4 and 7 rewritten; README, MAINTAINER_MANUAL, collectors/README, ARCHITECTURE and STATUS aligned. The repository stays private; inclusion in reports, corpus and exports is decided manually by the owner. Supersedes the acquisition-gating parts of decisions 3, 5, 6, 7, 8 and the arXiv exception 9.

### Added
- `tools/research_to_catalog.py`: converts catalog-sweep result JSONs into draft source records — dedups against the catalog by URL/name, validates against `schema/source.schema.json`, writes `verification: unverified` / `reuse_level: catalog-only` drafts, quarantines invalid inputs to `<results>/_needs_review/`.
- `research/fields-template.yaml`: 20-field sweep template mirroring the source schema (sweep snapshots and results live in the gitignored `research/`).

## [2026.10.26.3] — 2026-10-26 — modular power plant cards; vendors directory

### Added
- Six modular power plant cards (PWR), taking the library to 299 cards covering all 306 register entries.
- Vendors directory: `catalog/vendors/`, 71 records, power sector first, with the coverage queue for the other sectors in `catalog/index/vendors.md` (decision #28).

### Notes
- Neon's vectors and `similar_to` edges predate these cards: re-run the embed chain (`python agent/embed.py`, then the Neon reload) before the next database refresh, or the new cards load without vectors.

## [2026.10.26.2] — 2026-10-26 — Neon live, database over MCP, web interface

### Added
- **Neon Postgres layer, live**: project `patient-dew-83888795` (Singapore, Postgres 18.6), loaded with 348 sources, 168 documents, 9,835 embedded passages, 293 cards, the 300-entry register, 3,093 nodes and 8,982 graph edges, plus 1,465 semantic `similar_to` edges.
- **Database access for agents**: read-only role `og_mcp_read` (`db/readonly.sql`, minted by `tools/load_postgres.py --grant-readonly`; SELECT-only grants, forced read-only transactions, 15 s statement timeout) behind three new MCP tools — `sql_query`, `db_catalog`, `graph_neighbors` (12 tools total).
- **Web interface** at the same origin (https://techlib.hilir.app): sign in once with the library key; cards with rendered block diagrams, register, sources, documents, gaps, and database pages with a read-only SQL console, hybrid search and a graph browser.
- **Changelog and docs archive**: this file; `docs/archive/` with date+version filenames and nothing deleted; the STATUS.md log for 2026-10-23 – 2026-10-25 archived there.

### Changed
- `tools/load_postgres.py` loads inside a psycopg pipeline (27 s to Neon; per-round-trip loading ran 13 minutes and dropped the connection) and executes the schema statement-by-statement.
- The container reaches the internet for Neon and receives the read-only DSN as the Worker secret `DATABASE_URL`; the Dockerfile installs psycopg.
- Documentation swept current: README, ARCHITECTURE, USER_GUIDE, MAINTAINER_MANUAL, agent README.

### Known limits
- Hosted `search` and `/database/search` are keyword-only (the image ships no embedder); the vectors in Postgres serve `hybrid_search`'s vector half through the SQL console anywhere.

## [2026.10.26.1] — 2026-10-26 — new home techlib.hilir.app

### Changed
- The hosted server moved from techlibrary.tenunan.com to https://techlib.hilir.app (same Worker `og-tech-library` and Cloudflare account; both domains attached during the transition). OAuth grants are per-URL, so claude.ai connectors must be re-added at the new address.
- Documented curl connection test (health, stats, MCP handshake, tool call) with its first recorded run.

## [2026.10.25] — all 300 register entries carded; Postgres layer; acquisition sweep

### Added
- Technology cards completed: 293 cards cover all 300 register entries across UPS–CCS and the cross-cutting disciplines (PRC, ROT, INS, MAT, HSE, DIG); Wikipedia catalogued as a secondary source; every corpus document now carries a hand-written summary (test-enforced).
- Postgres layer built and tested locally: schema `og` with pgvector, full-text search and the knowledge graph (`db/schema.sql`, `agent/graph.py`, `tools/load_postgres.py`, `--dump-graph`).
- 24 corpus documents collected through compliant mirrors where OSTI/NREL/PNNL/MDPI blocked the collector; `docs/LOGIN_REQUIRED.md` register of gates and blocks; MDPI OAI-PMH abstract harvest (850 records).
- Card figures mined from the new documents: NETL Rev 4 capture costs (new-build NGCC 60.7 / PC 38.1 USD/t, 2018$), HEFA MJSP, ATJ conversion costs, US liquid-hydrogen capacity, CO2-shipping costs.

### Changed
- Collectors hardened after the security gate: defusedxml parsing, per-hop SSRF validation in `common._hop()`, robots.txt honoured, redirects capped at five, FTS sanitiser inlined.

### Fixed
- Mimosa commit gate durably in warn mode (login LaunchAgent), restoring agent-side commits.

## [2026.10.24] — hosted server live; cards at scale; Dataverse export

### Added
- Hosted MCP server on Cloudflare Containers (Workers Paid) at techlibrary.tenunan.com: open-licence copy only, API-key gated; REST API with a public OpenAPI 3.1 schema; OAuth sign-in for claude.ai custom connectors.
- Dataverse export for Power Platform (`tools/export_dataverse.py`, `docs/DATAVERSE.md`).
- Technology cards at scale: CCS batch, hydrogen / gas-LNG / refining batch, the gaps system (`gaps` on every card, `catalog/index/gaps.md`, `list_gaps` tool), upstream batch, IEA TRL fill; 68 LEMIGAS articles collected.

### Fixed
- Manual collector no longer counts `.url` sidecars toward `--limit`.

## [2026.10.23] — first release

### Added
- Catalog of 342 sources across 8 sectors and 6 disciplines, schema-validated, with generated indexes; licence-aware collectors (RSS, arXiv API, OSTI API, manual inbox); first collections (arXiv 24 papers, OSTI 25 records); SQLite FTS5 search index with optional fastembed embeddings; stdio MCP server; documentation set (AGENTS.md, docs/); weekly refresh and monthly link-check workflows; hosted-mode groundwork (`server.py --http`).

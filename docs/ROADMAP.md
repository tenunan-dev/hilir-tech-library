# ROADMAP — the one combined plan

**Status: ACTIVE 2026-11-07.** This is the library's single plan. Done entries keep the counts
at the time they were recorded; current counts are in `catalog/index/README.md`. Everything new — content
expansion, fills, layers, features and the standing discovery effort — sequences through here so
the batches align: one register, one evidence standard, one publish path, one documentation pass.
Supersedes the standalone discipline plan (decision #38; retired, with its history in git).

Alignment rules (apply to every item below):

1. **Register first.** Every planned card/layer gets a register entry when planned, so the
   every-card-links-to-register tests stay the alignment gate.
2. **No invented figures.** Cards and equipment carry only figures with `basis` + `source`
   (decision #33 rule, extended to the discipline layer by decision #37).
3. **One evidence bar.** New sources are catalogued with access/verification; cards cite
   catalogued sources wherever possible (≤40% uncatalogued-citation cap, decision #21).
4. **One publish path.** Content batches run `tools/build.py` + pytest, then the Postgres publish
   cycle, then deploy — per docs/DEVELOPMENT.md; auth/DNS/deploy changes stay owner-gated
   (decision #35).
5. **Docs in the same pass** (decision #36): STATUS, CHANGELOG, plan doc, decision file.

## 1. Standing effort — source discovery and document coverage

Unchanged as the standing main effort (decision #30); docs/SOURCE_DISCOVERY_PLAN.md remains its
execution detail. The roadmap folds in one targeted track:

| # | Item | Status |
|---|---|---|
| 1.1 | Five-channel discovery pipeline, triage per access class | standing |
| 1.2 | Doc-coverage targeting: **27 sources hold all 289 corpus documents**; 483 of 510 catalogued sources have none (measured 2026-11-14 — the earlier "205 of 404 sources have docs" figure counted citations, not documents, and read as far better coverage than exists). The 28-arXiv corpus was already converted; its summaries were raw stubs and are now authored (2026-11-14) | open | **re-measured 2026-11-14**, **again 2026-12-07**: still 27 sources holding 289 documents, but the catalog has grown to 2,375 sources, so 2,348 (98.8%) have no document; /sources shows the per-source count and a coverage filter, so the hole is visible on the site |
| 1.3 | Discipline sources: electrical/civil/C&I publishers and OEMs found while authoring round 2 | open |

## 2. Content expansion

### 2.1 Discipline layer (decision #37)

Batch 1 **done 2026-11-07** (commit `56cb1e0`): codes ELE + CIV added, 27 cards
(12 ELE, 10 CIV, 5 INS deepening), 4 sources (`selinc`, `hitachi-energy`, `iecex`, `hse-uk`),
tests 884 passed. Tracking tables for the 27 cards live in the archived plan; remaining work:

| # | Item | Status |
|---|---|---|
| 2.1a | Discipline vendor round into `catalog/vendors/` | **done 2026-11-07, extended 2026-11-11 and 2026-11-16** (15 added 2026-11-07; 21 more 2026-11-11: Anvil/ASC, BK Vibro, Carboline, Carpenter & Paterson, CCC, Chromalox, Aker Solutions, DEHN, Eurecat, Heerema, Hempel, Honeywell Analytics, IBM, IFS, KROHNE, Lisega, MSA Safety, Nalco Water, Nidec, Seatrium, WEG; **12 WWT vendors 2026-11-16**: Gradiant, Kemira, Modern Water, Oasys Water, Mitsubishi Chemical Aqua Solutions, Frames Group, CETCO, Aqua-Aerobic Systems, Hydro International, GHD, Headworks BIO, Primozone — 511 total, WWT queue empty). **The queue itself was the defect**: `name_key` matched exact normalised names only, so 19 registered vendors (Bauer vs BAUER Maschinen, Flottweg vs Flottweg SE, nVent vs nVent Electric) were reported missing; word-boundary prefix matching either way now applies and the queue fell 56 → 34 names. **IDC cohort 2026-11-16: 15 records** (17 names; Legrand covers Raritan, Server Technology and Starline as aliases) — 526 total, **IDC queue empty**. **ELE 2026-11-16: queue empty** — Hyundai Electric was already registered under its full name and needed an alias, not a record; GSO and TNB added as operator/utility records; 528 total. Remaining: 1 CIV (CIDB, a statutory body), 1 HSE (Flare Ventures, likely a mis-extraction of Fluenta), plus the 4 unfetched vendors Dräger/Furse/Kiewit/LS Cable. **Close-out 2026-12-07**: the four named vendors already have sourced records, CIDB is registered, and no company called Flare Ventures could be found; the HSE supplier was corrected to Fluenta on the flare card and a Fluenta vendor record added. The queue now lists suppliers named on the 7 new IDC cards, which is the next normal batch, not a defect |
| 2.1b | Discipline round 2 cards on the owner's word: PIP (piping), HVAC, telecom/naval architecture, plus deepening PRC/MAT/HSE/DIG | proposed |
| 2.1c | Equipment classes for the discipline layer (switchgear, transformers, e-houses) — decision #33 pattern | owner gate |
| 2.1d | Postgres publish cycle + deploy so batch 1 shows live | **done 2026-11-07**; the publish path is now the self-hosted database (decision #46) |

### 2.2 Fill thin spots (no new pages needed)

| # | Item | Size | Status |
|---|---|---|---|
| 2.2a | Costs fill: staged by sector, dollar-year basis mandatory, every figure evidence-fetched. **2026-11-08 pass 1 (CCS + H2, 10 cards)**: IEA figures on 5 CCS-chain cards and 5 H2 cards. **2026-11-14 pass 2 (15 cards)**: 11 ELE figures reusing the owner-accepted export-price basis already on the equipment records, plus 13 EPA fact-sheet figures across 8 WWT cards. Costs gaps 271 → 275 (4 closed, 10 new IDC cards and 29 CIV gaps recorded). **2026-11-16 pass 3 (27 figures across 25 cards, WWT-led + gas engines)**: 20 WWT cost gaps closed (SBR, trickling filters, BNR, DAF, MBBR, AGS, lamella, NF, UF, RO reuse train, FO, AOP, ozone, chlorination, brine concentration/MVC, ZLD, sludge drying, incineration, thickening, struvite), 12 more narrowed to the exact metric still missing, and gas engines gained EPA + DOE installed-cost figures. Costs gaps **300 → 275**; 45 WWT cards' worth of figures now stand at 46 on 31 of 33 WWT cards | L | **three passes done**; the 2026-11-16 pass left 275 costs gaps; **re-measured 2026-12-07** from catalog/index/gaps.md: 688 missing inputs on 332 cards in total (243 costs, 257 TRL, 91 reference plants, 97 other), 7 WWT gaps among them each with a stated reason |
| 2.2b | Reference plants / verified figures on cards without them | M | **partial 2026-11-07** (first verified figures on ele-transformers and civ-floating-structures-fpso from cited vendor pages; systematic sweep continues). **2026-12-07**: 11 reference plants added across 5 cards (ups-subsea-production-systems, civ-floating-structures-fpso, civ-offshore-platform-structures, rot-fired-heaters-low-nox-burners, hse-nox-control) by linking existing project records; 86 cards still record a reference-plant gap |
| 2.2c | Thin sectors: PRC 5, MAT 8, HSE 6, DIG 7 cards after the 2026-11-08 batch (OTS, catalyst management, corrosion monitoring, CUI, methane/LDAR, flare recovery, CMMS, cloud SCADA) | M–L | **batch done 2026-11-08**; further deepening open |
| 2.2d | Register entries without cards (list_gaps) | M | **closed 2026-12-07** — the 7 remaining IDC entries each got a sourced card (fuel-cell power, district heating tie-ins, battery load smoothing, modular data halls, commissioning and IST, DCIM and digital twins, leak detection); `catalog/index/gaps.md` now reports **0 register technologies with no card**. Earlier history: the 2026-11-08 "closed, 0 of 333" claim did not survive the IDC sector, so 17 uncovered IDC entries were found on 2026-11-14, duplicates were removed and 10 cards authored |
| 2.2e | **Gap-queue triage**: split the recorded missing inputs into chaseable and accepted classes so the queue reflects real work | S | **measured 2026-12-07** (latest run, after the IDC cards): 696 missing inputs on 339 cards — 428 chaseable (233 costs, 86 reference plants, 77 performance, 13 TRL, 19 other), 246 accepted (TRL rows whose own reason states no public TRL table exists), 11 paid-only, 5 owner benchmarks, 2 waiting on a date, 2 blocked fetches, 2 conflicting sources. The accepted, paid, owner and waiting classes are now marked with `blocked_by`, which flows to gaps.md, MCP and the web page |

### 2.3 New content layers

| # | Item | Size | Status |
|---|---|---|---|
| 2.3a | **Standards registry** — 27 seeded records (`catalog/standards.jsonl`) at /standards, linked to cards + equipment, with integrity tests | M | **done 2026-11-08** |
| 2.3b | Glossary: 60 authored term/expansion entries with related-card links, /glossary page | S | **done 2026-11-07** |

## 3. Product features (on existing data)

| # | Item | Size | Status |
|---|---|---|---|
| 3.1 | **Compare view** — 2–4 technologies side by side (maturity/TRL/performance/costs/suppliers) at /compare with ?ids= deep links | S–M | **done 2026-11-07** |
| 3.2 | Export: CSV of technologies/vendors/sources/equipment at /export?kind= (XLSX + citation export follow) | S | **done 2026-11-07** (CSV) |
| 3.3 | Charts: sector/discipline and maturity distribution bars on the home page | S | **done 2026-11-07** |
| 3.4 | Discipline/region search filters on /search (backend already supported both; UI selects added) | S | **done 2026-11-07** |
| 3.5 | API reference page at /database/api, generated from openapi_spec (Swagger try-it-out is not possible cross-door with Access auth; reference + SQL console cover the need) | S | **done 2026-11-07** |
| 3.6 | Saved items (pin cards/vendors to account; userstore exists) | M | open |
| 3.7 | "Ask the library" — RAG web endpoint over the indexed chunks | L | owner gate (key routing) |

## 4. Sequencing

Recommended order for the next sessions, each a self-contained batch (build → tests → docs →
commit; Postgres publish + deploy bundled when the owner says go):

1. **Quick wins** — 3.1 compare, 3.3 charts, 3.5 playground, 3.4 filters, 3.2 export.
2. **Vendor round** (2.1a) — aligns with the card supplier lists the discipline batch introduced.
3. **Fills** (2.2b reference plants, then 2.2a costs staged by sector) — every new card from any
   track joins the same fill backlog, so costs/reference-plant sweeps cover discipline cards too.
4. **Layers** (2.3b glossary → 2.3a standards registry) — glossary seeds cheaply from the now
   larger alias pool; standards registry builds on the IEC links already collected.
5. **Round 2 disciplines** (2.1b) and remaining sectors (2.2c) on the owner's word.

## 5. Where things live

| Thing | File |
|---|---|
| This plan (single source) | docs/ROADMAP.md |
| Source discovery execution | docs/SOURCE_DISCOVERY_PLAN.md (decision #30) |
| Equipment layer rules | decision #33 |
| Publish/runbook | docs/DEVELOPMENT.md |
| Card tracking (batch 1) | `catalog/index/gaps.md` (open gaps) |
| Decisions | docs/DECISIONS.md |

## 6. MCP acceptance follow-up (2026-12-06)

A live five-project test (CCUS, urea, LNG, biomass and power) exercised the 32-tool MCP surface.
The search guide is [MCP.md](MCP.md) §4. All items below were closed on 2026-12-06.

| # | Item | Why it matters | Size | Status |
| --- | --- | --- | --- | --- |
| 6.1 | Glossary: `CCUS`, `C3MR`, `MRV`, `BECCS`, `904L`, `AP-X`, `UASB` | The first thing an engineer types; all now resolve in `get_glossary_term` | S | **done 2026-12-06** |
| 6.2 | Missing project records: LNG Canada, Drax | Both now have sourced project records with explicit remaining gaps | S | **done 2026-12-06** |
| 6.3 | Missing equipment classes: steam turbine/generator, LNG MCHE/cryogenic exchanger, CO2 compressor | All three classes now exist with OEM-printed envelopes and gaps | M | **done 2026-12-06** |
| 6.4 | Urea-grade materials (316L UG, 2RE69) and ammonia standards; record that 904L is not a urea grade | Urea searches now rank 316L UG/2RE69 first (cement remains only as a urea-storage-building link); ASME B31.5 and IIAR 2 added | M | **done 2026-12-06** |
| 6.5 | Standards: NFPA 59A, ASME PTC 46 | LNG and power-plant design checks now have records | S | **done 2026-12-06** |
| 6.6 | Costs: LNG liquefaction, BECCS | Both cards now carry sourced cost ranges with basis and year | M | **done 2026-12-06** |
| 6.7 | Search/data hygiene: `list_*` ranking, drawing sector tags, country normalisation, duplicate records | `list_*` now uses word-boundary/token scoring; GAS/CCS and P&ID filters work; countries canonicalised; duplicate names merged | M | **done 2026-12-06** |
| 6.8 | Documentation: MCP project queries + known limits, user-guide starter searches | Done 2026-12-06 | S | done |

The 6.2 project records were enriched on 2026-12-07: LNG Canada now records the Shell DMR process,
the five partner interests, the Phase 2 EPC award, the announced CAD 33 billion investment and a
225,000 m3 Phase 2 tank; the final Phase 1 cost is not publicly disclosed and the company gives only
"early 2030s" for Phase 2 start-up. The Drax BECCS retrofit is a separate `drax-beccs` record
(suspended) rather than a gap on the station record; its remaining gaps are FID/cost/schedule, the
contracted CO2 transport and storage route, and the Power BECCS support model. The station record's
CfD terms are now closed: GBP 109.90/MWh (2012 real) for April 2027 to March 2031, about GBP 470
million a year on the government estimate, with no BECCS support in the contract.

On 2026-12-07 the four remaining project gaps were reviewed and classified as external: the Drax
BECCS FID, cost and schedule; a signed CO2 transport and storage agreement for Drax; the Power BECCS
support model from DESNZ; and LNG Canada's Phase 2 completion date. Each depends on a third-party
publication, so each stays recorded in the record's `gaps` field with its trigger rather than being
tracked as open work. No scheduled watch was installed. The catalog side of 6.2 is complete: LNG
Canada and Drax Power Station have no gaps, and `drax-beccs` holds only these external gaps.

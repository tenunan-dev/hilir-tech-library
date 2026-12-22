# Maintainer manual

Procedures for people and AI agents who add to or update the library. Read [AGENTS.md](../AGENTS.md) for the rules first.

## Setup

```
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt -r requirements-collect.txt -r requirements-agent.txt pytest
python tools/build.py && pytest -q tests
```

Network note: collection needs direct access to publisher sites. Some cloud sandboxes block them through a proxy; run collectors on the Mini PC, which has direct access.

## 1. Add a source

1. Check it is not already there: `grep -il "<name>" catalog/sources/*.json`.
2. Create `catalog/sources/<id>.json`. Use a short kebab-case id that matches the file name. Fill every required field (see [ARCHITECTURE.md](ARCHITECTURE.md#catalog-record-schemasourceschemajson)). Start with `"verification": "unverified"`, `"last_verified": null`, and a `reuse_level` recorded from what the terms say — it is a label for the owner's manual review, not an acquisition gate (decision #29).
3. Tag at least one sector and one discipline. Add `sea` or `apac` to `regions` where they apply.
4. Run `python tools/build.py`, then commit the record and regenerated files together.

Paid or login-only sources are `catalog-only`, with `access: paywalled` or `free-registration` — recorded access reality; whether to buy credentials is the owner's call.

## 2. Verify a source's terms

1. Open the site's terms of use, copyright or licence page, and its `robots.txt`.
2. Decide the fields:

| Terms say | reuse_level | permitted_use |
| --- | --- | --- |
| Open licence (CC BY, public domain, OGL and similar) | full-text-open | any |
| Personal or non-commercial copies allowed | full-text-restricted | personal-non-commercial |
| Internal use within an organisation allowed | full-text-restricted | internal-organisation |
| No terms published, content freely downloadable | full-text-restricted | unstated |
| Copying or reproduction forbidden | summary-only | none |
| Bans AI or machine-learning use | catalog-only | none |
| Paywalled or login required | catalog-only | |

   Set `automated_access` to `prohibited` if the terms or robots.txt ban crawlers, `allowed` if they explicitly permit it, else `unstated`.

   These fields describe what the terms say. Under decision #29 they no longer gate agent acquisition (agents may fetch any publicly reachable page); they feed the owner's manual review, and only the collector pipeline acts on them.
3. Append an entry to the log (one JSON object per line) and apply it:

```
echo '[{"id": "example", "evidence": "https://example.org/terms", "finding": "Terms allow personal non-commercial copies; robots.txt allows crawling.", "reuse_level": "full-text-restricted", "permitted_use": "personal-non-commercial", "automated_access": "unstated", "licence": "proprietary"}]' | python tools/verification/add.py
python tools/apply_verification.py example
python tools/build.py
```

   Name every source id you logged. `--all` replays the whole log and reverts records edited after their
   last log entry, so use it only on purpose and review the diff.

   If you could not read the terms, add `"verified": false` and say why in `finding`; the record then appears in `catalog/index/needs-manual-check.md` for a person to check.

## 3. Collect content

```
python collectors/collect.py --list                    # what is eligible, no network
python collectors/collect.py --source osti --limit 3   # trial run first
python collectors/collect.py --source osti --limit 25
python collectors/collect.py                           # all eligible sources
python tools/build.py && python agent/library.py build
```

For a new or changed source, always do the trial run (`--limit 3`) first and open one new file under `corpus/<id>/`. It must have front matter with `licence` and `url`, and a body of real article text (or the abstract), not navigation boilerplate or an empty page. If it fails, stop and look at the raw response (see Troubleshooting) before collecting more.

Before committing, open a few new files and check they are on topic (`grep -h '^title:' corpus/<id>/*.md` lists the titles). Remove off-topic files together with their lines in `corpus/manifest.jsonl` (match on `"path": "corpus/<id>/<file>"`). Then check the manifest still matches the files: these two numbers must be equal.

```
wc -l < corpus/manifest.jsonl
find corpus -name '*.md' -not -path 'corpus/_*' -not -name README.md | wc -l
```

Commit `corpus/` with a message naming the source and the count.

### Manual inbox (sites that ban crawlers or block the collector)

1. Download the PDF or save the HTML page by hand into `corpus/_inbox/<source-id>/`.
2. Next to each file, create `<file>.url` containing the original URL.
3. Run `python collectors/collect.py --manual`. The record must be verified with a full-text reuse level.

### Add an adapter

Write a generator in `collectors/adapters.py` that yields `(title, url, body_markdown, published, extra_dict)`, use `fetch()` for every request, and register it in `ADAPTERS` under the source id. Add an offline test in `tests/test_collectors.py` that replaces `fetch` with fixtures. If the source only needs RSS, add `feeds` to its record instead.

### Tuning the arXiv search

`ARXIV_QUERY` in `collectors/adapters.py` matches title phrases only. Bare words like "pipeline", "flare", "compressor" and "carbon capture" pulled in software, astronomy and biology papers, so use qualified phrases. After a change, run a collection of 25 and check how many results are on topic before committing.

## 3b. Add or update a technology card

0. Pick the next technology from `catalog/technology-register.yaml`; keep the card's `name` identical to the register entry so they link.
1. Copy an existing card in `catalog/technologies/` (for example `ccs-calcium-looping.json`) to `<sector>-<short-name>.json`.
2. Write the principle, steps and limitations in your own words. Do not paste text from sources.
3. Every number (TRL, cost, energy, capacity) needs a `source` with the URL you read it from and, for costs, the dollar `year` and a `basis` (plant type, capture rate, scope). If the source does not state the dollar year, say so in `basis`. Never estimate or convert figures without saying how.
4. Process steps: give each an `id`; use `to` for branches and `streams` to label flows. A step without `to` flows to the next one; `"to": []` ends a branch.
5. Update `last_reviewed`, run `python tools/build.py` (validates the card and redraws `catalog/index/technologies-<SECTOR>.md`) and `python -m pytest -q tests`.
6. Status statements age quickly ("under construction", "expected 2025"): keep the source date in the text and record a `status_unchecked` gap when a status needs re-checking.
7. **Record what is missing.** Whenever a TRL, cost, performance figure, reference plant or status could not be found or verified, add an entry to the card's `gaps` list: `field`, `item`, `reason_code` (`not_in_sources_read`, `source_unreachable`, `source_not_collected`, `paid_source`, `status_unchecked`, `conflicting_sources`, `general_knowledge_only`), a one-sentence `reason`, `where` (one or more places to look: `hint`, plus `source_id` if it is in the catalog, `url` only if you actually opened it, and `access`), the next `action`, and `blocked_by` if something has to change first. Never fill a gap with a guess.
8. When you fill a gap, add the figure with its source and delete that gap entry. `catalog/index/gaps.md` (and the `list_gaps` MCP tool) list all open gaps plus register technologies with no card; use it to pick the next task.

## 4. Refresh and link checks

- `.github/workflows/refresh.yml` is manual-only (decision #39). Trigger it by hand from the Actions tab, or run the commands in its header locally.
- `python tools/check_links.py` writes `catalog/index/link-check.md`. A failing link is a prompt to re-check the record (many sites block bots); a redirect usually means the record's `url` should be updated through a verification log entry.

## 5. Search index and MCP server

- Rebuild after any change: `python agent/library.py build`, then `python agent/embed.py` if semantic search is used.
- To change ranking, edit `BM25`, `REGION_BOOST` or the coverage sort in `agent/library.py` and keep `tests/test_agent.py` passing. Spot-check with `python agent/library.py search <query>`.
- To add an MCP tool, add a function in `agent/library.py` with a test, then a thin `@server.tool()` wrapper in `agent/server.py`.

### Publish after any change

Content changes reach the hosted copy **without a deploy**: the container reads Postgres live.

```
python tools/build.py
python agent/library.py build
python agent/embed.py --incremental          # only changed rows embed; a full embed is ~12 min
export DATABASE_URL='<owner/loader DSN>'   # from the VPS vault via the deploy key; never committed
python tools/load_postgres.py --embeddings sqlite --include-restricted
python tools/export_dataverse.py --out <dir> # only when the Power Platform tables are wanted
```

Verify with `/api/version` (the drift stamp: counts and the last reload) and one search on each
door. A **code** change still deploys: `npx wrangler deploy` in the Worker you changed, or the CI
`images` workflow plus a VPS pull for container code. The three paths, with their gates and
verification, are in [DEVELOPMENT.md](DEVELOPMENT.md) §5.

The read-only role and its grants survive reloads, so `--grant-readonly` is not repeated. Details:
[POSTGRES.md](POSTGRES.md), [HOSTING.md](HOSTING.md), [DATAVERSE.md](DATAVERSE.md).

## 6. Finishing a session

1. `python tools/build.py && python -m pytest -q tests` pass.
2. Update [CURRENT-ARCHITECTURE.md](CURRENT-ARCHITECTURE.md) (counts/map) and, for new rules or owner decisions,
   [DECISIONS.md](DECISIONS.md); add a [CHANGELOG.md](../CHANGELOG.md) entry for the release. Detailed
   session history lives in git history.
3. Commit the records with the regenerated files, then push. The full checklist (including archive
   discipline and the Worker tests) is [DEVELOPMENT.md](DEVELOPMENT.md) §10.

## 7. Troubleshooting

When a collector fails, look at what the server actually sent before changing code:

```
python - <<'EOF'
import sys; sys.path.insert(0, "collectors"); import requests, common
r = requests.get("<url>", headers={"User-Agent": common.USER_AGENT}, timeout=60)
print(r.status_code, r.headers.get("Content-Type")); print(r.text[:800])
EOF
```

Make the smallest fix that works, add or update an offline test with a fixture copied from the real response, and note the fix in CHANGELOG.md.

| Problem | Cause and fix |
| --- | --- |
| `403` on every request | The host blocks the collector or the network proxy blocks the host. Record the block and move on — standard tooling only, no workarounds. Content you can reach in your own browser comes in through the manual inbox |
| `robots.txt disallows` | Recorded as a block (decision #29: robots preferences no longer gate agent acquisition). The collector code still honours robots.txt — use the manual inbox for content you want, or ask the owner to change the collector |
| JSONDecodeError from an API | It returned XML or HTML; send an `Accept` header through `fetch(url, headers=...)` |
| `403` with an "Access Denied" HTML page (Akamai, Cloudflare), even for robots.txt | CDN bot protection for our user agent. Same rule as any block: record it in the source record's `notes` with evidence, no workaround; use the manual inbox for specific items |
| XML `ParseError` on a feed | The feed URL returned HTML (an error or login page). Print the body and fix `feeds` in the record |
| Nothing written, no error | Empty bodies are skipped: the text extractor found no article in the page. Inspect the HTML; the site may need its own adapter or the manual inbox |
| Most collected documents off topic | The source query is too broad (see "Tuning the arXiv search"). Do not commit; narrow the query and rerun |
| CI fails on "Generated files are up to date" | Run `python tools/build.py` and commit `catalog/` |
| Duplicate documents not written | Expected: a document is skipped when its text **or its source url** is already stored — `agent/urlnorm.py::url_key` ignores scheme, `www.`, a trailing slash, the fragment and an arXiv version suffix (decision 40). `python tools/build.py` fails if two indexed documents share a key |

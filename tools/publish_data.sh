#!/bin/bash
# tools/publish_data.sh — techlib data publish (docs/DEVELOPMENT.md §5a): build, embed incrementally, load og as postgres.
# The postgres password is read over SSH (deploy key, Tailscale) into a variable of this process only;
# it is never echoed, logged or written to disk. Postgres binds 100.125.84.102:5432 (Tailscale), no public port.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python
$PY tools/build.py | tail -1
$PY agent/library.py build 2>&1 | tail -2
$PY agent/embed.py --incremental 2>&1 | tail -2
PW=$(ssh leaseweb-vps "sed -n 's/^POSTGRES_PASSWORD=//p' /mnt/vault/secrets/postgres.env")
[ -n "$PW" ] || { echo "no password read"; exit 1; }
export DATABASE_URL="postgresql://postgres:$(printf %s "$PW" | $PY -c 'import sys,urllib.parse;print(urllib.parse.quote(sys.stdin.read(),safe=""))')@100.125.84.102:5432/techlib"
unset PW
$PY - <<'PYEOF'
import os, psycopg
with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as c:
    n = c.execute("SELECT count(pg_terminate_backend(pid)) FROM pg_stat_activity WHERE datname='techlib' "
                  "AND usename='og_mcp_read' AND state='idle in transaction'").fetchone()[0]
    print("idle og_mcp_read transactions terminated:", n)
PYEOF
$PY tools/load_postgres.py --embeddings sqlite 2>&1 | tail -4
$PY - <<'PYEOF'
import os, psycopg
with psycopg.connect(os.environ["DATABASE_URL"]) as c:
    print("spot check, 2026-12-11 unit fix - Bokor CPP unit (expect USD million):", c.execute("SELECT unit FROM og.technology_figure WHERE basis LIKE '%MMHE received $226.7m%'").fetchall())
    for t in ("og.node", "og.edge", "og.technology_figure", "library.account"):
        try: print(t, c.execute(f"SELECT count(*) FROM {t}").fetchone()[0])
        except Exception as e: print(t, "?", type(e).__name__); c.rollback()
    rows = c.execute("SELECT count(*) FROM pg_tables WHERE schemaname='og'").fetchone()[0]
    print("og tables", rows)
PYEOF
unset DATABASE_URL

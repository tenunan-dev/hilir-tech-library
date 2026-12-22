"""Apply verification findings from tools/verification/log.jsonl to catalog records.

    python tools/apply_verification.py <source-id> [<source-id> ...]
    python tools/apply_verification.py --all

Name the records you have just logged. Records edited after their last log entry would be
reverted by a full replay, so --all is only for rebuilding verification state on purpose;
review its `git diff` before committing.

Each log line: {"id", "checked_on", "evidence", "finding", and any record fields to change
(url, licence, reuse_level, access, notes)}. A line with "verified": false records a check
that could not confirm the terms; the record stays unverified but gets the finding in notes.
"""
import argparse
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
LOG = ROOT / "tools" / "verification" / "log.jsonl"
SOURCES = ROOT / "catalog" / "sources"
CHANGEABLE = ("url", "licence", "reuse_level", "access", "update_frequency", "automated_access", "permitted_use")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Apply logged licence checks to source records.")
    parser.add_argument("ids", nargs="*", help="source ids to update")
    parser.add_argument("--all", action="store_true", help="replay the whole log (reverts later record edits)")
    args = parser.parse_args(argv)
    if bool(args.ids) == args.all:
        parser.error("name the source ids to update, or pass --all on its own")
    entries = [json.loads(line) for line in LOG.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not args.all:
        missing = sorted(set(args.ids) - {entry["id"] for entry in entries})
        if missing:
            parser.error(f"no log entry for: {', '.join(missing)}")
        entries = [entry for entry in entries if entry["id"] in args.ids]
    for entry in entries:
        path = SOURCES / f"{entry['id']}.json"
        rec = json.loads(path.read_text(encoding="utf-8"))
        for field in CHANGEABLE:
            if field in entry:
                rec[field] = entry[field]
        rec["notes"] = f"{entry['finding']} Evidence: {entry['evidence']}"
        if entry.get("verified", True):
            rec["verification"] = "verified"
            rec["last_verified"] = entry["checked_on"]
        path.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"applied {len(entries)} log entries")


if __name__ == "__main__":
    main()

"""Licence-log replay: only the named records change; a full replay must be asked for."""
import json
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tools"))
import apply_verification  # noqa: E402


@pytest.fixture
def sources(tmp_path, monkeypatch):
    log = tmp_path / "log.jsonl"
    log.write_text("".join(json.dumps({
        "id": sid, "checked_on": "2026-01-01", "evidence": "https://example.org/terms",
        "finding": "Old finding.", "reuse_level": "full-text-restricted"}) + "\n" for sid in ("edited", "fresh")),
        encoding="utf-8")
    for sid in ("edited", "fresh"):
        (tmp_path / f"{sid}.json").write_text(json.dumps(
            {"id": sid, "reuse_level": "summary-only", "notes": "Edited later.", "verification": "unverified"}),
            encoding="utf-8")
    monkeypatch.setattr(apply_verification, "LOG", log)
    monkeypatch.setattr(apply_verification, "SOURCES", tmp_path)
    return tmp_path


def _read(folder, sid):
    return json.loads((folder / f"{sid}.json").read_text(encoding="utf-8"))


def test_named_record_is_applied_and_others_are_untouched(sources):
    before = (sources / "edited.json").read_bytes()
    apply_verification.main(["fresh"])
    fresh = _read(sources, "fresh")
    assert fresh["verification"] == "verified" and fresh["last_verified"] == "2026-01-01"
    assert fresh["reuse_level"] == "full-text-restricted"
    assert (sources / "edited.json").read_bytes() == before


def test_full_replay_needs_the_flag(sources):
    with pytest.raises(SystemExit):
        apply_verification.main([])
    assert _read(sources, "edited")["notes"] == "Edited later."
    apply_verification.main(["--all"])
    assert _read(sources, "edited")["verification"] == "verified"


def test_unknown_id_changes_nothing(sources):
    before = (sources / "fresh.json").read_bytes()
    with pytest.raises(SystemExit):
        apply_verification.main(["fresh", "no-such-source"])
    assert (sources / "fresh.json").read_bytes() == before

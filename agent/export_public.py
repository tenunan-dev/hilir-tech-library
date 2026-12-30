"""Copy the parts of the repo a hosted server needs, including every collected document.

    python agent/export_public.py <target-dir>

Used by the Dockerfile. Licence and reuse_level are recorded labels, not a serving gate;
a human decides what is published or redistributed outside the library.
"""
import pathlib
import shutil
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import library  # noqa: E402

KEEP = ("agent", "catalog", "schema", "taxonomy.yaml", "requirements-agent.txt", "vendor")


def export(target):
    target = pathlib.Path(target)
    for name in KEEP:
        src = library.ROOT / name
        (shutil.copytree if src.is_dir() else shutil.copy2)(src, target / name)
    kept = 0
    for path in sorted(library.CORPUS.glob("*/*.md")):
        if path.parent.name.startswith("_"):
            continue
        dest = target / path.relative_to(library.ROOT)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, dest)
        kept += 1
    return kept, 0


if __name__ == "__main__":
    kept, skipped = export(sys.argv[1])
    print(f"{kept} collected documents exported (all reuse levels)")

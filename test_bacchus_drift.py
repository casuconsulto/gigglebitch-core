"""drift check for the bacchus-nauer generated tables.

`gigglebitch/declaration.json` is the authored artifact — the one
place the dsl vocabulary is declared (bacchus-nauer spec §4/§5).
`gigglebitch/_bacchus_tables.py` is generated from it by the
bacchus-nauer go core and checked in; nobody edits it by hand.
the copy at `bacchus-nauer/declarations/gigglebitch.json` in the
bacchus-nauer repo is the fixture copy the kit's own conformance
corpus runs against — the two files must stay byte-identical, and
the hash check below is what enforces it from this side.

checks:
  - always: sha256(declaration.json)[:16] equals the
    DECLARATION_HASH stamped into the generated tables. this is
    the check that runs everywhere — consumers never need the go
    toolchain for the test suite to pass (spec §5).
  - when a bacchus binary is available (env BACCHUS_BIN, `bacchus`
    on PATH, or a sibling bacchus-nauer checkout with a go
    toolchain to build it from): regenerate into a temp dir and
    diff — tables.py must come out byte-identical to the checked-in
    _bacchus_tables.py. skipped, loudly, when no binary is found.

regeneration, when the declaration changes:

    bacchus generate gigglebitch/declaration.json <outdir>
    cp <outdir>/tables.py gigglebitch/_bacchus_tables.py

usage:  .venv/bin/python test_bacchus_drift.py
exit 0 on all pass, 1 on any failure.
"""

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

DECLARATION = HERE / "gigglebitch" / "declaration.json"
TABLES = HERE / "gigglebitch" / "_bacchus_tables.py"

failures = []


def check(name, ok, detail=""):
    print(f"{'pass' if ok else 'FAIL'}  {name}  {detail}")
    if not ok:
        failures.append(name)


def find_bacchus():
    """a bacchus binary, or None. env first, then PATH, then a
    sibling checkout built on the fly (needs go on PATH or the
    workspace go install). returns (path, tempdir-or-None)."""
    env = os.environ.get("BACCHUS_BIN")
    if env and Path(env).is_file():
        return env, None
    on_path = shutil.which("bacchus")
    if on_path:
        return on_path, None
    sibling = HERE.parent / "bacchus-nauer"
    if (sibling / "cmd" / "bacchus").is_dir():
        go = shutil.which("go")
        if go is None:
            for cand in sorted((Path.home() / "workspace" / "tools").glob(
                    "go*/bin/go")):
                go = str(cand)
        if go is not None:
            tmp = tempfile.mkdtemp(prefix="bacchus-drift-")
            binary = str(Path(tmp) / "bacchus")
            build = subprocess.run(
                [go, "build", "-o", binary, "./cmd/bacchus"],
                cwd=sibling, capture_output=True, text=True)
            if build.returncode == 0:
                return binary, tmp
            print(f"skip  sibling build failed: {build.stderr.strip()}")
            shutil.rmtree(tmp, ignore_errors=True)
    return None, None


def main():
    # read the stamp out of the generated file as text — importing
    # the package would drag the engine (numpy, PIL) into a check
    # that should run anywhere python does.
    import re
    m = re.search(r'^DECLARATION_HASH = "([0-9a-f]+)"',
                  TABLES.read_text(encoding="utf-8"), re.M)
    stamped = m.group(1) if m else None
    digest = hashlib.sha256(DECLARATION.read_bytes()).hexdigest()[:16]
    check("drift: declaration hash matches generated tables stamp",
          digest == stamped,
          f"declaration {digest} tables {stamped}")

    binary, tmp = find_bacchus()
    if binary is None:
        print("skip  regenerate-and-diff (no bacchus binary: set "
              "BACCHUS_BIN, put bacchus on PATH, or keep a sibling "
              "bacchus-nauer checkout next to this repo)")
    else:
        try:
            with tempfile.TemporaryDirectory(
                    prefix="bacchus-regen-") as outdir:
                gen = subprocess.run(
                    [binary, "generate", str(DECLARATION), outdir],
                    capture_output=True, text=True)
                check("drift: bacchus generate succeeds",
                      gen.returncode == 0,
                      (gen.stdout + gen.stderr).strip())
                if gen.returncode == 0:
                    regenerated = (Path(outdir) / "tables.py").read_bytes()
                    check("drift: regenerated tables.py is byte-identical "
                          "to checked-in _bacchus_tables.py",
                          regenerated == TABLES.read_bytes(),
                          "" if regenerated == TABLES.read_bytes()
                          else "regenerate and commit the result")
        finally:
            if tmp is not None:
                shutil.rmtree(tmp, ignore_errors=True)

    print()
    if failures:
        print(f"{len(failures)} FAILURES: {failures}")
        raise SystemExit(1)
    print("all checks passed")


if __name__ == "__main__":
    main()

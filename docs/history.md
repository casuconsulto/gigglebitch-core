# history / design notes

the previous readme, relocated verbatim during the newcomer readme pass.
it carries dated status, rationale, and operational detail that the
current readme summarizes or omits. treat dates and status lines as
historical, not current.

---

# gigglebitch engine

the python glitch engine, as an installable package: 29 effects,
20 blends, 4 detectors, 16 shipped ascii palettes, 77 shipped
presets (69 `.glitch` files + 8 builtins), and the dsl that ties
them together — one line = one layer, max 20 layers. twenty layers
of damage, stacked like a wedding cake at a demolition derby.

the api (gigglebitch repo) and the discord bot (gigglebitch-bot
repo) both consume this package; neither vendors it any more. one
engine, two mouths, no more copy-pasted organs.

## install

```bash
python3 -m venv .venv && .venv/bin/pip install -e .
```

or from the repo once it exists on github:

```bash
pip install "gigglebitch @ git+https://github.com/ozmos343/gigglebitch-core.git@v0.1.0"
```

## use

```python
from gigglebitch.dsl import compile_dsl
from PIL import Image

img = Image.open("tower.webp").convert("RGB")
pipeline = compile_dsl("layer scanline bands 12 blend screen 80%\n"
                        "layer ascii palette dense cell 10\n", 343)
pipeline.run(img).save("out.png")
```

determinism: the engine derives each step's rng from `hash()`, so
set `PYTHONHASHSEED=0` for byte-identical renders across restarts.
without it, the same incantation summons a slightly different demon
every run, which is fun until you are trying to prove a test.

## rust core + sidecar

the engine core is also implemented in rust
(`rust/gigglebitch-core/`, pyo3, design in
`specs/rust-engine-core-design.md`), and served as its own process
by the standalone renderer (`src/bin/gigglebitch-renderer.rs`,
`systemd/gigglebitch-renderer.service`). both are live via env
flags; python remains the default when neither flag is set — the
original engine keeps the throne until explicitly deposed:

- `GIGGLE_RUST_CORE=1` — renders go through the in-process rust
  extension (the rust core adds 8 glitché-parity effects —
  `grayscale`, `pixelate`, `rotate`, `mirror`, `lcd`, `polygon`,
  `noise`, `scan` — that raise a clean rust-only error on the
  python path, rather than pretending).
- `GIGGLE_RENDERER_URL=http://127.0.0.1:18081` — renders go through
  the sidecar first, falling back to the in-process extension and
  then the python engine on fast failures. three engines deep, and
  the fallbacks fall back gracefully.

the rust extension stays a separate maturin project
(distribution `gigglebitch-core`, module `gigglebitch_core`) — no
name collision with this python distribution (`gigglebitch`). two
packages, similar names, zero identity theft.

## layout

- `gigglebitch/` — the engine package
  - `dsl.py` — parser, compiler, serialiser; the registry
    (`primitives.json`) ships as package data
  - `core.py`, `blend.py`, `detectors.py` — pipeline, blends, detectors
  - `filters/` — `glitch.py`, `ascii.py`, `parity.py`
  - `presets.py` — the 8 builtin presets
  - `primitives.json` — the dsl registry (effects, blends, palettes,
    detectors, keywords, ranges), generated from `declaration.json`
    by bacchus-nauer (the consumer-shaped registry payload, spec
    §4.12; copy `registry.json` over it when regenerating), never
    hand-edited
  - `declaration.json` — the authored bacchus-nauer declaration: the
    one place the dsl vocabulary is declared as data (29 prims, 71
    slots, 2 value-grammar hooks). the copy at
    `bacchus-nauer/declarations/gigglebitch.json` in the bacchus-nauer
    repo is the fixture copy its conformance corpus runs against;
    the two files must stay byte-identical (hash
    `fcf7d562c3c6a128`), enforced from this side by
    `test_bacchus_drift.py`
  - `_bacchus_tables.py` — generated from `declaration.json` by the
    bacchus-nauer go core (`bacchus generate
    gigglebitch/declaration.json <outdir>`, copy `tables.py` over
    it); checked in with the declaration hash stamped in, never
    hand-edited. `dsl.py` reads its range/%/px tables from here
  - `shipped_presets/*.glitch` — the 69 shipped presets
  - `_rust.py` — the rust shim: flag, sidecar client, fallback chain
- `rust/gigglebitch-core/` — the rust core + standalone renderer
- `rust-core-samples/` — py-vs-rust render pairs + glyph samples
- `specs/` — design docs (dsl, subs + aliases, rust core, palettes)
- `legacy-js-engine/` — the retired js renderer, kept for reference,
  the way you keep a childhood photo: fondly, and never in production
- `assets/demo-tower.webp` — the demo image the tests render
- `capture_baseline.py` + `test_baseline.json` — the render baseline
  the tests prove byte-identical against

## test

```bash
.venv/bin/python test_blends.py    # blend batch + blend/fade words
.venv/bin/python test_effects.py   # blur / edges / invert
.venv/bin/python test_ascii_features.py  # ascii jitter + set-palette modes
.venv/bin/python test_subs.py    # subs + args
.venv/bin/python test_paren.py    # paren form + layer-optional
.venv/bin/python test_dsl_v2.py    # parser, converter, baseline proof
.venv/bin/python test_bacchus_drift.py  # declaration hash + generated tables drift
.venv/bin/python test_memory.py    # determinism, automata, simd dispatch
.venv/bin/python test_rust.py      # in-process rust core (needs the extension built)
.venv/bin/python test_sidecar.py   # standalone renderer (needs the release binary)
```

the api halves of the hybrid tests live in the gigglebitch repo as
`test_api_*.py`; the bot halves live in gigglebitch-bot/test_dsl.py.
the test suite is a family split across three houses, and it visits
on weekends.

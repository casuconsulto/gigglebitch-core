# gigglebitch-core

the gigglebitch glitch-image engine as an installable python
package: 29 effects, 20 blend modes, 4 detectors, 16 ascii
palettes, and 77 shipped presets, driven by a small dsl (domain
specific language) where one line is one layer and a render stacks
at most 20 layers. you feed it an image plus a few lines of dsl;
it hands back the damaged image.

it is a library, not a service. the gigglebitch api and discord bot
(in sibling repos) both consume this package rather than vendoring
their own copies of the engine.

## install

requires python ≥ 3.12. dependencies (Pillow, numpy, httpx) come
from `pyproject.toml`.

```bash
git clone https://github.com/casuconsulto/gigglebitch-core
cd gigglebitch-core
python3 -m venv .venv && .venv/bin/pip install -e .
```

or straight from github into another project:

```bash
pip install "gigglebitch @ git+https://github.com/casuconsulto/gigglebitch-core.git"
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

the second argument to `compile_dsl` is a seed. note on
determinism: the engine derives each step's randomness from
python's `hash()`, so set `PYTHONHASHSEED=0` if you need
byte-identical renders across process restarts.

## structure

- `gigglebitch/` — the engine package
  - `dsl.py` — dsl parser, compiler, serialiser
  - `core.py`, `blend.py`, `detectors.py` — pipeline, blends, detectors
  - `filters/` — effect implementations (`glitch.py`, `ascii.py`,
    `parity.py`)
  - `presets.py` — the 8 builtin presets; `shipped_presets/*.glitch`
    holds the other 69
  - `declaration.json` — the authored declaration of the whole dsl
    vocabulary (effects, blends, palettes, ranges) as data.
    `primitives.json` (the registry the parser validates against)
    and `_bacchus_tables.py` are generated from it by bacchus-nauer,
    a sibling code-generation tool — never hand-edit the generated
    files. `test_bacchus_drift.py` enforces that the declaration
    stays in sync with the copy in the bacchus-nauer repo.
  - `_rust.py` — shim for the optional rust engine (below)
- `rust/gigglebitch-core/` — the same engine core reimplemented in
  rust (pyo3 extension, plus a standalone renderer binary)
- `rust-core-samples/` — python-vs-rust render pairs for comparison
- `specs/` — design docs: dsl, rust core, palettes, substitutions
- `legacy-js-engine/` — the retired javascript renderer, kept for
  reference
- `assets/demo-tower.webp` — demo image the tests render
- `capture_baseline.py` + `test_baseline.json` — the render baseline
  the tests check byte-identical output against

## optional rust engine

python is the default. two environment flags route renders through
rust instead:

- `GIGGLE_RUST_CORE=1` — in-process rust extension (must be built
  from `rust/gigglebitch-core/` first; it is a separate maturin
  project, distribution `gigglebitch-core`, module
  `gigglebitch_core`). the rust core also provides 8 extra effects
  (`grayscale`, `pixelate`, `rotate`, `mirror`, `lcd`, `polygon`,
  `noise`, `scan`) that raise a clean error on the python path.
- `GIGGLE_RENDERER_URL=http://127.0.0.1:18081` — a standalone
  renderer process (systemd unit in `systemd/`), with fallback to
  the in-process extension, then to python, on fast failures.

## test

each test file is a standalone script; run the ones you need:

```bash
.venv/bin/python test_blends.py        # blend modes
.venv/bin/python test_effects.py       # blur / edges / invert
.venv/bin/python test_ascii_features.py
.venv/bin/python test_subs.py          # substitutions + args
.venv/bin/python test_paren.py         # paren form, optional 'layer'
.venv/bin/python test_dsl_v2.py        # parser, converter, baseline
.venv/bin/python test_bacchus_drift.py # generated-file drift guard
.venv/bin/python test_memory.py        # determinism, memory bounds
.venv/bin/python test_rust.py          # needs the rust extension built
.venv/bin/python test_sidecar.py       # needs the renderer binary
```

[docs/history.md](docs/history.md) holds the previous readme with
finer generated-file and registry detail.

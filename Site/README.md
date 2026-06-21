# LTL Library — Web Interface

An interactive web application for the [LTL Library](../LTL-Library/) Python package.
Built with FastAPI + Jinja2 + plain CSS/JS.

## What works now

| Feature | Works without Spot? |
|---------|---------------------|
| Parse formula | Yes |
| Fragment check | Yes |
| Satisfaction — **finite word** | Yes (pure Python) |
| Satisfaction — transfinite word | Yes (pure Python) |
| Satisfaction — omega word | **No** — requires Spot |
| Homomorphism (finite, omega, transfinite words) | Yes |
| Unique characterization (transfinite) | Yes |
| Unique characterization (schematic finite) | Yes |
| Unique characterization (finite / omega) | Returns status (no construction yet) |
| Challenge the Characterization (test a candidate against a constructed sample) | Yes (finite/omega/transfinite); schematic finite is `UNSUPPORTED` |

## Project structure

```
Site/
  app/
    main.py              # FastAPI app entry point
    routes/
      pages.py           # HTML page routes (/, /playground, /docs, …)
      api.py             # JSON API routes (/api/…)
    services/
      ltl_service.py     # ONLY file that imports from LTL-Library
    templates/           # Jinja2 HTML templates
    static/
      css/style.css
      js/playground.js
  tests/
    test_app.py
  requirements.txt
  Dockerfile
```

## Running locally

```bash
cd Site
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt  # installs LTL-Library in editable mode
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000

## Running tests

```bash
cd Site
source .venv/bin/activate
pytest tests/
```

All tests should pass (no Spot required).

## Running with Docker

The Dockerfile must be built from the **workspace root** (the directory containing
both `Site/` and `LTL-Library/`):

```bash
docker build -t ltl-site -f Site/Dockerfile .
docker run -p 8000:8000 ltl-site
```

Open http://localhost:8000.

## Spot — Linux-only C++ library

[Spot](https://spot.lrde.epita.fr/) is required **only** for omega-word satisfaction checking.
All other features work without it.

Without Spot, posting an omega word to `/api/satisfaction` returns:
```json
{
  "ok": false,
  "result": null,
  "warnings": [],
  "error": "Omega-word satisfaction requires Spot, a Linux-only C++ library..."
}
```

### Spot in Docker

The Dockerfile uses `debian:trixie-slim` (Debian 13, Python 3.13, libc6 ≥ 2.38) and installs
`spot` + `python3-spot` from the [LRE EPITA apt repository](https://spot.lre.epita.fr/install.html).
The venv is created with `--system-site-packages` so the apt-installed bindings are visible.
Spot installation is verified at build time: `python3 -c "import spot; print('spot works')"`.

> **Why trixie, not bookworm?** The current Spot packages require `python3 >= 3.13` and
> `libc6 >= 2.38`. Debian 12 "bookworm" ships Python 3.11 and libc6 2.36, which are both
> too old. Debian 13 "trixie" ships Python 3.13 and libc6 ≥ 2.38 and satisfies both constraints.

> **Note:** Do not install the unrelated PyPI package named `spot`.

### Installing Spot for local development (Linux only)

Add the EPITA repo and install:

```bash
sudo mkdir -p /etc/apt/keyrings
curl -fsSL https://www.lre.epita.fr/repo/debian.gpg \
    | sudo tee /etc/apt/keyrings/lre-epita.gpg > /dev/null
echo "deb [signed-by=/etc/apt/keyrings/lre-epita.gpg] http://www.lre.epita.fr/repo/debian/ stable/" \
    | sudo tee /etc/apt/sources.list.d/lre-epita.list
sudo apt-get update && sudo apt-get install -y spot python3-spot
```

Then recreate your venv with `--system-site-packages` so it can find `spot`:

```bash
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Spot is **not available on Windows or macOS** via pip.

## API endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | /api/parse-formula | Parse a formula string |
| POST | /api/satisfaction | Check formula ⊨ word |
| POST | /api/homomorphism | Check u ≤_hom v (finite, omega, or transfinite words) |
| POST | /api/fragment | Check formula ∈ fragment |
| POST | /api/unique-characterization | Construct teaching set |
| POST | /api/check-sample-fit | Check whether a candidate formula fits an already-constructed sample |

All endpoints return:
```json
{ "ok": true,  "result": { ... }, "warnings": [], "error": null }
{ "ok": false, "result": null,    "warnings": [], "error": "clear message" }
```

## Troubleshooting

**`ImportError: No module named 'ltl'`**  
Run `pip install -e ../LTL-Library` from the `Site/` directory.

**Satisfaction returns "Omega-word satisfaction requires Spot"**  
Use a finite word (e.g. `{}{p}`) or a transfinite word (e.g. `{}^omega{p}`)
instead of a pure omega word (e.g. `({p})^omega`).

**`SyntaxError` on a formula/word**  
Check the Docs page (`/docs`) for supported syntax.

**Unique characterization returns `UNSUPPORTED`**  
The formula uses operators outside the constructive fragment
`{F, FS, AND, OR, TOP, BOTTOM}`. Currently only this fragment has a constructive
transfinite algorithm.

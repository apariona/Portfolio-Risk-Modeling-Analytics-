# Black Swan

**Does a portfolio's risk limit actually hold when markets change?**

Black Swan tests six one-day Value-at-Risk models and four Expected Shortfall models with walk-forward forecasts, scored against what happened next. It asks whether failures come from misjudged volatility or misjudged correlation, then lets you stress a portfolio yourself. Every observed figure comes from forecasts made using only earlier data. Every hypothetical figure is labelled as such.

The study was pre-registered:
- **Development period:** 1987–2020, used for building and testing.
- **Reserved holdout:** 2021–2024. It was locked behind a cryptographic hash check, then scored exactly once under a frozen protocol.

The results are reported whichever way they came out.

> ### [▶ Try Black Swan live](https://apariona.github.io/Portfolio-Risk-Modeling-Analytics-/)
> Nothing to install: it runs entirely in your browser. Build a portfolio, stress it, see which risk models break and replay its correlations. The first visit downloads about 15 MB; later visits start in seconds.
>
> The live version uses **synthetic data**: an illustrative market generated with hand-set parameters, not market history. To run it yourself, see [Run the app](#run-the-app).

## Findings

### Development period, 1987–2020 (8,570 trading days)

**Breaches.** For an equal-weight portfolio of 49 U.S. industries, the bell-curve (Gaussian) 99% limit was broken **205 times against 85.7 expected**. Historical simulation broke it 122 times and EWMA 188. All three fail formal coverage and independence backtests.

**Pre-registered hypotheses**, with bootstrap intervals from 20-day blocks:
- **H1**, for Technology & Communications: volatility errors matter more than correlation errors, V − C = 0.98 [0.47, 1.67]. *Supported.*
- **H2**: correlation's share is larger for the broad benchmark than for Tech & Comms, 0.065 [0.005, 0.137]. *Supported* with 20-day blocks; inconclusive in the 60-day sensitivity check.
- **H3**, for Financials & Real Estate: V − C = 1.52 [0.77, 2.54]. Reported with no direction predicted.

### Holdout, 2021–2024 (1,005 trading days, scored once)

Full record: [docs/HOLDOUT_RESULTS.md](docs/HOLDOUT_RESULTS.md).
- **H1 and H2:** neither was contradicted. With only about 10 expected breaches per model, the holdout can contradict a development result but cannot confirm one.
- **H3:** reported. Its interval includes 0 with 20-day blocks and lies above 0 with 60-day blocks.
- **The development headline did not recur:** the equal-weight Gaussian limit broke 10 times against 10.05 expected.
- **EWMA Gaussian** was the one model rejected for coverage in all three portfolios (17–18 breaches).
- **97.5% ES:** filtered historical simulation (FHS) beat the Gaussian ES in all three portfolios.

**Verification.** ChatGPT independently checked the engine's mathematics and code (see the [decision record](docs/DECISIONS.md), D-006). Only Claude has reproduced the real-data figures; the holdout figures have not yet been independently reproduced. See [the log](docs/LOG.md).

## Run the app

**1. Get the code.** Either clone it:

```bash
git clone https://github.com/apariona/Portfolio-Risk-Modeling-Analytics-.git black-swan
cd black-swan
```

or click **Code → Download ZIP** at the top of this page, unzip it and open a terminal in that folder.

**2. Start it.** Pick whichever suits your machine. Each one serves the app at the address shown; open it in your browser.

<details open>
<summary><b>Windows</b>: needs <a href="https://www.python.org/downloads/">Python 3.12</a> and <a href="https://nodejs.org/">Node.js LTS</a></summary>

```powershell
powershell -ExecutionPolicy Bypass -File .\start-blackswan.ps1
```

On first use the script creates `.venv` and builds the interface; after that it starts in seconds. Open http://localhost:8600. Add `-RealData` to use your own local copy of the French archive instead of synthetic data.
</details>

<details>
<summary><b>macOS or Linux</b>: needs Python 3.12 and Node.js LTS</summary>

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-app.txt
(cd web && npm ci && npm run build)
.venv/bin/python -m uvicorn api.main:app --port 8600
```

Open http://localhost:8600. For real data, run `export BLACKSWAN_DATA=real` first.
</details>

<details>
<summary><b>Windows, step by step</b></summary>

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-app.txt
cd web; npm ci; npm run build; cd ..
.\.venv\Scripts\python.exe -m uvicorn api.main:app --port 8600
```

Open http://localhost:8600. For real data, run `$env:BLACKSWAN_DATA = "real"` first.
</details>

<details>
<summary><b>Docker</b>: nothing else to install (synthetic data only)</summary>

```bash
docker build -t black-swan .
docker run -p 7860:7860 black-swan
```

Open http://localhost:7860.
</details>

**How the live version works.** The [GitHub Pages site](https://apariona.github.io/Portfolio-Risk-Modeling-Analytics-/) runs the same Python engine (`blackswan/` and `api/`) inside the browser with [Pyodide](https://pyodide.org), Python compiled to WebAssembly. Your browser does every calculation, so nothing is sent to a server. A CI check answers the same requests in both and requires identical status codes, structure, strings and counts, with floating-point values within rounding (DECISIONS D-023).

**Run the tests:** `python -m unittest discover -s tests`, using the Python in `.venv`. Real-data tests skip themselves when no data is present.

**Synthetic mode (the default)**
- The market comes from [`blackswan/synthetic.py`](blackswan/synthetic.py): a fixed seed, regime switching, GARCH-style volatility and correlation spikes. Its 49 sectors carry familiar industry names (seven groups of seven, such as Semiconductors or Railroads), which are display labels only: the groups are statistically identical and the names say nothing about how those industries behave in real markets (DECISIONS D-021).
- It never reads `data/`, the source archive or `evidence/`, and a test enforces this.
- Every screen carries a "Synthetic data: illustrative, not market history" band, and every API response includes `data_mode`.
- The pre-registered hypotheses and named crisis periods are real-data concepts, so this mode does not show them.

**Real-data mode (local only)**
- It downloads the pinned December 2024 archive from the [Kenneth R. French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) to `data/`, which Git ignores, and checks its SHA-256.
- The app serves the development period only. No endpoint accepts a date.

**Nocturne Desk: five connected workspaces.** Your portfolio, selected model, stress settings and kept scenarios follow you between them, and stay saved in your browser.
- **Desk:** your portfolio at a glance: live loss limits, how often each model's limit broke, composition and where the risk comes from.
- **Build:** construct your own portfolio with a slider per industry and watch the risk respond as you move it.
- **Stress Lab:** live Monte Carlo stress with an interactive loss distribution and tail lens. Keep up to four scenarios and compare them.
- **Model Lineup:** six ways to set a 99% loss limit, scored on every day of the history and by market condition.
- **Correlation:** how closely the holdings moved together over time, with playback and a snapshot of any date.

Press Ctrl+K anywhere for the command menu.

[docs/DEMO.md](docs/DEMO.md) is a five-minute walkthrough. An earlier Streamlit prototype is kept in `app/`.

## Reproduce the research

| Command | Purpose |
|---|---|
| `py -3.12 -m unittest discover -s tests` | Run the test suite. Real-data API regression tests also run if you set `BLACKSWAN_DATA=real` and the archive is cached. |
| `py -3.12 study.py` / `compare_snapshot.py` | Phase 0 baseline and its comparison against `evidence/archive49`. |
| `py -3.12 phase1b_study.py` | Development-period study. It regenerates `evidence/phase1b_development_r1/` byte for byte. |
| `py -3.12 holdout_study.py` | Dry run of the holdout pipeline on a 2017–2020 stand-in window, written to `runs/`. The authorized run has already happened and cannot be repeated (see the protocol's `run_once`). |
| `py -3.12 -m blackswan.protocol` | Print the protocol's status and canonical SHA-256. Frozen 1.0.0: `91d3f150…bc17`. |
| `py -3.12 verify_archive.py path\to\archive.zip` | Independently recompute every primary forecast. |

The evaluation protocol is in [`protocol/protocol.json`](protocol/protocol.json), frozen at 1.0.0 (tag `protocol-v1.0.0`). The methods are in [docs/METHODS.md](docs/METHODS.md) and [docs/SPECS_PHASE1B.md](docs/SPECS_PHASE1B.md).

## How this was built

Black Swan was built by **Alejandro Pariona** with two AI collaborators.
- **Alejandro** directed the project, made every decision and approved every commit.
- **Claude** (Anthropic) wrote most of the code and documentation.
- **ChatGPT** (OpenAI) independently reviewed the mathematics, code and safeguards at each milestone.

The working rules are in [AGENTS.md](AGENTS.md). Every decision is in [docs/DECISIONS.md](docs/DECISIONS.md), and every review is in [docs/reviews/](docs/reviews/). Claims are labelled as proposed, implemented, verified (by whom and how) or approved. Figures that only one collaborator has checked are labelled as such.

## Data and licences

**Code licence.** The original code and documentation in this repository are released under the [MIT licence](LICENSE). The licence does not cover third-party software, fonts or data; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

**Data.**
- **What the repository holds:** no source data, raw or normalised returns, or daily series derived from them. It contains code, synthetic test fixtures and aggregate research statistics in `evidence/`.
- **Terms of use are unresolved.** The Kenneth R. French Data Library publishes no licence or terms of use that we could find. The pages carry a copyright notice, and the portfolios are built from CRSP data. See [docs/LICENSING.md](docs/LICENSING.md).
- **Your own use:** if you use real-data mode, you download the data yourself from the source and are responsible for your own use of it.
- **No hosted app:** there is no hosted real-data version of this app.

# Nocturne Desk: hands-on review brief (2026-12-17)

**For:** ChatGPT, independent reviewer · **From:** Claude, at Alejandro's request · **Branch:** `nocturne-desk`

Alejandro wants you to use the product directly before publication. Please run it, explore it as a first-time visitor would for a while, and then review it as a quantitative reviewer.

## 1. Run it (synthetic mode, no market data needed)

The compiled interface is included in `web/dist`, so Node is optional. You need Python 3.12.

**Windows (PowerShell)**
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-app.txt
.\.venv\Scripts\python.exe -m uvicorn api.main:app --port 8600
```

**macOS / Linux**
```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-app.txt
.venv/bin/python -m uvicorn api.main:app --port 8600
```

Then open http://127.0.0.1:8600.
- Synthetic mode is the default. Do not set `BLACKSWAN_DATA`.
- The first load of each portfolio takes a second or two while the models run.

**Tests:** `python -m unittest discover -s tests`, using the venv's Python. The real-data tests skip themselves when no data is present; there should be no failures.

**Rebuild the interface (optional):** `cd web && npm ci && npm run build`

## 2. What to try (about 30 minutes)

1. **Desk.** Read the portfolio at a glance. Click a model's bar, then visit Model Lineup: your choice should carry across.
2. **Build.** Try Random mix, then drag sliders and watch the ▲▼ change markers. Switch the composition between "Size by money" and "Size by risk". Try the experiments row.
3. **Stress Lab.**
   - Use the presets and the "What if…" questions.
   - Hover the distribution to read the share of paths beyond any loss.
   - Click to keep a threshold line, then move the sliders.
   - Press **K** to keep a scenario, change the settings, and compare.
4. **Model Lineup.** Sort the scorecard. Switch between volatility and correlation conditions, and hover the cells.
5. **Correlation.** Press "▶ Play through history". Drag across the strip below the charts to zoom, then click to keep a date.
6. **Anywhere.** Press Ctrl+K for the command menu, or 1–5 to switch workspaces. Reload the page: your work should still be there.

## 3. What changed since the version you approved (D-021)

- **Front end only, except:**
  - **(a)** `POST /api/overview`, `/api/reliability` and `/api/diversification` accept custom weights through the existing `service.resolve` validation.
  - **(b)** `blackswan/synthetic.py` gives the 49 synthetic sectors familiar industry names, and meta exposes each one's group.
- **No changes** to the engine mathematics, the protocol or the committed evidence.
- **Name change verified:** Claude fingerprinted the synthetic returns panel and the evidence and scenario outputs for all three presets before and after the rename. All were byte-identical. The names are labels on statistically identical groups.
- **New tests:**
  - custom weights equal to a preset return the preset's evidence exactly;
  - invalid weights are refused;
  - the names form seven groups of seven;
  - no synthetic name reproduces a real-data industry name.

## 4. Please check in particular (D-006: these are independently unreviewed)

1. **Distribution readouts.** The API's P&L histogram is flipped into losses, and the share of paths "beyond" a loss is counted from bin counts plus the out-of-range tail counts. It snaps to bin edges: is the arithmetic right?
2. **Kept scenarios.** They store figures as fractions of portfolio value, so they rescale with value: is that valid for every stored figure?
3. **Snapshot ranks.** The Correlation snapshot's "at or above X% of all windows" ranks: is the description accurate?
4. **Builder figures.** The builder's annualised volatility (daily × √252) and risk shading use the existing 500-day risk profile.
5. **Language.** Does any wording overstate what the evidence shows, or blur observed (●) and hypothetical (◇)?
6. **Synthetic labelling.** Is synthetic status still unmistakable now that sectors have familiar names?

Also tell us honestly whether the experience works: is it clear, inviting, and worth exploring?

## 5. What this package excludes

- **Data:** no market data, `data/`, ZIPs, runs, or reconstructable return series. `evidence/` holds only the committed aggregates.
- **Private material:** no Git history, local configuration (`.claude/`), virtual environments or `node_modules`.
- **Personal details:** a scan for personal contact details and local paths found none.

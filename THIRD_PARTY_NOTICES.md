# Third-party notices

**Scope of the MIT licence.** The MIT licence in [LICENSE](LICENSE) covers only the original code and documentation in this repository. It does not cover the software, fonts or data listed below, each of which keeps its own licence or terms.

**What this repository contains.** None of the items below is vendored here. The Python and npm packages are installed from their registries by `pip` and `npm`. A local build of the interface (`web/dist`, not committed) bundles React and the three fonts; anyone redistributing such a build must include the notices for those packages.

## Fonts (SIL Open Font License 1.1)
| Font | Package | Licence |
|---|---|---|
| Instrument Serif | `@fontsource/instrument-serif` | OFL-1.1 |
| Geist | `@fontsource/geist` | OFL-1.1 |
| Geist Mono | `@fontsource/geist-mono` | OFL-1.1 |

The OFL text is distributed with each package and is available at https://openfontlicense.org.

## JavaScript packages
| Package | Licence |
|---|---|
| react, react-dom | MIT |
| vite, @vitejs/plugin-react | MIT |
| typescript | Apache-2.0 |

## Python packages
| Package | Licence |
|---|---|
| numpy, pandas | BSD-3-Clause |
| fastapi, plotly | MIT |
| uvicorn, httpx | BSD-3-Clause |
| streamlit | Apache-2.0 |

Pinned versions are in `requirements.txt`, `requirements-app.txt` and `web/package-lock.json`. The licences listed were checked from the installed package metadata on 2026-12-17.

## Data
**Source data.** Kenneth R. French Data Library, 49 Industry Portfolios, daily, December 2024 archive. It is not included in this repository, and real-data mode downloads it to the user's own machine. No licence or terms of use could be found for it. The pages carry a copyright notice in the name of Kenneth R. French, and the portfolios are built from CRSP data. The question is open; see [docs/LICENSING.md](docs/LICENSING.md).

**What this repository publishes.** Only aggregate statistics derived from the data, in `evidence/`.

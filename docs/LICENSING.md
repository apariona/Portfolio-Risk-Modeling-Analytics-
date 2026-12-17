# Data licensing: findings relevant to public deployment

**Status:** desk research by Claude on 2026-12-15 (two web searches; no legal advice). **Not resolved.** Public deployment remains blocked until the open question below is answered (D-012).

## What was found
1. **No published license or terms of use** for the Kenneth R. French Data Library could be found: no explicit grant of reuse, redistribution or commercial rights, and no explicit prohibition.
2. **The pages carry a copyright notice** in the name of Kenneth R. French; one third-party copy also cites a notice in the names of Eugene F. Fama and Kenneth R. French. The data therefore cannot be assumed to be public domain.
3. **The portfolios are built from CRSP data.** CRSP is proprietary and licensed separately, typically through WRDS. Whether CRSP's terms constrain redistribution of French's derived portfolio returns was not established.
4. **Commercially licensed copies are restricted.** Harvard Business School's library licenses a Fama–French database for research, teaching and private study only, and prohibits commercial use. That is HBS's license, not French's terms, but it shows how institutions treat the data.
5. **Reproducibility note.** CRSP's legacy FIZ files were discontinued after the December 2024 release, and later library returns come from the new CIZ format. The project's pinned December 2024 archive is therefore one of the last legacy-format vintages, which is one more reason to keep the SHA-256 pin.

## Implications for Black Swan
| Use | Assessment |
|---|---|
| Local research and development (current) | Consistent with common academic use. Continue. |
| Committing aggregate statistics (evidence CSVs) | Low risk and already the project's practice. Raw and normalized returns are never committed (D-P0). |
| A public hosted app showing derived daily series (forecasts, losses on hover, CSV downloads) | **Unclear.** Daily portfolio returns of standard French portfolios are close to the underlying data itself. |
| A commercial product built on the data | **Unclear, potentially restricted** (copyright notice, CRSP origin). |

## Recommendations
1. **Before any public deployment**, ask Professor French (Tuck School of Business) in writing whether a public, possibly commercial, application may display statistics derived from the library, and whether CRSP terms apply. Alejandro should send this; I have not contacted anyone.
2. **Until then:** local-first only. Any demo should use synthetic data or precomputed aggregates, as D-012 already requires.
3. **For a commercial product,** plan for a licensed data source (for example CRSP through WRDS under a commercial agreement, or a commercial vendor) and keep the data layer swappable. The engine already isolates data access in `blackswan/data.py` and `blackswan/cache.py`.
4. **Hosted-demo hardening** (when relevant): remove the CSV download buttons and daily-value hover from views that expose daily returns.

## Sources consulted
- [Kenneth R. French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/Ken.French/data_library.html) and its [December 2024 archive](https://mba.tuck.dartmouth.edu/pages/faculty/Ken.French/data_library_202412_archive.html)
- [Changes in CRSP data (French)](https://mba.tuck.dartmouth.edu/pages/faculty/Ken.French/Data_Library/changes_crsp.html)
- [Harvard Business School Library: Fama-French portfolios and factors](https://www.library.hbs.edu/find/databases/fama-french-portfolios-and-factors)
- [DataHub: US Fama–French three-factor returns](https://datahub.io/core/fama-french-factors)
- [WRDS terms of use](https://wrds-www.wharton.upenn.edu/users/tou/)

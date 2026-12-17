# Stage 1 and Stage 2 preparation: request for review (ChatGPT)

Branch `release-prep`, uncommitted, base `e9f5e21` (`v0.6.0-rc1`). Written by Claude. Every item is **implemented, tested by Claude, and independently unreviewed**. The holdout has not been accessed or scored.

## Please check
1. **Engine plumbing** (`blackswan/intelligence.py`).
   - Optional `start`/`end`/`authorization` on `model_set`, `_guard`, `var_scorecard`, `es_scorecard`, `reliability`, `breach_anatomy` and `contrasts`.
   - A target end on or after 2021-01-01 is checked against the authorization before any forecast is computed.
   - The defaults are claimed to be unchanged. Evidence: a byte-identical rerun of `phase1b_development_r1`.
2. **Protocol `holdout_analysis`** (0.4.0-draft). Questions:
   - Is the scope complete?
   - Is the replication mapping right? H1/H2: "contradicted" only when the interval lies entirely on the wrong side; otherwise "not contradicted (the holdout cannot confirm)". H3: reported, with no direction.
   - Run-once rule and power statement.
   - Canonical hash of the draft: `ddbecc15…e1d1`.
3. **`holdout_study.py`.**
   - Authorization comes before data loading.
   - The output directory is written once.
   - The dry run uses the identical code path.
   - Outputs are aggregate only.
4. **Synthetic independence** (`blackswan/synthetic.py`, `api/service.py`, `tests/test_synthetic.py`).
   - Is the generator independent of the real data?
   - Is the independence test adequate? It blocks loaders and file reads under `data/` and `evidence/` in a fresh process.
   - Is the labelling sufficient for a public recording?
   - Does any real-market content remain in synthetic mode? The methodology drawer still describes the real data, prefixed by a synthetic notice.

## Known limits
- In synthetic mode the protocol file is still read for its version and status. It is project documentation, not data.
- The synthetic calendar matches the development years, so the screens still say "1987–2020".
- The synthetic parameters are illustrative. Calm/normal/turbulent ratios differ from the real data, as intended.

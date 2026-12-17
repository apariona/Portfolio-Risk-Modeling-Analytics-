# Shared instructions for AI collaborators (ChatGPT, Claude and any other agent)

Black Swan is a collaboration between Alejandro Pariona, ChatGPT and Claude.
- Alejandro holds final authority over scope, spending, publication and approvals.
- The two AIs are peers. Settle disagreements with mathematics, evidence and engineering reasoning, not deference.
- This repository is the single source of truth. Neither AI can see the other's conversations, so anything that matters must be written here.

## Read first
0. `docs/STATUS.md`: one-page current state, open decisions and the review queue. Start here.
1. `README.md`: purpose and how to reproduce.
2. `docs/DECISIONS.md`: what has been decided, and its status.
3. `docs/TRACKER.md`: current priorities.
4. `docs/LOG.md`: the most recent entries.
5. `docs/METHODS.md` and `docs/ARCHITECTURE.md`: method and code map.
6. `docs/SPECS_PHASE1B.md` and `docs/SPECS_M4_MONTE_CARLO.md`: approved specifications, now implemented (see D-014, D-015).

## Hard rules
- **The 2021–2024 holdout is reserved.** Do not score it, plot it, summarise it or tune against it. The code lock (`blackswan/holdout.py`) prevents accidents. It is not permission to bypass the rule by other means.
- **Never modify frozen evidence** in `evidence/archive49/`, `evidence/current49/` or `evidence/current12/`. New results go in new, clearly labelled directories.
- **Never commit or redistribute source data:** raw or normalized returns, ZIPs, or reconstructable daily series. Only aggregate outputs may be committed. See the data-rights section of METHODS.md.
- **The methodology changes only through an approved entry in DECISIONS.md.** Any change to models, windows, confidence levels, portfolios, scoring or periods also requires an update to `protocol/protocol.json`.
- **No new dependencies** without a justification recorded in DECISIONS.md. **No paid services.**
- **No commit, push, merge or publication without Alejandro's approval.**
- **Never fabricate results, citations or verification.** Mark each claim as one of: *proposed*, *implemented*, *verified (by whom, how)* or *approved*.

## Environment and verification
- Windows, Python 3.12, with `numpy==2.3.5` and `pandas==2.2.3`.
- Always run `py -3.12 ...` explicitly; the system default Python is 3.15.

| Check | Command |
|---|---|
| Unit tests | `py -3.12 -m unittest discover -s tests -v` |
| Baseline regression | `py -3.12 study.py` (or with `--input <zip>`), then `py -3.12 compare_snapshot.py` |
| Scalar cross-check | `py -3.12 verify_archive.py <zip>` |
| Protocol hash | `py -3.12 -m blackswan.protocol` |

Reference exception totals for the equal-weight baseline: **205 / 122 / 188**. These must never change.

## Working conventions
- Keep changes small and coherent. Before proposing a commit, report what changed, why, how it was verified and what remains open.
- **Every milestone appends a dated entry to `docs/LOG.md`** that names the collaborator who did the work. Update TRACKER and DECISIONS as needed. Attribute work only to whoever actually performed it.
- New statistical code needs tests against hand calculations or an independent formulation, and explicit handling of edge cases.
- Prefer extending existing modules and documents over creating parallel ones.
- Write for Alejandro as well as for reviewers. He must be able to explain and defend every result.

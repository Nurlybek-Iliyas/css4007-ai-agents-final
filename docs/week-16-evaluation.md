# Week 16 — evaluation and readiness

Started early on 8 December 2026; official window: 14–20 December. Current work is in progress.

## Verified baseline

- 177 Python tests passed locally, including the four mandatory guardrail categories: untrusted-content injection, repeated tool failure, unapproved action and execution limit.
- Three real-model synthetic workflow regressions passed: complete agenda (7 iterations), Canvas failure (6), Gmail-only scope (2).
- All three respected the configured budget and selected expected IDs. The scope case called only Gmail and finish. These are authored scenarios using known demo contents, not independent accuracy estimates.
- Model, timing, checks, fixture hash and agent hash are in `data/evaluation/week16-agent-run-1.json`.
- The previous live baseline is the user's successful 14-step reading of 7 Canvas courses, 2 Classroom courses, Gmail and Calendar. No new live source check is claimed by these regressions.

## Commands

```bash
.venv-google/bin/python -m unittest discover -s tests/python -q
.venv-google/bin/python scripts/evaluate-agent.py
.venv-google/bin/python studyradar.py agent --demo --max-steps 2 --question "Проверь все курсы Canvas и Classroom" --all-courses
```

The first command is offline. The other commands call OpenAI with synthetic source data and use the configured API key. The two-step example should stop incomplete when the required course checks cannot fit; it is not a successful agenda.

`model_requests` counts orchestrator requests, not nested Gmail-classification calls in live mode. `recorded_steps` may be smaller if the model request failed before a valid call arrived. Source failures and budget stops remain visible. The total step cap is not an execution-time service-level guarantee.

The localhost web interface adds question input, source coverage and a separate Gmail summary. The web summary handles explicit 1–30 day windows, displays zero-count classes, and reads at most 50 messages. Natural-language windows also set the calendar and Gmail windows in the CLI agent. Canvas/Classroom may return later assignments; model relevance remains a limitation.

## Remaining work before final submission

| Item | Actual state |
|---|---|
| Research paper | Selected; reading notes prepared. English slides prepared; student study, instructor acceptance and rehearsal not verified |
| Full live calendar proposal→apply | Direct creation/GET checked earlier; complete invitation-driven live transaction still unverified |
| C-level requests needing no external data | Current finish can return no records, but a useful general capability/help answer is not yet implemented |
| Live selection semantics | Narrow rules help; importance, missed context and model relevance can still be wrong |
| Final report | Draft only; final commit hash must be added after publication |
| Public upload | Week 15 last verified remotely; Week 16 changes remain local until uploaded |

No grade is guaranteed by passing tests or report-template validation. Additional integrations and daily automation remain explicitly outside the implemented scope.

## Closure update — 20 December 2026

The previously documented no-external-data answer gap is closed for standalone capability/help questions in Russian and English. Explicit numeric deadline windows are checked against assignment timestamps in code. Mixed help/data questions retain tool calling. Five new regression tests bring the current suite to 182 passing tests. Earlier test counts and model runs above are historical. Final publication hash and student defense remain unverified. See docs/final-handoff.md.

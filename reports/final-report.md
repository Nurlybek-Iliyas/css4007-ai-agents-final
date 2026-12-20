# Final Report — StudyRadar

Updated 20 December 2026. Submission candidate; final publication and oral defense are student actions.

## Fork URL and Final Commit Hash

Fork: https://github.com/Nurlybek-Iliyas/css4007-ai-agents-final
Last verified published milestone: 775f7a6 (Week 15). Final submission hash: pending publication and verification. Do not treat the milestone hash as the final hash.

## Demonstrated Level and Functionality

Target: A, subject to instructor assessment and remaining requirements. StudyRadar provides model-selected reading of Canvas, Classroom, Gmail and primary Calendar, source-linked records, three mail importance levels, relationship hints and a separate confirmed calendar-create workflow. It runs as a local CLI and a localhost-only web interface. Telegram, Teams, scheduled monitoring, event updates/deletion and persistent agent resume are absent.

## Setup and Execution

Follow README and docs/week-14-setup.md. Use Python environment .venv-google, local .env and private Google OAuth files. No credentials belong in the repository. Offline tests: `.venv-google/bin/python -m unittest discover -s tests/python -q`. Synthetic model demo: `studyradar.py agent --demo --all-courses --view attention --question "Что требует внимания? Проверь все источники."`.

## Architecture and Decisions

See docs/architecture.md for implemented modules and docs/history/architecture-proposal.md for the original design. Model-selected calls use bounded schemas and runtime validation; finish selects known IDs. State is in memory during a run. Canvas snapshots are separately persisted in SQLite. Gmail interpretation is based only on metadata/snippets. Matching never automatically merges work or replaces dates.

## Evaluation Results and Limitations

Current baseline: 182 passing Python tests, rerun on 20 December 2026. A local read-only web interface and bounded three-level Gmail summary are available; the latter reports incomplete coverage above 50 messages. Initial new 12-mail evaluation: 11/12 priorities and 10/12 all-labelled-field matches. Targeted fixes yielded 12/12 on the same fixture, explicitly regression evidence. Three synthetic real-model workflow checks passed (7/6/2 iterations). See docs/week-15-evaluation.md and docs/week-16-evaluation.md. None establishes production accuracy. Current-model performance may vary across runs.

## Tool Selection Evidence (C/A)

Six external read functions plus internal finish; model chooses order based on observations. User-supplied live evidence includes a 14-step successful run over 7 Canvas courses, 2 Classroom courses, Gmail and Calendar. Public workflow traces are synthetic and contain no private mail. Standalone Russian/English capability questions now receive a model answer with no source tools exposed and no account reads. Mixed requests still use the source workflow.

## State, Multi-step Trace, and Guardrails (A)

State includes discovered courses, observations, call signatures, records and coverage. Trace records selected functions, validated arguments, outcomes and errors; JSON adds goal, model, budget, counters, elapsed time and stop reason. Four mandatory guardrail categories are tested. Direct source content cannot grant tool permissions. Calendar writes require a separate confirmed proposal and verification; the general agent has no write tool. Hidden reasoning is not logged.

## Research Paper and Presentation (A)

Selected paper: From Evidence to Action: How Tool-Using Agents Fail, arXiv:2610.07753, original release 6 October 2026. See reports/paper-selection.md and docs/paper-defense-notes.md. Selection was prepared late on 7 December. English slides using the Narxoz template are prepared; instructor acceptance, student study, rehearsal and completed presentation are not yet verified. StudyRadar does not reproduce the paper's benchmark.

## AI Assistance Disclosure

Codex assisted with planning, implementation, tests, debugging, synthetic evaluations, documentation and paper-source research. Ilias Nurlybek performed authorizations and live runs, supplied feedback and uploaded milestones. The student remains responsible for reviewing, understanding and defending the work. The student must review this report and record the published submission commit before defense.

## Final closure, 20 December 2026

Added capability answers without external reads, strict date filtering for explicit 1–30 day deadline questions, five regression tests, Russian/English interface selection and graceful browser disconnect handling. Undated/out-of-window assignments are excluded from dated answers with a disclosed count; original observations remain in CLI JSON. Existing privacy/consent rules remain in place. New changes were tested offline; historical model evaluation files are preserved as historical evidence, not presented as new runs.

Unverified before student submission: final GitHub commit and development history, fresh live end-to-end run of this release, full invitation-driven Calendar transaction, instructor acceptance of late paper selection, oral project/paper defense. Telegram, Teams and scheduling are outside delivered scope.

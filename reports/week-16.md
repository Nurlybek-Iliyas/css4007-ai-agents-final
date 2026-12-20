# Semester Week 16 Progress Report

Reporting window: 14–20 December 2026. Work started early on 8 December; in progress, not a claim that the calendar week is finished.
Student: Ilias Nurlybek.

## Completed Work

Added a three-scenario agent workflow evaluator using the configured real model and synthetic sources. It checks observed tool success, coverage, selected IDs, allowed source scope, goal preservation and execution budget. Added goal/model/budget/request-count/elapsed-time fields to JSON results and exposed `--max-steps` (1–16) in the CLI.

Replaced the outdated architecture status with implemented behavior, preserving the original proposal under docs/history. Prepared an evaluation/readiness document and a draft final report with unresolved requirements explicitly marked.

Added a localhost-only web interface with a read-only agent view, source coverage, and a separate three-level Gmail summary. Explicit 1–30 day periods in user questions now set the Gmail and upcoming calendar windows. The mail summary analyzes up to 50 messages and reports truncation rather than claiming full coverage. Prepared an English Narxoz-template presentation; student review and rehearsal remain pending.

## Important Commits

Suggested eventual title: `feat: add week 16 workflow evaluation and run diagnostics`.
Publication repository: https://github.com/Nurlybek-Iliyas/css4007-ai-agents-final
Week 15 commit 775f7a6 was verified previously. No Week 16 upload or final submission hash is claimed.

## Current Functionality

177 Python tests pass. Three real-model synthetic regressions passed: full agenda in 7 iterations, Canvas failure recovery in 6, Gmail-only scope in 2. Results and hashes are stored in data/evaluation/week16-agent-run-1.json. These use known demo inputs and are not held-out generalization measurements. No private account content or external writes were used for this evaluation.

The agent records its original user goal and observable diagnostics; the model-request count is for the orchestration loop only and excludes nested live Gmail classification. Existing source readers, matching, attention filtering and separate calendar approval remain available.

## Problems Encountered

The old architecture document described the initial proposal and falsely suggested model tool selection was still unimplemented. Earlier traces lacked a directly recorded goal and explicit request/budget counters. Successful mail evaluation alone did not exercise multi-step orchestration or source scope.

## Solutions

Preserve historical design separately, document the current modules and limits, include observable run metadata, and score the complete workflow using deterministic checks. Preserve original development and regression results rather than presenting tuned runs as independent accuracy.

## What I Learned

Unit tests, model-driven workflow regressions and live demonstrations establish different properties. A finished run does not establish complete source coverage; a complete source check does not establish correct semantics. Honest readiness reporting should identify remaining work, including research presentation and useful no-external-data requests.

AI assistance: Codex helped implement the evaluator, diagnostics, tests and documentation. The student must understand the implementation, study the paper and rehearse the defense.

## Next Week

Before closing Week 16: review the prepared research presentation, rehearse the demonstration, address the no-external-data answer gap, and validate remaining feasible scenarios. Week 17 requires the final report, final published hash and defense. No Telegram/Teams, scheduler, automatic event updates or cross-session resume is claimed.

## Closure update — 20 December 2026

The previously documented no-external-data answer gap is closed for standalone capability/help questions in Russian and English. Explicit numeric deadline windows are checked against assignment timestamps in code. Mixed help/data questions retain tool calling. Five new regression tests bring the current suite to 182 passing tests. Earlier test counts and model runs above are historical. Final publication hash and student defense remain unverified. See docs/final-handoff.md.

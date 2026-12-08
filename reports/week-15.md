# Semester Week 15 Progress Report

Reporting window: 7–13 December 2026. Started 7 December; in progress.
Student: Ilias Nurlybek.

## Completed Work

Closed the Week 14 implementation milestone using the student's successful 14-step live run, preserving post-window correction dates. Prepared a late paper selection with verified release metadata. Defined Week 15 acceptance criteria in `docs/week-15-plan.md`.

Implemented the first Week 15 fix: relative-day safeguards now also apply to warning and information mail, rather than only tasks/events. The agent's human-readable output shows the tentative receipt-anchored day. Generated summaries/actions cannot keep asserting “tomorrow” for the covered warning cases when the source receipt date makes that interpretation misleading.

Added source-based mail-to-assignment relationship hints to the combined agent output. Explicit Canvas/Classroom links are distinguished from title-only candidates. Multiple candidates stay ambiguous. Only original subjects/snippets are used; generated summaries cannot establish a link. Records, deadlines and statuses are never merged or overwritten.

The offline `match-demo` exercises 12 authored scenarios, all passing. This is deterministic development coverage, not a held-out mail-classification benchmark. Original source text is retained in the in-memory/JSON agent result for matching, under the existing live-data opt-in; no extra Gmail endpoints or remote URL fetching were added.

## Important Commits

Suggested eventual commit title: `feat: improve week 15 agenda reliability and evaluation`.
No Week 15 publication or remote commit is claimed. Week 14 is packaged separately before these changes.

## Current Functionality

168 Python tests pass, including three temporal regressions and seven matching/integration tests (one exercises 12 authored cases). The temporal regressions cover old warning mail, yesterday-received “tomorrow” and missing receipt timestamps. The successful Week 14 live run remains the integration baseline; this week's change has not yet been retested on private mail. Existing API interfaces and calendar approval behavior are unchanged.

## Problems Encountered

Warnings could bypass task/event relative-date guards. “Tomorrow” in an old warning was then presented without its receipt-time anchor. A correct control flow does not guarantee correct mail importance or relevance.

## Solutions

Extend the conservative temporal guard to warning/information records and expose its tentative calendar day. Unknown receipt timestamps and ambiguous relative words remain unknown rather than being replaced with the current date. Source quotations remain available.

## What I Learned

Validation must cover every message type that can carry a time expression. Unit tests, model development examples and student live evidence answer different questions and should be recorded separately.

AI assistance: Codex assisted with coding, tests, source research, planning and documentation. The student must review and explain the work.

## Next Week

Before closing this week: evaluate new cases, investigate cross-source matching, review remaining mail misclassifications, and prepare the research-paper explanation. Future Week 16 work should follow the results rather than assume these planned tasks are done.

## Attention selection correction — 8 December

The student supplied a successful 14-step live run with all seven Canvas courses, both Classroom courses, Gmail and Calendar. The Grafana relative-date warning was anchored to its receipt day; no matching section was visible. The latter does not prove the absence of relationships outside the retrieved fragments. Four graded Canvas records still appeared in an attention query.

Added a deterministic final-selection filter with `--view attention`, `--view all`, and a narrow automatic intent heuristic. Attention mode removes graded/submitted/excused records without explicit attention evidence, while preserving missing=true, needs_attention=true, unknown and returned statuses. Source observations and source links remain unchanged. Mail and calendar records are not filtered by assignment status. The output reports exclusions; all means the model's original selection, not every observed record.

159 tests pass, including four new selection regressions. The corrected filter is verified with synthetic/mocked data; another live run is optional for checking presentation, not claimed completed here.

## New synthetic evaluation — 8 December

Created a separate 12-message fixture with priority and selected audience labels before the first run. The evaluator now supports `--suite week15` and records the model, time, fixture/classifier hashes, exact-priority confusion matrix, important-or-critical precision/recall, promoted advertising and all labelled-field mismatches.

The first run completed: 11/12 exact priorities, 6/7 important-or-critical recall, 6/6 precision within those categories, 0/2 ads promoted, and 10/12 records matching all evaluated fields. One new-device warning was downgraded to informational; one optional vacancy was incorrectly labelled conditional. Both errors are preserved in `data/evaluation/week15-mail-run-1.json`. No prompt or expected-label tuning was performed after this run. See `docs/week-15-evaluation.md`.

This is a small authored evaluation, not independently labelled or a guarantee of real-mail accuracy. Four scoring regressions bring the Python suite to 163 tests. A new user live attention-mode run also completed in 14 steps without graded work in the displayed selection; absence of an exclusion message does not separately prove that the deterministic filter was exercised in that run.

## Regression after targeted fixes — 8 December

Implemented source-title recognition for new-device sign-in notices, preventing an otherwise informational warning from losing important status without claiming compromise. Added exact interest-only condition recognition so optional preference is not represented as subgroup membership; mixed conditions remain intact. Four tests cover these rules and their exceptions. Total: 167 passing Python tests.

A repeat real-model run on the unchanged 12-message fixture matched all evaluated labels. Its separate result is explicitly marked regression_after_targeted_fixes. The first run and its errors remain unchanged. This does not establish new unseen accuracy. No live private mail or calendar writes were used in this correction.

## Defense preparation — 8 December

Prepared `docs/paper-defense-notes.md` with a short source-linked paper summary, an experimental result to explain, and separately labelled StudyRadar connections. Prepared `docs/defense-demo.md` with runnable commands, specific guardrail tests, honest evaluation reporting and remaining limitations. These are preparation notes, not a completed presentation or evidence that the student has studied/presented the paper.

Added an explicit repeated-failed-tool regression: a second identical request after a network failure cannot execute again, and Canvas remains unchecked in the final coverage. The full suite now has 168 passing tests. The remaining work includes student review/rehearsal, slide preparation and final submission checks; automatic scheduling, Telegram/Teams and unrestricted calendar updates are not claimed implemented.

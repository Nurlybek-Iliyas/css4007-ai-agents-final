# Semester Week 17 Progress Report

Reporting window: 21–22 December 2026. Prepared early on 14 December 2026 from completed project work.
Student: Ilias Nurlybek.

## Completed Work

StudyRadar has a bounded, model-selected read-only agent for Canvas, Classroom, Gmail and primary Google Calendar; a separate confirmation-based calendar-create flow; a local web interface; and an English research presentation using the Narxoz template. The web interface shows the answer, coverage and trace. Its mail-summary mode displays all three importance groups, including zero counts, for an explicit 1–30 day question window. Mail summaries read at most 50 messages and disclose truncation.


## Important Commits

Fork: https://github.com/Nurlybek-Iliyas/css4007-ai-agents-final

Final published commit hash: add the exact hash after the final GitHub upload and verify that the files appear in the fork. This value cannot be known before publication.

## Current Functionality

- Six external read tools and one internal finish tool. The model chooses tools from intermediate results; code validates arguments, permissions, known IDs and execution limits.
- Source-linked assignments, email importance and calendar events, with explicit coverage, errors and stopping reason.
- A local browser page bound to `127.0.0.1`; live private-data use requires a separate checkbox. The general agent does not write to external services.
- A separate calendar proposal and confirmed creation flow with read-back verification. Daily scheduling, Telegram, Teams and automatic event updates are not implemented.

## Problems Encountered

The web interface originally used a fixed three-day Gmail lookback and ten-message limit. It also labelled services that a narrow question never called as “not checked,” which looked like a failure. Natural-language day periods initially applied only to the mail-summary mode.

Remaining limitations: Canvas and Classroom can return assignments later than the requested period; model selection is not independently guaranteed to exclude them. The 50-message mail cap can leave a large inbox window incomplete. General questions that need no external data still lack a useful dedicated answer path.

## Solutions

The web interface now distinguishes uncalled sources from failed reads and reports partial Gmail coverage. The mail summary groups classified messages into Critical, Important and Worth knowing; it shows zero-count groups and explicitly reports message caps or read failures. A 1–30 day period in the question sets the Gmail lookback and upcoming calendar window in both web and CLI agent runs. The code retains configured limits and source-coverage warnings.

## Evaluation and Defense Readiness

As of 14 December, **177 Python tests pass**, including required guardrail categories: untrusted-content injection, repeated tool failure, unapproved action and step limit. Three real-model synthetic workflow cases passed. These are authored regression cases, not an independent accuracy estimate. A user-supplied live trace previously covered seven Canvas courses, two Classroom courses, Gmail and Calendar in 14 steps. The English presentation is prepared; student rehearsal and instructor acceptance are not verified.

For final submission, rerun tests on the published code, check the live demonstration, review the presentation, and record the final commit hash in `reports/final-report.md`.

## What I Learned

A usable agent needs to show what it read, what it skipped and why it stopped. A requested time window must reach the source readers, while incomplete Gmail retrieval must remain visible. Synthetic regression results, live source coverage and independent accuracy answer different questions.

AI assistance: Codex helped with implementation, tests, documentation and presentation preparation. Ilias Nurlybek must review the final artifacts and explain the work during the defense.

## Next Week

There is no next project week after Week 17. Finish the final submission and defense by **22 December 2026, 23:59 (Asia/Oral, UTC+05:00)**.

## Closure update — 20 December 2026

The previously documented no-external-data answer gap is closed for standalone capability/help questions in Russian and English. Explicit numeric deadline windows are checked against assignment timestamps in code. Mixed help/data questions retain tool calling. Five new regression tests bring the current suite to 182 passing tests. Earlier test counts and model runs above are historical. Final publication hash and student defense remain unverified. See docs/final-handoff.md.

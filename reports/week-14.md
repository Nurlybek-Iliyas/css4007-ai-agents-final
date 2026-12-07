# Semester Week 14 Progress Report

Reporting window: 30 November–6 December 2026. Implementation milestone closed on 7 December after follow-up live validation; corrections after 6 December are explicitly dated below.
Student: Ilias Nurlybek.

## Completed Work

Added the `agent` CLI command with a bounded Responses API function-calling loop. The model selects among six meaningful read tools: Canvas courses/assignments, Classroom courses/assignments, recent Gmail classification and primary-calendar events. A separate `finish` function selects observed record IDs. Unlike previous fixed pipelines, the next source and course are chosen after observing previous results.

Execution state contains conversation observations, discovered courses, source records, executed-call signatures, coverage and a trace. Course discovery precedes assignment reads. Failed tools return a safe observation so the model can continue with other sources. The runner enforces argument schemas, a read-only allowlist, duplicate-call blocking, 16-step and context/result-size limits, and grounded final IDs. It carries Responses reasoning state without displaying it.

Combined output preserves source statuses, deadlines, mail applicability caveats and links. It lists unread courses and source failures rather than calling a course listing a complete check. Live data requires `--allow-private-data`. No write tool is exposed to the model; the existing calendar approval workflow remains separate.

## Important Commits

Suggested upload commit title: `feat: add week 14 bounded multi-tool agent`.
Repository: https://github.com/Nurlybek-Iliyas/css4007-ai-agents-final
Publication and its remote hash are not claimed until upload is checked.

## Current Functionality

The full Python application suite has **145 passing tests** at closure, including the premature-finish regression. Tests cover multi-step source selection plumbing, failure recovery, unknown tools/injection-triggered write requests, invalid arguments, undiscovered course IDs, invented final IDs, repeated calls, step/context limits, partial results, explicit data-sharing permission, and preservation of source caveats.

Two final real-model synthetic runs succeeded on 1 December:

- Normal agenda: six read tools plus finish, selecting four expected records (Canvas task, Classroom task, important practice message, calendar consultation). The graded record and malicious advertising subject were not selected.
- Canvas unavailable: failed Canvas read followed by Classroom discovery/work, Gmail and calendar, then finish; three expected records selected, Canvas explicitly marked unchecked.

These are development demonstrations, not held-out evaluation or a guarantee of prompt-injection resistance. A first run included a graded report as background for an attention query; the prompt was clarified and the repeat excluded it. Synthetic Gmail priorities are predefined in these agent demos; Week 13 separately tests live classification. Demo source dates are fixed at 1 December 2026. Results are recorded without credentials or real account data in `data/fixtures/agent-demo-results.json`.

The student subsequently ran the live combined agent and supplied output: Classroom, Gmail and Calendar reads succeeded, while Canvas assignment reading failed and Gmail coverage was truncated. Seven records were selected; this was a partial live demonstration, not complete account coverage. No calendar writes occurred. Real mail was processed by the model in the student's explicitly opted-in run.

Live feedback revealed weak error diagnostics (failed arguments were not retained), historical tasks mixed into an upcoming-week list, and an optional same-day workshop marked critical. Follow-up changes retain validated failed-course arguments, expose controlled error categories/HTTP status without raw exceptions, separate past deadlines in rendering, and clarify optional-workshop and all-course selection instructions. A read-only Canvas diagnostic succeeded once for course listing but later timed out; the original user's failure cause cannot be reconstructed from the old trace. A later successful repeat is recorded in the closure section below.

## Problems Encountered

A broad query can require more course reads than the execution budget permits. A course listing alone could misleadingly suggest all assignments had been checked. Gmail classification uses `source_id`, while the common record interface uses `id`. A model can select an irrelevant but real record even when grounding validation succeeds.

## Solutions

Report exact tool/course coverage and unread course IDs; stop with partial observations if the budget is reached. Adapt Gmail output to the common identifier without dropping classification caveats. Restrict final IDs to observed records and explicitly label relevance/order as model decisions. Reinforce attention-selection rules without claiming perfect semantic correctness. Reuse existing source clients and mail validation rather than rewriting access logic.

## What I Learned

Model-selected execution is different from running every source in a fixed order. Planning can be expressed through conditional decomposition (discover courses, read chosen courses, adapt after errors). The model chooses actions, but code must enforce permissions and resource limits. Authentic source fields do not establish that the selection is relevant, and a finished model run does not imply complete account coverage.

State currently persists only during one invocation; it is not a resumable cross-session agent memory. The execution trace is emitted in CLI/JSON output. The earlier Canvas SQLite cache remains independent from this loop.

AI assistance: Codex assisted with implementation, regression tests, development demos and documentation. The student must review the code, run authorized live checks and explain it during defense.

## Next Week

Use the successful combined run as a baseline, inspect relative-date handling across all mail types, and add unseen evaluation cases. Improve cross-source matching and agenda prioritization without losing conditions or source evidence. Select and explain the required recent research paper. Telegram/Teams access, recurring scheduling, calendar updates and resume support remain unfinished. The implementation does not by itself establish an A grade.

## Follow-up validation — 2 December

A second student-supplied live run successfully read assignments for all seven Canvas courses, but attempted a redundant course read (blocked), omitted one Classroom course, and selected long-range deadlines plus stale mail actions. The optional workshop still received critical priority despite prompt changes.

Added dynamic function schemas limited to unattempted discovered courses, and `--all-courses` which prevents finish until both course-list reads and every discovered course have been attempted. Failures remain visible; all-courses does not guarantee successful reads or override budgets. Dates outside the configured upcoming window and assignments without dates now have separate rendered sections. Original source dates remain unchanged.

Mail code now caps event critical priority when the supplied text has no supported cancellation/change/mandatory-attendance marker; this is a narrow conservative text gate, not semantic proof. A bounded parser recognizes explicit-year Russian/ISO dates and receipt-relative hours. For recognized past times it replaces stale model actions with a current-state check. Missing years, unsupported formats, ambiguity and missing timezone evidence remain unresolved. No token identity is inferred across messages and no credential rotation is performed.

All 142 tests pass. A real-model synthetic all-courses run completed in seven steps with no unread courses or duplicate calls. The 17-case authored mail development set again matched all reference priorities/types; this remains development evidence rather than real-mail accuracy. Later live coverage validation is recorded below; semantic mail accuracy remains a separate limitation.

## Post-week correction — 7 December

The student supplied a live trace that reached the 16-call limit: all seven Canvas courses and one Classroom course were read, Calendar timed out, and four premature finish calls were rejected because a second Classroom course was unread. The read budget was sufficient; offering finish while the completion gate rejected it caused wasted calls.

The tool registry now omits finish until required course-list/course attempts are complete in all-courses mode. The execution gate remains as defense in depth, and rejected finish observations identify pending courses. The cap stays at 16. Partial human-readable output now shows up to 20 preliminary candidates rather than dumping graded/submitted work as tasks; full observations remain in JSON.

All 145 tests pass. A regression with seven Canvas courses, two Classroom courses, Gmail and a Calendar timeout completes in 14 steps with Calendar explicitly unchecked. This correction was made after the Week 14 reporting window; it is not a claim that the original live run succeeded. Mail classification issues seen in that output remain separate quality limitations.

## Closure — 7 December 2026

The student supplied a successful live run completing in 14 model-selected steps: both course listings, all seven Canvas courses, both Classroom courses, Gmail, primary calendar and finish. All displayed coverage entries were successful, with no unread courses or mail truncation reported. Twelve records were selected. Past, future-outside-window and undated assignments appeared separately. Calendar remained unchanged. This closes the implementation milestone; it is not a guarantee of complete mail context or semantic accuracy.

The warning-type Grafana message still used an unanchored “tomorrow” in its generated summary. This is carried into Week 15, alongside cross-source matching and unseen evaluation. Telegram, Teams, daily scheduling and calendar updates remain unimplemented.

The A-level paper-selection form is completed on 7 December (late relative to the Week 14 window), with source-verified metadata and an eligible release date. Instructor approval and the student's presentation are not claimed. No private mail, credentials or full live transcript is committed. AI assistance remains disclosed above.

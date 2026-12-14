# StudyRadar — implemented architecture

Updated 8 December 2026. The original design and earlier access inventory are preserved in `history/architecture-proposal.md`; they describe planned functionality, not current capabilities.

## Entry points and modules

| Module | Implemented responsibility |
|---|---|
| studyradar.py / __main__.py | CLI dispatch; setup, legacy Canvas commands, agent and matching demo |
| core.py | Canvas reads, source normalization, conservative status assessment, bounded HTTP, legacy model selection |
| google_sources.py | Local OAuth, Gmail metadata/snippets, Classroom courses and own submission states |
| agent.py | Responses function calls, dynamic schemas, execution state, completion gates, coverage, deterministic attention filtering |
| mail_triage.py | Structured mail classes, copied evidence, literal quote checks, tentative date and audience safeguards |
| matching.py | Source-link relationships and title-only candidates, no automatic merge |
| evaluation.py | Deterministic scoring of labelled mail and observable agent workflow requirements |
| storage.py / week12.py | Account/course-scoped Canvas SQLite snapshots and change history; Google read commands |
| calendar_flow.py | Separate invitation proposal, hash confirmation, recheck, creation and GET verification |

## Agent loop

The user supplies a question and live-data opt-in, or selects synthetic demo sources. The model sees read-tool schemas and chooses one call. Code checks the name and arguments, executes a permitted reader, and returns its result as an observation. Source text remains untrusted data. Course-assignment tools expose only discovered, unattempted IDs. In all-courses mode, finish is unavailable until required course-list and course-read attempts are complete. Failed reads count as attempts but remain unsuccessful in coverage.

Finish selects observed record IDs. Unknown IDs are rejected. In attention mode, source-status checks remove graded/submitted/excused work without explicit attention evidence. Missing=true and needs_attention=true preserve records. Unknown/returned statuses are not treated as completed. Original observations remain available.

The default budget is 16 model iterations; `--max-steps` allows 1–16. Context/result sizes, output tokens, HTTP timeouts and connector page counts are bounded. Identical calls cannot execute repeatedly. Exhaustion produces a partial result, not success. Six external read functions are available; finish is an internal terminal operation. No arbitrary URL, shell, deletion or message-send function is exposed.

## State and trace

During one invocation, memory stores the goal, discovered course IDs, response history, observations, call signatures, records, trace and coverage. JSON reports goal, model, configured step budget, orchestrator model-request count, recorded steps, elapsed seconds, outcomes and stopping reason. The request count excludes a separate nested mail-classification call in live mode. Hidden reasoning state is carried through Responses as needed but not displayed.

This is not durable agent memory or automatic resume. CLI output is not automatically uploaded or saved. If storing a live JSON output, use the ignored `.private` directory; it may contain the user's question and private source content. The independent Canvas SQLite cache does not persist the combined Google agenda.

## Evidence and dates

Gmail reads subjects/snippets, not bodies/attachments. Priority and relevance are model decisions with validation safeguards. A copied quote does not prove its interpretation. Relative days are tentatively anchored to receipt time in Asia/Almaty; sender timezone and forwards can invalidate that assumption. Only limited explicit-date formats are parsed. Provider assignment deadlines preserve their source meaning; an assignment deadline need not be exam start time.

Matching operates on original mail subjects/snippets and assignment links/titles. Exact recognized URLs identify referenced work; title-only similarities remain candidates. Neither changes dates, merges statuses nor establishes personal applicability.

## Calendar and authorization

The general agent only reads the primary calendar. The separate calendar workflow supports a narrow Russian invitation-title format with explicit date, start/end and GMT offset. It checks duplicates and conflicts, creates a one-hour proposal, requires its exact confirmation hash, rechecks the account/source/calendar, writes and reads back. Stable event IDs support safe reconciliation. It does not update/delete existing events or invite guests. A direct live creation/GET was verified; a full live Gmail proposal→apply remains unverified because available invitations already existed.

Tokens and local state are ignored in Git. Google scopes may permit more than the reader uses, but no write call is exposed in the general agent. No Telegram, Teams, scheduler, browser UI or cross-session resume is implemented.

# Semester Week 13 Progress Report

Reporting window: 23–29 November 2026. Progress recorded on 23 November; the week is still in progress.
Student: Ilias Nurlybek.

## Completed Work

Implemented Gmail classification into three importance levels: critical, important and informational. Tasks, events, warnings and useful information are supported. Advertising and insufficient-context records appear separately. Each result includes source text, a link, reasoning, optional action and date quotation. The model selects a source field; code copies the actual subject/snippet instead of trusting a generated quotation. Date and audience-condition quotations are validated against the source.

Added receipt-anchored tentative relative dates in Asia/Almaty, preservation of subgroup conditions, separation of academic invitations from optional career news, and deterministic routing of advertisement-type messages outside importance classes. Old relative dates do not establish a new urgent deadline or prove non-submission. Invitations, booker metadata and notification controls are not treated as subgroup prerequisites.

Implemented a separate Google Calendar proposal/confirmation workflow for a bounded set of explicitly dated Gmail invitation subjects. Plans identify duplicates, possible changes and overlaps. A one-hour plan hash authorizes only the reviewed create proposals. Before writing, the account, source and calendar are checked again; created events are read back. Stable event IDs protect against blind retry duplication. No guest invitations, existing-event updates or deletions are implemented.

## Important Commits

Suggested manual upload commit title: `feat: add week 13 mail triage and confirmed calendar proposals`.
Publication repository: https://github.com/Nurlybek-Iliyas/css4007-ai-agents-final
No remote commit hash is claimed before upload. Manual uploads have independent history from the local workspace.

## Current Functionality

The full Python suite has **110 passing tests**. The latest real-model run matched all **17 authored development cases** after prompt tuning and a documented reference-label correction for unfamiliar-device notifications. This is not a held-out accuracy estimate. An eight-message private-mail sample supplied by the student produced four important messages, three informational messages and one advertisement, with no evidence-validation quarantines. Conditions and duplicate-source handling were manually reviewed; private mail and credentials are excluded from the repository.

Live Calendar OAuth and reads succeeded after API enablement. Two Gmail invitations were correctly identified as existing events, without creating duplicates. After explicit approval of a concrete synthetic test event, direct Calendar insertion and a separate GET verified its title, times, description, metadata, absence of guests and disabled reminders. This verifies direct create/read-back, not a full live Gmail `calendar-plan` → `calendar-apply` transaction: the available real invitations already existed.

The application remains a bounded CLI workflow, not autonomous model-selected tool execution. Canvas persistence and existing source readers remain available. Telegram, Teams, daily scheduling, calendar updates/deletion and Canvas/Classroom-to-calendar integration remain unimplemented. Calendar parsing currently supports only the documented Russian invitation-title format with explicit year, start/end time and GMT offset, and checks only the primary owned calendar.

## Problems Encountered

Model-written quotations caused false validation failures; mail snippets omitted context; serious consequences were confused with immediate urgency; optional news and advertising were sometimes mixed. A condition governing a meeting location was mistaken for a participation condition. Same-title historical meetings masked exact duplicate matches. Google omitted an empty reminder list in read-back. OpenAI credential rejection and a disabled Calendar API initially blocked live validation.

## Solutions

Use schema-constrained source-field selection, literal date/condition validation with formatting normalization, per-message quarantine for invalid claims, and explicit applicability caveats. Separate importance, message type and applicability. Anchor relative-day hints to receipt time while retaining uncertainty about the sender's context. Prefer exact duplicate date/time matches before considering older same-title events. Preserve a recognized venue alternative without erasing other conditions. Compare reminder semantics rather than requiring an empty array. Local credential replacement and Calendar API enablement resolved the access blockers.

Private mail analysis requires `--allow-private-data`. Calendar writes require confirmation of a concrete plan, never a model instruction. Failed or partial writes are not reported as complete success. Plans and tokens remain in ignored private files. Input limits, bounded pagination, stale-plan checks and read-back verification are tested.

## What I Learned

Source provenance is distinct from semantic accuracy: copying genuine text cannot prove a correct priority or interpretation. Relative dates require a temporal anchor, and subgroup instructions must not become unconditional personal obligations. Idempotence, stale-state checks and verification are necessary when a read-only assistant starts writing to another service. Mocked tests, development-set model evaluation and live evidence must be reported separately.

AI assistance: Codex assisted with implementation, tests, debugging, documentation and packaging. The student performed authorizations, supplied live results, reviewed behavior and explicitly approved the calendar test. The student must understand and explain the code during defense.

## Next Week

Build model-selected multi-tool orchestration with a bounded plan/act/observe loop and honest partial coverage. Integrate Canvas/Classroom records and mail into a combined agenda. Exercise the full live proposal/confirmation path when a suitable new event exists, then design safe event updates with conflict checks. Confirm a permitted Telegram access method and select the required recent research paper. Evaluate new unseen mail cases rather than treating development-set matches as production accuracy.

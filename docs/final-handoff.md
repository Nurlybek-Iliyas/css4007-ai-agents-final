# Final handoff — 20 December 2026

## Upload

For the final incremental update, extract StudyRadar-final-changes.zip and upload its contents into the existing fork, preserving the included src/, tests/, docs/, reports/ and web/ paths. Replace files with matching paths. This archive supplements the previously uploaded project; it is not a standalone copy. Weeks 16 and 17 are included because their closure notes changed. Older weekly reports are not included. Do not upload the ZIP itself as the project. Never upload .env, .private/, tokens, databases or virtual environments.

Suggested commit message: `feat: finalize StudyRadar capability answers, deadline validation and submission docs`.
After upload, copy the full GitHub commit hash and submit that hash with the fork URL. Update the final-report publication field with the code milestone hash if needed; the report commit itself will have a different hash. Do not invent or backdate commits.

## Local check

```bash
python3 -m unittest discover -s tests/python -q
npm test
npm run validate
.venv-google/bin/python study_radar_web.py
```

Open http://127.0.0.1:8765/ (not the HTML file). Restart the server after replacing files.

Current verified offline result: 182 Python tests passed. Starter tests are separate and do not count toward application coverage. Historical synthetic real-model runs are in data/evaluation/. No new live account/API run is claimed for this final update.

## Defense checklist

- [ ] Run the submitted version with your local credentials and check one complete multi-source request.
- [ ] Show a capability question without source reads: `What can you do?` or `Что ты умеешь?`.
- [ ] Explain how the model receives tool results and chooses the next tool.
- [ ] Demonstrate one unavailable-source run and one step-limit stop, with explicit partial coverage.
- [ ] Explain injection, repeated failure, unapproved write and limit tests.
- [ ] Explain strict numeric deadline windows and unknown-date exclusions.
- [ ] If demonstrating Calendar writes, review the exact proposal, confirm it and verify the event afterward. The full live invitation-driven transaction is still not independently verified.
- [ ] Verify the final published commit, Actions results and meaningful weekly history.
- [ ] Rehearse the project demonstration and unseen-request explanation.

## Paper requirement

For A, the instructor requires a genuine recent paper and an additional 5–7 minute presentation. Selected: From Evidence to Action: How Tool-Using Agents Fail, arXiv:2610.07753, first public release 6 October 2026 (within the 22 June–22 December 2026 window).

Selection was prepared 7 December, later than semester Week 14. Ask the instructor to accept the late selection; no approval is claimed here.
Read the paper and use docs/paper-defense-notes.md and docs/StudyRadar-Narxoz-English.pptx. Explain the problem, previous methods, contribution, method, experiments/results, limitations and at least one figure/algorithm/experiment. A slide file alone does not satisfy oral defense. Do not present the project's authored regression score as independent real-world accuracy.

## Delivered scope

Canvas/Classroom/Gmail/primary Calendar reads, model-selected bounded workflows, mail priorities, source relationships, separate confirmed Calendar creation, CLI and bilingual web interface. No Telegram, Teams, daily scheduler, automatic deadline/event updates, or cross-session agent resume. These are scope exclusions, not universal A-level requirements.

Deadline: 22 December 2026, 23:59 UTC+05:00. Grade and active-week coefficient are determined by the instructor.

# Haven infra assessment — working rules

Sr. Cloud Engineer (AWS) take-home, AI-assisted. 120–140 min of work, submit within 24h.
Specs live in `README.md`, `B0.md`, `ASK.md`, `DESIGN_NOTES.md` and the stub docstrings — read
them, don't copy them here. Phase steps: `.claude/tasks.md`. Final checklist: `.claude/submission.md`.

## Domain (the point of the README)
`LandlordAccount` is the billing unit and the access boundary. Report → Tenant → Property →
`landlord_account_id`. A PropertyManager is scoped to one account. `tenant_id` is the WRONG key
for both access and cost tags — the existing code uses it only because that ID was on hand.

## Task numbering: PDF vs repo
| PDF | Repo files | Task |
|---|---|---|
| B0 | B0 | Fix `k8s/` so photo-api runs on kind |
| ASK | ASK ("before B2") | Questions + assumptions, before any build code |
| B1 | B2 | Access check + cost-tag check |
| B2 | B3 | MCP wrapper (`check_plan`) |

Write answers under the repo's headings (e.g. `DESIGN_NOTES.md` "B2 — idempotency key").

## Hard restrictions
- Never modify `service/**`, `app/seed_data.py`, `app/models.py`, `fixtures/plan.json`.
- B0: change `k8s/` only.
- Never squash, rebase, amend or force-push. Commit history is graded.
- Edit a *copy* of the plan fixture for generic-parsing checks, never the original.

## Workflow
- One phase at a time (B0 → ASK → B1 → B2). Execute only phases the user approved.
- End each phase: show diff + test/verify output, then stop and wait.
- Commit/push only when the user explicitly says so; small, descriptive commits.
- When the user corrects the AI, note it — `.ai-conversations/` needs one such example.

## Commands
```bash
source .venv/bin/activate && python -m pytest -q   # CI job "b2"
./scripts/verify_b0.sh                             # CI job "b0"
python scripts/cost_tag_check.py fixtures/plan.json
```

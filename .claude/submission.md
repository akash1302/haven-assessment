# Submission checklist

## Deliverables
- [ ] Repo URL — created from the template, full commit history, not squashed
- [ ] `B0.md` — what was wrong and how each problem was found
- [ ] `TERMINAL_LOG.md` — `describe pod -l app=photo-api` before and after fixes
- [ ] `ASK.md` — up to 5 questions with assumptions, written before build code
- [ ] `DESIGN_NOTES.md` — idempotency key (word "idempotency"), MCP answers, non-obvious decisions
- [ ] `mcp_server/` with `check_plan` tool + one test; SDK in `requirements.txt`
- [ ] `README.md` — recording link under "Recording"
- [ ] `.ai-conversations/` — prompts and AI output, including one place the AI was wrong and
      was corrected

## Recording
- One continuous, unedited, narrated take, from opening the repo to finishing; terminal
  visible throughout.
- Narrate what you ask the AI, what you accept, where you disagree.
- Before B1, say aloud what the README changed: billing/access boundary is
  `landlord_account_id`, not `tenant_id`.

## Final checks before submitting
- [ ] `python -m pytest -q` passes locally
- [ ] `./scripts/verify_b0.sh` passes locally
- [ ] Protected files unchanged: `git diff <template-commit> -- service app/seed_data.py app/models.py fixtures/plan.json` is empty
- [ ] Pushed; both CI jobs (`b0`, `b2`) green
- [ ] Within 24h of receiving the assignment

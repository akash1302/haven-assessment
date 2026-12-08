# Phase plan

Each phase: Steps → Done when → Write up in. Stop after each phase for user approval.

## B0 — photo-api on kind (`k8s/` only)
Steps
1. `kind create cluster --name haven`; build + `kind load` the image (commands in README).
2. `kubectl apply -f k8s/`, then save `kubectl -n haven describe pod -l app=photo-api` as the
   **before** output — before changing anything.
3. Diagnose with `describe`, `get events`, `logs`; read `service/app.py` and `Dockerfile` (read
   only) for what the container expects. Fix one problem at a time, noting the evidence.
4. Save the **after** `describe pod` output.

Done when: pod `1/1 Running`; `curl` via `port-forward svc/photo-api 8080:80` returns config
JSON containing `max_upload_mb`; `./scripts/verify_b0.sh` passes (rollout + ready check).

Write up in: `B0.md` (each problem: what was wrong, how found, fix), `TERMINAL_LOG.md`
(before/after describe output — new file).

## ASK — before any build code
Up to 5 product-owner questions on the access check and cost-tag check, each with the
assumption to build on. Write up in: `ASK.md`.

## B1 (repo "B2") — build
### Part 1: `app/access_control.py::can_access_screening_report`
- Resolve report → tenant → property; allow only if
  `property.landlord_account_id == actor.landlord_account_id`.
- Fail closed (ASK #2): tenant/property not found, ambiguous (duplicate IDs), or blank account
  ID on either side → `False`.
- Tests (`tests/test_access_control.py`, use conftest fixtures): pm-001 allowed rep-001 and
  rep-003 (same account, other property), denied rep-002; pm-002 denied rep-001; missing
  tenant/property, duplicate ID and blank account ID all denied.

### Part 2: `scripts/cost_tag_check.py::check_plan`
- Rules are in the module docstring: actions with `create`/`update` (replace counts; skip
  no-op/read/pure delete); taggable iff `change.after` has a `tags` key; effective tags =
  `tags_all` if present else `tags`; missing or blank `landlord_account_id` → non-zero exit;
  print offending addresses. Exact, case-sensitive key; any non-whitespace value passes;
  values only in `after_unknown` count as missing (ASK #3, #4).
- Generic over `resource_changes` — no resource names/types hardcoded. Verify by editing a
  *copy* of `fixtures/plan.json` and re-running.
- Idempotency (approved design): stateless; key = SHA-256 of canonical JSON (sorted keys,
  compact separators) of `resource_changes`; findings de-duplicated and sorted by address, so
  reruns give identical output and exit code.
- Tests (`tests/test_cost_tag_check.py`): fixture happy path with the correct result for every
  entry; idempotency (two runs, same output/exit); in-memory plan dicts as test doubles for
  edge cases (replace, delete, no `tags` key, `tags_all` vs `tags`, blank value).

Write up in: `DESIGN_NOTES.md` — exact idempotency key, using the word "idempotency".

## B2 (repo "B3") — MCP wrapper
- Create `mcp_server/` on the official MCP Python SDK with one tool, `check_plan(path)`,
  returning the missing-tag resource addresses (structured), not just an exit code. Reuse the
  Part 2 logic, don't duplicate it.
- Add the SDK to `requirements.txt` — CI installs only that file.
- One test for the tool.

Write up in: `DESIGN_NOTES.md` B3 section — transport and why; what the tool can access and
how it's limited; untrusted input (the plan file / path) and how it's handled. Also fill
"Any other decision with a non-obvious alternative".

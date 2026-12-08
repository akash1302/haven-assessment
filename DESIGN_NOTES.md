# Design Notes

## B2 — idempotency key

State exactly what key your `cost_tag_check.py` uses to decide a plan has already been
checked/reported on. Use the word "idempotency" in your explanation.

**Idempotency key:** `sha256:` + the SHA-256 hex digest of the plan's `resource_changes` array,
serialised as canonical JSON — `json.dumps(resource_changes, sort_keys=True,
separators=(",", ":"))`, UTF-8 encoded. It is printed on every run as `idempotency key: sha256:…`
(the fixture's is `sha256:d7a6c3eb…d01fd2d`).

Why this key: `resource_changes` is the only input the result depends on, so two plans with the
same key are guaranteed to produce the same result. Canonicalising (sorted keys, no whitespace)
means reformatting the file or reordering JSON keys doesn't change the key; any change to a
resource's actions or tags does. Top-level fields that don't affect the result
(`format_version`, `timestamp`, `prior_state`, …) are deliberately excluded, so re-running
`terraform show -json` on the same plan keeps the key.

How idempotency is guaranteed: the check is stateless — a pure function of the plan, no state
file or ledger to read or append to. Findings are a set of resource addresses (de-duplicated)
emitted in sorted order, so a rerun on an unchanged plan prints byte-identical output and
returns the same exit code — nothing is duplicated and a pass can't flip to a fail or back.
A consumer that posts results somewhere (PR comment, ticket) can use the key to upsert
instead of appending (ASK.md #5). Covered by `test_rerun_on_same_plan_file_is_identical`
and `test_idempotency_key_ignores_json_formatting_and_key_order`.

## B3 — MCP wrapper

Which MCP transport did you use, and why? What can your tool access, and how did you limit
that? What input does it read that you don't control, and how do you handle it?

<!-- Your answer here -->

## Any other decision with a non-obvious alternative

- **Access is gated by landlord account, not tenant or property.** The alternative — matching
  on `tenant_id` or `property_id`, the IDs "on hand" in the old code — would wrongly deny a
  Property Manager reports for other properties under their own account (pm-001 → rep-003 is
  tested as allowed). Report → tenant → property → `landlord_account_id` is resolved from the
  passed-in records, never from anything the caller asserts about the report.
- **Fail closed on ambiguity, not just absence.** Duplicate tenant/property IDs deny rather
  than taking the first match: with two `ten-001` records, "first match" lets list order decide
  whether SSNs leak across accounts.
- **Account IDs compared exactly; blank never matches.** No trimming or case-folding, so a
  malformed ID can't alias a real one, and two blank IDs don't count as "same account".
- **Stateless idempotency instead of a "seen plans" ledger.** A ledger would make the second
  run behave differently (e.g. print "already checked" or skip), which is exactly the flip the
  task forbids, and adds state that can go stale in CI. The content hash gives the same dedupe
  ability to any consumer that needs it.
- **`tags_all` wins whenever present, even if `null`/`{}`.** The docstring's rule; it reflects
  what the provider will actually apply (including `default_tags`). A null `tags_all` means
  unknown at plan time and fails closed (ASK.md #4) rather than passing on `tags` alone.
- **Invalid plan → exit 2, distinct from "missing tags" → exit 1.** A malformed or unreadable
  plan must never be reported as a pass (empty findings); a separate code lets CI tell
  "fix your tags" from "fix your pipeline". A plan with no `resource_changes` key passes,
  because Terraform omits it when nothing changes.
- **Core logic split from I/O.** `evaluate_plan(dict) -> CheckResult` is pure; `check_plan(path)`
  only loads, prints and maps to an exit code. Tests use in-memory plan dicts as the test
  double, and the MCP tool (B3) reuses `evaluate_plan` instead of parsing stdout.

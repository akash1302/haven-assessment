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

`mcp_server/server.py`, built on the official MCP Python SDK (`mcp` 2.x, `MCPServer`). One
tool, `check_plan(path)`, returning structured output: `passed`, `missing` (sorted addresses),
`checked_count`, `missing_tag`, `idempotency_key`. It calls the same pure `evaluate_plan()` as
the CLI, so the CLI and MCP results can't drift. Run with `python -m mcp_server`.

**Transport: stdio.** The client (Claude Code, an IDE, a CI agent) launches the server as a
local subprocess and talks over stdin/stdout. That fits the job: the tool reads local plan
files, so it should run next to them with the launching user's permissions. It opens no
network port, so there is nothing to authenticate, no CORS/DNS-rebinding exposure and no
other user can reach it. Streamable HTTP would only be worth it for a shared, remote service,
and would then need auth (OAuth/token) and TLS — not justified for a local file check.

**What the tool can access, and how it's limited:**
- *Read-only, one directory.* It can only read `.json` files under one root — `HAVEN_PLAN_ROOT`,
  default the working directory at startup. The path is resolved (`..` collapsed, symlinks
  followed) and must still be inside the root, so `../`, absolute paths and a symlink pointing
  out (e.g. to `/etc/hosts`) are refused. Non-`.json` files and directories are refused.
- *No write, no network, no shell, no AWS/Terraform calls.* It never runs `terraform` or
  anything else; it only parses a file. Declared via tool annotations
  (`readOnlyHint=true`, `destructiveHint=false`, `idempotentHint=true`, `openWorldHint=false`).
- *Bounded.* Files over 50 MB are refused before parsing.
- Errors don't reveal the server's filesystem layout (the root path isn't echoed back).

**Input I don't control, and how it's handled:**
1. *The `path` argument* — chosen by an LLM or whoever drives the client, so possibly
   attacker-influenced (prompt injection could steer it at `~/.ssh/...`). Handled by the root
   restriction above, plus rejecting empty strings and null bytes.
2. *The plan file contents* — generated from Terraform config that anyone with repo access can
   change. Parsed only as JSON (never evaluated); invalid JSON, a non-object top level, a
   non-list `resource_changes`, non-object entries and pathologically deep nesting
   (`RecursionError`) all return a clean MCP tool error (`isError: true`) instead of crashing
   the server or being reported as a pass. Missing or odd-typed fields inside an entry are
   treated conservatively (not taggable / tag missing), as in the CLI.
3. *Strings echoed back to the model.* Resource addresses come from the plan, so a hostile one
   could contain text aimed at the LLM. The tool returns addresses only (never tag values or
   other attributes) as structured data, and the server's instructions tell the client they're
   data, not instructions.

Verified: `tests/test_mcp_server.py` calls the tool through a real MCP `Client` (fixture →
the 3 missing addresses; `../` path → tool error), and a manual run over real stdio covered
the edited fixture copy, symlink escape, absolute path, wrong extension, invalid/deep JSON
and repeated calls (identical results).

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
- **MCP SDK 2.x, pinned `mcp>=2.3,<3`.** Most examples online use 1.x's `FastMCP`, which 2.x
  renamed to `MCPServer` (importing `mcp.server.fastmcp` fails on 2.x). Building on the current
  major and capping below 3 keeps CI's fresh `pip install` from picking up a future breaking
  major.
- **The MCP tool returns an error for a bad plan instead of `passed: false`.** "Couldn't read
  the plan" and "plan has untagged resources" need different fixes; an `isError` result keeps
  them apart, mirroring the CLI's exit 2 vs exit 1.

# ASK.md

Fill this in before you write any B2 code.

List up to five questions you would ask the product owner about B2 (the access check and the
cost-tagging check). Next to each one, write the assumption you'll build on until you get an
answer.

| # | Question | Assumption I'll make |
|---|---|---|
| 1 | Besides a Property Manager, who else may view a screening report: the landlord account's owner, the tenant themselves, internal support/admin? | Only the Property Manager path is in scope (the function takes a `PropertyManager`). Any other actor is denied — no implicit admin bypass. |
| 2 | What should happen when the data is incomplete or inconsistent — report's tenant not found, tenant's property not found, duplicate IDs, or a blank `landlord_account_id` on the manager or property? | Fail closed: deny. Look up by exact ID; if the lookup doesn't resolve to exactly one record, deny. A blank account ID never matches anything, including another blank one. |
| 3 | Is any non-blank `landlord_account_id` tag value valid, or must it be a real, active landlord account (e.g. `la-NNN`)? Is the tag key case-sensitive? | Exact, case-sensitive key `landlord_account_id`; any value that isn't empty or whitespace passes. No lookup against the account list — the check runs at plan time without access to the domain database. Validating values is a follow-up. |
| 4 | Tags can be "known after apply" in a real plan (only in `change.after_unknown`), and `tags_all` can differ from `tags`. Should an unknown tag value pass or fail? Can a resource-level tag ever override `default_tags`? | Follow the docstring: read effective tags from `change.after` only — `tags_all` if present, else `tags`. A value not known at plan time counts as missing, so the check fails rather than silently passing a resource that might not be billable. |
| 5 | Where do results go — just CI stdout and the exit code, or also into a ticket, PR comment or report store, where a rerun could create a duplicate? | Stateless: print the result and return an exit code, with no state file. Idempotency key = SHA-256 of the canonical JSON of the plan's `resource_changes`; findings are de-duplicated and sorted by address, so a rerun on the same plan prints the same output and exit code. |

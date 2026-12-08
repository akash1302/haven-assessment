"""
B2, part 2 — implement the cost-tagging check.

Read fixtures/plan.json for the shape of a `terraform show -json` plan: a `resource_changes`
list, where each entry has a `type`, an `address`, and `change.after`.

Implement check_plan() so it:
  - Looks at every resource whose `change.actions` includes "create" or "update". A replace
    shows up as ["delete", "create"], so it counts. Skip everything else: "no-op", "read" and
    a pure "delete".
  - Only checks resources that can carry tags. An entry is taggable when `change.after` has a
    `tags` key (its value may be null or {}). An entry with no `tags` key, such as a lifecycle
    configuration, is not taggable and must not be flagged.
  - Reads a resource's effective tags from `tags_all` when that key is present, and from `tags`
    otherwise (provider default_tags only show up in `tags_all`).
  - Fails (returns a non-zero exit code) if the effective tags are missing `landlord_account_id`
    or it is blank. That tag identifies the real billing unit, per README.md's domain model —
    not whatever tag the resource happens to already carry.
  - Is idempotent: running this twice against the same plan file produces the same result,
    with no duplicate output and no flipped pass/fail.
  - Prints which specific resource address(es) are missing the tag.

Run manually: python scripts/cost_tag_check.py fixtures/plan.json
"""
import hashlib
import json
import sys
from dataclasses import dataclass

REQUIRED_TAG = "landlord_account_id"
CHECKED_ACTIONS = frozenset({"create", "update"})

EXIT_OK = 0
EXIT_MISSING_TAGS = 1
EXIT_INVALID_PLAN = 2


class PlanError(ValueError):
    """The file isn't a readable `terraform show -json` plan."""


@dataclass(frozen=True)
class CheckResult:
    idempotency_key: str  # sha256 of the canonical `resource_changes` (see DESIGN_NOTES.md)
    checked: tuple[str, ...]  # taggable addresses being created/updated, sorted, unique
    missing: tuple[str, ...]  # subset of `checked` missing the tag, sorted, unique

    @property
    def passed(self) -> bool:
        return not self.missing


def load_plan(plan_path: str) -> dict:
    try:
        with open(plan_path, encoding="utf-8") as f:
            plan = json.load(f)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise PlanError(f"cannot read plan {plan_path!r}: {e}") from e
    if not isinstance(plan, dict):
        raise PlanError("plan JSON must be an object")
    return plan


def evaluate_plan(plan: dict) -> CheckResult:
    """Pure function of the plan data: same plan in, same result out."""
    changes = plan.get("resource_changes", [])  # terraform omits it when nothing changes
    if not isinstance(changes, list):
        raise PlanError("`resource_changes` must be a list")

    checked, missing = set(), set()
    for index, rc in enumerate(changes):
        if not isinstance(rc, dict):
            raise PlanError(f"resource_changes[{index}] is not an object")
        change = rc.get("change") or {}
        actions = change.get("actions") or []
        after = change.get("after")
        if not CHECKED_ACTIONS.intersection(actions):  # skips no-op, read, pure delete
            continue
        if not isinstance(after, dict) or "tags" not in after:  # not a taggable resource
            continue
        address = _address(rc, index)
        checked.add(address)
        if not _has_required_tag(after):
            missing.add(address)

    return CheckResult(
        idempotency_key=idempotency_key(changes),
        checked=tuple(sorted(checked)),
        missing=tuple(sorted(missing)),
    )


def idempotency_key(resource_changes: list) -> str:
    canonical = json.dumps(resource_changes, sort_keys=True, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _address(rc: dict, index: int) -> str:
    if isinstance(rc.get("address"), str) and rc["address"]:
        return rc["address"]
    if rc.get("type") and rc.get("name"):
        return f"{rc['type']}.{rc['name']}"
    return f"resource_changes[{index}]"


def _has_required_tag(after: dict) -> bool:
    # provider default_tags only appear in tags_all, so it wins whenever the key is present
    tags = after["tags_all"] if "tags_all" in after else after["tags"]
    if not isinstance(tags, dict):  # null, or anything unexpected
        return False
    value = tags.get(REQUIRED_TAG)
    return isinstance(value, str) and bool(value.strip())


def format_result(result: CheckResult) -> str:
    if result.passed:
        lines = [f"PASS: {len(result.checked)} taggable resource(s) checked, all have {REQUIRED_TAG}"]
    else:
        lines = [
            f"FAIL: {len(result.missing)} of {len(result.checked)} taggable resource(s) "
            f"missing {REQUIRED_TAG}:"
        ]
        lines += [f"  - {address}" for address in result.missing]
    lines.append(f"idempotency key: {result.idempotency_key}")
    return "\n".join(lines)


def check_plan(plan_path: str) -> int:
    """
    Returns an exit code: 0 if every taggable resource being created/changed has a non-blank
    `landlord_account_id`, non-zero otherwise.
    """
    try:
        result = evaluate_plan(load_plan(plan_path))
    except PlanError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return EXIT_INVALID_PLAN
    print(format_result(result))
    return EXIT_OK if result.passed else EXIT_MISSING_TAGS


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: python scripts/cost_tag_check.py <plan.json>", file=sys.stderr)
        sys.exit(EXIT_INVALID_PLAN)
    sys.exit(check_plan(sys.argv[1]))

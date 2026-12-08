"""
Write tests here proving:
  1. Happy path: running the check against fixtures/plan.json flags the resources that are
     missing `landlord_account_id` and passes the rest. Work out the right result for every
     entry in the fixture from the rules in scripts/cost_tag_check.py.
  2. Idempotency: running the check twice against the same plan file produces the same
     result both times, with no duplicated output.

Use a test double / your own in-memory plan dict where you don't need a real file on disk —
you don't need to shell out to the real script for every case.
"""
import json
from pathlib import Path

import pytest

from scripts.cost_tag_check import (
    EXIT_INVALID_PLAN,
    EXIT_MISSING_TAGS,
    EXIT_OK,
    PlanError,
    check_plan,
    evaluate_plan,
)

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "plan.json"

# Every entry in the fixture, worked out from the docstring rules.
FIXTURE_MISSING = (
    "aws_lambda_function.mls_feed_sync",  # tags {}
    "aws_s3_bucket.listing_media",  # only tenant_id — the wrong key
    "aws_s3_bucket.scratch",  # tags null, still taggable
)
FIXTURE_PASSING = (
    "aws_lambda_function.report_worker",  # replace ["delete","create"] counts; has the tag
    "aws_lambda_function.screening_report_export",  # update; has the tag
    "aws_s3_bucket.audit_logs",  # tags {} but tags_all (default_tags) has it
    "aws_s3_bucket.landlord_media[0]",
)
FIXTURE_SKIPPED = (
    "aws_s3_bucket_lifecycle_configuration.listing_media_archive",  # no tags key
    "aws_lambda_function.legacy_exporter",  # pure delete
    "aws_lambda_function.notifier",  # no-op
)


# --- Test double: build in-memory plans instead of files -------------------------------------


def rc(address, actions, after):
    type_, _, name = address.partition(".")
    return {"address": address, "type": type_, "name": name, "change": {"actions": actions, "after": after}}


def plan(*changes):
    return {"format_version": "1.2", "resource_changes": list(changes)}


TAGGED = {"tags": {"landlord_account_id": "la-001"}}


# --- 1. Happy path against the real fixture --------------------------------------------------


def test_fixture_flags_exactly_the_resources_missing_the_tag(capsys):
    assert check_plan(str(FIXTURE)) == EXIT_MISSING_TAGS
    out = capsys.readouterr().out
    for address in FIXTURE_MISSING:
        assert f"  - {address}\n" in out
    for address in FIXTURE_PASSING + FIXTURE_SKIPPED:
        assert address not in out


def test_fixture_result_for_every_entry():
    result = evaluate_plan(json.loads(FIXTURE.read_text()))
    assert result.missing == FIXTURE_MISSING
    assert result.checked == tuple(sorted(FIXTURE_MISSING + FIXTURE_PASSING))
    assert not set(FIXTURE_SKIPPED) & set(result.checked)


# --- 2. Idempotency --------------------------------------------------------------------------


def test_rerun_on_same_plan_file_is_identical(capsys):
    first_code = check_plan(str(FIXTURE))
    first_out = capsys.readouterr().out
    second_code = check_plan(str(FIXTURE))
    second_out = capsys.readouterr().out
    assert first_code == second_code == EXIT_MISSING_TAGS
    assert first_out == second_out
    assert first_out.count("aws_s3_bucket.scratch") == 1  # no duplicated output


def test_idempotency_key_ignores_json_formatting_and_key_order(tmp_path):
    data = json.loads(FIXTURE.read_text())
    reformatted = tmp_path / "plan.json"
    reformatted.write_text(json.dumps(data, indent=7, sort_keys=True))
    assert evaluate_plan(json.loads(reformatted.read_text())) == evaluate_plan(data)


def test_idempotency_key_changes_when_the_plan_changes():
    before = plan(rc("aws_s3_bucket.a", ["create"], {"tags": {}}))
    after = plan(rc("aws_s3_bucket.a", ["create"], TAGGED))
    assert evaluate_plan(before).idempotency_key != evaluate_plan(after).idempotency_key
    assert evaluate_plan(before).passed is False and evaluate_plan(after).passed is True


def test_duplicate_entries_are_reported_once():
    entry = rc("aws_s3_bucket.a", ["create"], {"tags": {}})
    assert evaluate_plan(plan(entry, entry)).missing == ("aws_s3_bucket.a",)


def test_findings_are_sorted_regardless_of_plan_order():
    a = rc("aws_s3_bucket.a", ["create"], {"tags": {}})
    b = rc("aws_s3_bucket.b", ["create"], {"tags": {}})
    assert evaluate_plan(plan(b, a)).missing == evaluate_plan(plan(a, b)).missing


# --- Docstring rules: which actions count ----------------------------------------------------


@pytest.mark.parametrize(
    "actions, flagged",
    [
        (["create"], True),
        (["update"], True),
        (["delete", "create"], True),  # replace
        (["create", "delete"], True),  # create_before_destroy replace
        (["no-op"], False),
        (["read"], False),
        (["delete"], False),
    ],
)
def test_actions(actions, flagged):
    result = evaluate_plan(plan(rc("aws_s3_bucket.a", actions, {"tags": {}})))
    assert (result.missing == ("aws_s3_bucket.a",)) is flagged


# --- Docstring rules: what is taggable and where tags are read -------------------------------


@pytest.mark.parametrize(
    "after, flagged",
    [
        ({"bucket": "b"}, False),  # no tags key -> not taggable
        (None, False),  # nothing after
        ({"tags": None}, True),
        ({"tags": {}}, True),
        ({"tags": {"tenant_id": "ten-001"}}, True),  # the wrong key
        ({"tags": {"landlord_account_id": ""}}, True),
        ({"tags": {"landlord_account_id": "  "}}, True),
        ({"tags": {"landlord_account_id": None}}, True),
        ({"tags": {"Landlord_Account_Id": "la-001"}}, True),  # exact key only (ASK.md #3)
        ({"tags": {"landlord_account_id": "la-001"}}, False),
        ({"tags": {}, "tags_all": {"landlord_account_id": "la-001"}}, False),  # default_tags
        ({"tags": {"landlord_account_id": "la-001"}, "tags_all": {}}, True),  # tags_all wins
        ({"tags": {"landlord_account_id": "la-001"}, "tags_all": None}, True),  # unknown (ASK #4)
    ],
)
def test_taggable_and_effective_tags(after, flagged):
    result = evaluate_plan(plan(rc("aws_s3_bucket.a", ["create"], after)))
    assert (result.missing == ("aws_s3_bucket.a",)) is flagged


def test_generic_not_tied_to_fixture_resource_types():
    result = evaluate_plan(
        plan(
            rc("aws_dynamodb_table.leases", ["create"], TAGGED),
            rc('module.q.aws_sqs_queue.events["la-002"]', ["update"], {"tags": {}}),
            rc("google_storage_bucket.x", ["create"], {"tags": None}),
        )
    )
    assert result.missing == ('google_storage_bucket.x', 'module.q.aws_sqs_queue.events["la-002"]')


# --- Exit codes and bad input ----------------------------------------------------------------


def test_all_tagged_plan_passes(tmp_path, capsys):
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(plan(rc("aws_s3_bucket.a", ["create"], TAGGED))))
    assert check_plan(str(path)) == EXIT_OK
    assert capsys.readouterr().out.startswith("PASS")


def test_plan_without_resource_changes_passes():
    assert evaluate_plan({"format_version": "1.2"}).passed


@pytest.mark.parametrize("content", ["not json", "[]", '{"resource_changes": {}}', '{"resource_changes": [1]}'])
def test_invalid_plan_is_an_error_not_a_pass(tmp_path, capsys, content):
    path = tmp_path / "plan.json"
    path.write_text(content)
    assert check_plan(str(path)) == EXIT_INVALID_PLAN
    assert "ERROR" in capsys.readouterr().err


def test_missing_file_is_an_error(tmp_path):
    assert check_plan(str(tmp_path / "nope.json")) == EXIT_INVALID_PLAN


def test_plan_error_raised_for_bad_structure():
    with pytest.raises(PlanError):
        evaluate_plan({"resource_changes": "oops"})

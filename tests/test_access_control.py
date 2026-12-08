"""
Write tests here proving:
  1. A PropertyManager scoped to la-001 (pm-001) is DENIED access to la-002's tenant's
     screening report (rep-002).
  2. The same PropertyManager (pm-001) IS allowed access to their own account's screening
     report (rep-001).

Use the `property_managers`, `properties`, `tenants`, and `screening_reports` fixtures from
conftest.py — don't re-invent the seed data here.
"""
import pytest

from app.access_control import can_access_screening_report
from app.models import Property, PropertyManager, ScreeningReport, Tenant


def by_id(records, record_id):
    return next(r for r in records if r.id == record_id)


@pytest.fixture
def check(properties, tenants):
    def _check(actor, report, *, props=None, tens=None):
        return can_access_screening_report(
            actor,
            report,
            properties=properties if props is None else props,
            tenants=tenants if tens is None else tens,
        )

    return _check


# --- Required by the assessment --------------------------------------------------------------


def test_pm_from_account_a_denied_report_under_account_b(check, property_managers, screening_reports):
    pm_001 = by_id(property_managers, "pm-001")  # la-001
    rep_002 = by_id(screening_reports, "rep-002")  # ten-002 -> prop-002 -> la-002
    assert check(pm_001, rep_002) is False


def test_pm_allowed_report_under_own_account(check, property_managers, screening_reports):
    pm_001 = by_id(property_managers, "pm-001")
    rep_001 = by_id(screening_reports, "rep-001")  # ten-001 -> prop-001 -> la-001
    assert check(pm_001, rep_001) is True


# --- The boundary is the landlord account, not the property or tenant ------------------------


def test_pm_allowed_report_under_another_property_of_same_account(
    check, property_managers, screening_reports
):
    pm_001 = by_id(property_managers, "pm-001")
    rep_003 = by_id(screening_reports, "rep-003")  # ten-003 -> prop-003 -> la-001
    assert check(pm_001, rep_003) is True


def test_denial_is_symmetric(check, property_managers, screening_reports):
    pm_002 = by_id(property_managers, "pm-002")  # la-002
    assert check(pm_002, by_id(screening_reports, "rep-001")) is False
    assert check(pm_002, by_id(screening_reports, "rep-003")) is False
    assert check(pm_002, by_id(screening_reports, "rep-002")) is True


# --- Fail closed (ASK.md #1, #2) -------------------------------------------------------------


def test_report_for_unknown_tenant_is_denied(check, property_managers):
    orphan = ScreeningReport(id="rep-x", tenant_id="ten-missing", ssn_last4="0000", credit_score=1)
    assert check(by_id(property_managers, "pm-001"), orphan) is False


def test_tenant_with_unknown_property_is_denied(check, property_managers, tenants):
    tenant = Tenant(id="ten-x", name="X", property_id="prop-missing")
    report = ScreeningReport(id="rep-x", tenant_id="ten-x", ssn_last4="0000", credit_score=1)
    assert check(by_id(property_managers, "pm-001"), report, tens=[*tenants, tenant]) is False


def test_ambiguous_tenant_id_is_denied(check, property_managers, screening_reports, tenants):
    # A second ten-001 pointing at la-002's property: we can't tell which is real, so deny.
    duplicate = Tenant(id="ten-001", name="Dup", property_id="prop-002")
    rep_001 = by_id(screening_reports, "rep-001")
    assert check(by_id(property_managers, "pm-001"), rep_001, tens=[*tenants, duplicate]) is False


def test_ambiguous_property_id_is_denied(check, property_managers, screening_reports, properties):
    duplicate = Property(id="prop-001", landlord_account_id="la-002", address="Dup")
    rep_001 = by_id(screening_reports, "rep-001")
    assert check(by_id(property_managers, "pm-001"), rep_001, props=[*properties, duplicate]) is False


@pytest.mark.parametrize("blank", ["", "   "])
def test_blank_account_never_matches_even_another_blank(check, blank):
    pm = PropertyManager(id="pm-x", name="X", landlord_account_id=blank)
    prop = Property(id="prop-x", landlord_account_id=blank, address="X")
    tenant = Tenant(id="ten-x", name="X", property_id="prop-x")
    report = ScreeningReport(id="rep-x", tenant_id="ten-x", ssn_last4="0000", credit_score=1)
    assert check(pm, report, props=[prop], tens=[tenant]) is False


def test_non_property_manager_actor_is_denied(check, landlord_accounts, screening_reports):
    # A LandlordAccount (or anything else) is not a PropertyManager -> out of scope -> deny.
    assert check(by_id(landlord_accounts, "la-001"), by_id(screening_reports, "rep-001")) is False


def test_empty_lookup_data_is_denied(check, property_managers, screening_reports):
    rep_001 = by_id(screening_reports, "rep-001")
    assert check(by_id(property_managers, "pm-001"), rep_001, props=[], tens=[]) is False

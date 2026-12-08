"""
B2, part 1 — implement can_access_screening_report().

Read README.md's domain model first. A ScreeningReport belongs to a Tenant, a Tenant belongs to
a Property, and a Property belongs to a LandlordAccount. A PropertyManager is scoped to exactly
one LandlordAccount.

Work out from that hierarchy which boundary actually gates access to a ScreeningReport.
"""
from app.models import PropertyManager, ScreeningReport, Property, Tenant


def can_access_screening_report(
    actor: PropertyManager,
    report: ScreeningReport,
    *,
    properties: list[Property],
    tenants: list[Tenant],
) -> bool:
    """
    actor: the PropertyManager requesting access
    report: the ScreeningReport they're trying to view
    properties: all known Property records
    tenants: all known Tenant records

    Return True if actor may view report, False otherwise. Fail closed — if anything needed to
    make this determination is missing (tenant not found, property not found), return False.
    """
    # Only the PropertyManager path is in scope (ASK.md #1); anything else is denied.
    if not isinstance(actor, PropertyManager) or not isinstance(report, ScreeningReport):
        return False

    tenant = _find_one(tenants, report.tenant_id)
    if tenant is None:
        return False
    prop = _find_one(properties, tenant.property_id)
    if prop is None:
        return False

    # The landlord account is the access boundary, not the tenant or property (README.md).
    # A blank ID never matches, not even another blank one (ASK.md #2).
    # IDs are compared exactly — no normalising, so " la-001" is not "la-001".
    actor_account = actor.landlord_account_id
    if not actor_account or not actor_account.strip():
        return False
    return actor_account == prop.landlord_account_id


def _find_one(records, record_id):
    """Return the single record with this ID, or None if it is missing or ambiguous."""
    if not record_id:
        return None
    matches = [r for r in records if r.id == record_id]
    return matches[0] if len(matches) == 1 else None

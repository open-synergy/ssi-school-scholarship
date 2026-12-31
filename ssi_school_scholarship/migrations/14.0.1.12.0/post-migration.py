# Copyright 2026 OpenSynergy Indonesia
# Copyright 2026 PT. Simetri Sinergi Indonesia
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
#
# Migration: 14.0.1.11.0 -> 14.0.1.12.0
#
# Changes: the stored scholarship figures of the enrollment payment
#          term now ignore awards that are not Open or Done and are
#          zero on cancelled or voided terms. Odoo only computes a
#          stored field for existing rows when its column is created,
#          so the existing columns (and the new Scholarship Reduction,
#          built from them) must be recomputed, followed by the
#          enrollment header fields that sum them.

import logging

from openupgradelib import openupgrade

_logger = logging.getLogger(__name__)

# Each tuple is recomputed and flushed before the next one, which
# reads it.
TERM_STAGES = (
    (
        "scholarship_amount",
        "scholarship_amount_deducted",
        "scholarship_amount_deducted_planned",
        "scholarship_amount_undeducted",
    ),
    ("scholarship_amount_reduction",),
)
ENROLLMENT_STAGES = (
    (
        "amount_scholarship_deducted",
        "amount_scholarship_undeducted",
        "amount_scholarship_deduction",
    ),
    ("amount_scholarship",),
)


def _recompute(records, names):
    """Recompute stored compute fields through the ORM queue.

    :param records: the records to recompute
    :param names: names of the stored compute fields
    :return: nothing; writes the new values to the database
    """
    for name in names:
        records.env.add_to_compute(records._fields[name], records)
    records.flush(list(names))
    _logger.info(
        "Recomputed %s on %s %s record(s).",
        ", ".join(names),
        len(records),
        records._name,
    )


def _get_deduction_breakdown_fields(records):
    """List the stored fields of the billing deduction breakdown.

    Recomputing through the queue does not mark dependent fields, so
    the breakdown built on the scholarship hooks is listed here.

    :param records: a recordset of the model to inspect
    :return: names of the stored fields computed by
        ``_compute_amount_deduction``; empty when the model has none
    """
    return tuple(
        name
        for name, field in records._fields.items()
        if field.store and field.compute == "_compute_amount_deduction"
    )


@openupgrade.migrate()
def migrate(env, version):
    """Recompute the stored scholarship figures of existing records.

    Payment terms come first because the enrollment header sums them.

    :param env: the migration environment
    :param version: the version being migrated from (unused)
    :return: nothing; updates payment term and enrollment rows
    """
    terms = env["school_enrollment_payment_term"].search([])
    enrollments = env["school_enrollment"].search([])
    for records, stages in (
        (terms, TERM_STAGES),
        (enrollments, ENROLLMENT_STAGES),
    ):
        for names in stages:
            _recompute(records, names)
        breakdown = _get_deduction_breakdown_fields(records)
        if breakdown:
            _recompute(records, breakdown)

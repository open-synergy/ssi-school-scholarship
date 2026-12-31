# Copyright 2027 OpenSynergy Indonesia
# Copyright 2027 PT. Simetri Sinergi Indonesia
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
# Migration: 14.0.1.12.1 -> 14.0.1.12.2

import logging

from openupgradelib import openupgrade

_logger = logging.getLogger(__name__)


@openupgrade.migrate()
def migrate(env, version):
    """Rebuild the stored Amount Realized of funding lines and sources.

    Both fields used to be fixed at zero, so the values stored for
    existing records are stale until recomputed.

    :param env: Odoo environment
    :param version: previously installed module version
    :return: nothing
    """
    for model_name in (
        "school_scholarship_award_funding",
        "school_scholarship_funding_source",
    ):
        records = env[model_name].with_context(active_test=False).search([])
        env.add_to_compute(records._fields["amount_realized"], records)
        records.flush(["amount_realized"])
        _logger.info(
            "Recomputed amount_realized on %s %s record(s).",
            len(records),
            model_name,
        )

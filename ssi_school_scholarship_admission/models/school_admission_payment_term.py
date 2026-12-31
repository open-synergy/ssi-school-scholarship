# Copyright 2026 OpenSynergy Indonesia
# Copyright 2026 PT. Simetri Sinergi Indonesia
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import _, api, fields, models
from odoo.exceptions import UserError

GROUP_VIEWER = "ssi_school_scholarship.school_scholarship_award_viewer_group"
EXCLUDED_TERM_STATES = ("cancelled", "voided")


class SchoolAdmissionPaymentTerm(models.Model):
    # Extension of the admission payment term: refuses deleting a
    # term that a scholarship award Schedule line refers to, shows
    # the scholarship deduction schedule of the term, and adds the
    # scholarship to the deduction hooks of the term. A cancelled or
    # voided term carries no scholarship at all.
    _name = "school_admission_payment_term"
    _inherit = [
        "school_admission_payment_term",
    ]

    scholarship_schedule_ids = fields.One2many(
        string="Scholarship Schedules",
        comodel_name="school_scholarship_award_schedule",
        inverse_name="admission_payment_term_id",
        readonly=True,
        groups=GROUP_VIEWER,
        help="Scholarship award schedule lines pinned to this payment "
        "term. Every scholarship on a payment term is a deduction "
        "(Fee Reduction); Cash benefits never refer to a payment "
        "term.",
    )
    scholarship_amount_reduction = fields.Monetary(
        string="Scholarship Reduction",
        currency_field="currency_id",
        compute="_compute_scholarship_amount_reduction",
        store=True,
        compute_sudo=True,
        groups=GROUP_VIEWER,
        help="Effective scholarship deduction of this payment term: "
        "Scholarship Deducted plus Scholarship Deduction Pending. "
        "Zero when the term is cancelled or voided.",
    )
    scholarship_amount = fields.Monetary(
        string="Scholarship Planned",
        currency_field="currency_id",
        compute="_compute_scholarship_amount",
        store=True,
        compute_sudo=True,
        groups=GROUP_VIEWER,
        help="Scholarship planned on this payment term: the sum of "
        "Amount Planned of its Scheduled and Realized schedule lines "
        "whose award is Open or Done. Zero when the term is cancelled "
        "or voided.",
    )
    scholarship_amount_deducted = fields.Monetary(
        string="Scholarship Deducted",
        currency_field="currency_id",
        compute="_compute_scholarship_amount_deducted",
        store=True,
        compute_sudo=True,
        groups=GROUP_VIEWER,
        help="Scholarship actually deducted from this payment term: "
        "the sum of Amount Realized of its Realized schedule lines "
        "whose award is Open or Done. Zero when the term is cancelled "
        "or voided.",
    )
    scholarship_amount_deducted_planned = fields.Monetary(
        string="Scholarship Deducted (Planned)",
        currency_field="currency_id",
        compute="_compute_scholarship_amount_deducted_planned",
        store=True,
        compute_sudo=True,
        groups=GROUP_VIEWER,
        help="Sum of Amount Planned of the Realized schedule lines "
        "whose award is Open or Done. Compare with Scholarship "
        "Deducted to see the difference between plan and actual "
        "deduction. Zero when the term is cancelled or voided.",
    )
    scholarship_amount_undeducted = fields.Monetary(
        string="Scholarship Deduction Pending",
        currency_field="currency_id",
        compute="_compute_scholarship_amount_undeducted",
        store=True,
        compute_sudo=True,
        groups=GROUP_VIEWER,
        help="Scholarship still waiting to be deducted from this "
        "payment term: the sum of Amount Planned of its Scheduled "
        "schedule lines whose award is Open or Done. Zero when the "
        "term is cancelled or voided.",
    )

    def _get_scholarship_schedules(self, states):
        """Return the schedule lines that count on this payment term.

        :param states: schedule line states to keep
        :return: lines in ``states`` whose award is Open or Done;
            empty when the term is cancelled or voided
        """
        self.ensure_one()
        if self.state in EXCLUDED_TERM_STATES:
            return self.env["school_scholarship_award_schedule"]
        return self.scholarship_schedule_ids.filtered(
            lambda line: line.state in states
            and line.award_id.state in ("open", "done")
        )

    @api.depends(
        "scholarship_amount_deducted",
        "scholarship_amount_undeducted",
    )
    def _compute_scholarship_amount_reduction(self):
        """Sum the deducted and the pending scholarship deduction.

        :return: nothing; assigns ``scholarship_amount_reduction``
        """
        for record in self:
            result = (
                record.scholarship_amount_deducted
                + record.scholarship_amount_undeducted
            )
            record.scholarship_amount_reduction = result

    @api.depends(
        "state",
        "scholarship_schedule_ids.state",
        "scholarship_schedule_ids.amount_planned",
        "scholarship_schedule_ids.award_id.state",
    )
    def _compute_scholarship_amount(self):
        """Sum the planned scholarship of this payment term.

        Counts Scheduled and Realized schedule lines; Skipped,
        Cancelled and Draft lines are not a live commitment.

        :return: nothing; assigns ``scholarship_amount``
        """
        for record in self:
            lines = record._get_scholarship_schedules(("scheduled", "realized"))
            result = sum(lines.mapped("amount_planned"))
            record.scholarship_amount = result

    @api.depends(
        "state",
        "scholarship_schedule_ids.state",
        "scholarship_schedule_ids.amount_realized",
        "scholarship_schedule_ids.award_id.state",
    )
    def _compute_scholarship_amount_deducted(self):
        """Sum the actual deduction of this payment term.

        :return: nothing; assigns ``scholarship_amount_deducted``
        """
        for record in self:
            lines = record._get_scholarship_schedules(("realized",))
            result = sum(lines.mapped("amount_realized"))
            record.scholarship_amount_deducted = result

    @api.depends(
        "state",
        "scholarship_schedule_ids.state",
        "scholarship_schedule_ids.amount_planned",
        "scholarship_schedule_ids.award_id.state",
    )
    def _compute_scholarship_amount_deducted_planned(self):
        """Sum the planned amount of the Realized schedule lines.

        :return: nothing; assigns
            ``scholarship_amount_deducted_planned``
        """
        for record in self:
            lines = record._get_scholarship_schedules(("realized",))
            result = sum(lines.mapped("amount_planned"))
            record.scholarship_amount_deducted_planned = result

    @api.depends(
        "state",
        "scholarship_schedule_ids.state",
        "scholarship_schedule_ids.amount_planned",
        "scholarship_schedule_ids.award_id.state",
    )
    def _compute_scholarship_amount_undeducted(self):
        """Sum the scholarship not yet deducted from this term.

        Counts Scheduled schedule lines only.

        :return: nothing; assigns ``scholarship_amount_undeducted``
        """
        for record in self:
            lines = record._get_scholarship_schedules(("scheduled",))
            result = sum(lines.mapped("amount_planned"))
            record.scholarship_amount_undeducted = result

    def _get_amount_deduction(self):
        """Add the scholarship reduction to the term deduction.

        Term level deduction hook of ``ssi_school``. It is not
        called as long as the installed ``ssi_school`` has no term
        hook, so the header override stays the active path until
        open-synergy/ssi-school#531.

        :return: total effective deduction including the scholarship
        :rtype: float
        """
        result = super()._get_amount_deduction()
        for record in self.sudo():
            result += record.scholarship_amount_reduction
        return result

    def _get_amount_deducted(self):
        """Add the scholarship already deducted to the term.

        Term level deduction hook of ``ssi_school``. It is not
        called as long as the installed ``ssi_school`` has no term
        hook, so the header override stays the active path until
        open-synergy/ssi-school#531.

        :return: deduction already reconciled including the scholarship
        :rtype: float
        """
        result = super()._get_amount_deducted()
        for record in self.sudo():
            result += record.scholarship_amount_deducted
        return result

    @api.depends(
        "scholarship_amount_reduction",
        "scholarship_amount_deducted",
    )
    def _compute_amount_deduction(self):
        """Recompute the term breakdown when the scholarship moves.

        The scholarship joins the breakdown through the hooks
        ``_get_amount_deduction`` and ``_get_amount_deducted``; this
        override only adds the dependencies.

        :return: nothing; see the base implementation
        """
        return super()._compute_amount_deduction()

    def _check_scholarship_award_reference(self):
        """Reject deleting a payment term referred to by an award.

        Looks for a scholarship award Schedule line pinned to one of
        these terms. The state of the award does not matter: the
        database foreign key is ``restrict`` regardless of state.

        :raises UserError: naming the first referring award and the
            payment term it refers to.
        :return: None
        """
        if not self.ids:
            return
        schedule = (
            self.env["school_scholarship_award_schedule"]
            .sudo()
            .search(
                [("admission_payment_term_id", "in", self.ids)],
                limit=1,
            )
        )
        if schedule:
            term = schedule.admission_payment_term_id
            error_message = (
                _(
                    """
Document Type: %s
Context: Delete admission payment term
Database ID: %s
Problem: Payment term '%s' is referenced by scholarship award '%s'
Solution: Cancel the scholarship award before deleting its payment terms
"""
                )
                % (
                    self._description,
                    term.id,
                    term.display_name,
                    schedule.award_id.display_name,
                )
            )
            raise UserError(error_message)

    def unlink(self):
        """Refuse deleting payment terms referred to by an award.

        Guarding ``unlink`` (rather than the Compute Payment button)
        covers Compute Payment, the Copy Payment Term wizard, and
        manual deletion of a row in a single place.

        :raises UserError: when an award Schedule line refers to a
            deleted term.
        :return: ``True``
        """
        self._check_scholarship_award_reference()
        return super().unlink()

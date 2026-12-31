# Copyright 2026 OpenSynergy Indonesia
# Copyright 2026 PT. Simetri Sinergi Indonesia
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.osv import expression


class SchoolScholarshipLetter(models.Model):
    """
    Represents one letter related to a scholarship award (award letter,
    agreement, revocation letter, or renewal letter).
    Only the letter's metadata is recorded here — the physical file
    (a scan of the signed letter, for instance) is attached on this
    record's own chatter, via ``mail.thread``, rather than stored as
    a Binary field.
    """

    _name = "school_scholarship_letter"
    _inherit = [
        "mail.thread",
        "mail.activity.mixin",
    ]
    _description = "School Scholarship Letter"
    _order = "date desc, id desc"

    award_id = fields.Many2one(
        string="Award",
        comodel_name="school_scholarship_award",
        required=True,
        ondelete="cascade",
        help="Scholarship award this letter belongs to.",
    )
    letter_type = fields.Selection(
        string="Letter Type",
        selection=[
            ("award_letter", "Award Letter"),
            ("agreement", "Agreement"),
            ("revocation", "Revocation Letter"),
            ("renewal", "Renewal Letter"),
        ],
        required=True,
        help="Kind of letter this record represents.",
    )
    date = fields.Date(
        string="Date",
        required=True,
        help="Date the letter was issued.",
    )
    date_signed = fields.Date(
        string="Date Signed",
        help="Date the letter was signed, if already signed.",
    )
    signed_by = fields.Char(
        string="Signed By",
        help="Name of the person who signed the letter.",
    )
    note = fields.Text(
        string="Note",
        help="Free-form note about this letter.",
    )

    def name_get(self):
        """Name a letter after its award, letter type, and date.

        :return: list of ``(id, display name)`` pairs
        """
        labels = dict(self._fields["letter_type"]._description_selection(self.env))
        result = []
        for record in self:
            name = "%s - %s (%s)" % (
                record.award_id.name or "/",
                labels.get(record.letter_type),
                fields.Date.to_string(record.date),
            )
            result.append((record.id, name))
        return result

    @api.model
    def _name_search(
        self, name, args=None, operator="ilike", limit=100, name_get_uid=None
    ):
        """Search letters by the name of their award.

        :param name: the text typed by the user
        :param args: additional domain to restrict the search
        :param operator: the comparison operator
        :param limit: maximum number of records returned
        :param name_get_uid: user used for the access rights check
        :return: matching record ids
        """
        if not name or operator in expression.NEGATIVE_TERM_OPERATORS:
            return super()._name_search(
                name,
                args=args,
                operator=operator,
                limit=limit,
                name_get_uid=name_get_uid,
            )
        domain = [("award_id.name", operator, name)]
        return self._search(
            expression.AND([domain, args or []]),
            limit=limit,
            access_rights_uid=name_get_uid,
        )

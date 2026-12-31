# Copyright 2027 OpenSynergy Indonesia
# Copyright 2027 PT. Simetri Sinergi Indonesia
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo_yaml_test import YamlTransactionCase

from odoo.tests import tagged


@tagged("post_install", "-at_install")
class TestSchoolScholarshipDisplayName(YamlTransactionCase):
    """Tests for the display name and name search of the models
    without a ``name`` field.

    Pure Python -- trigger P1 (L-01, L-02: a ``call`` step in
    ``odoo-yaml-test`` discards a method's return value, so neither
    ``name_get`` nor ``name_search`` can be asserted from YAML).
    """

    def setUp(self):
        """Build one scope line, one funding line, and one letter."""
        super().setUp()
        grade_type = self.env["school_grade_type"].create(
            {"name": "DN Grade Type", "code": "DNGT"}
        )
        school = self.env["school"].create(
            {"name": "DN School", "code": "DNSC", "grade_type_id": grade_type.id}
        )
        academic_year = self.env["school_academic_year"].create(
            {
                "name": "DN Academic Year",
                "code": "DNAY",
                "date_start": "2026-07-01",
                "date_end": "2027-06-30",
            }
        )
        academic_term = self.env["school_academic_term"].create(
            {
                "name": "DN Term",
                "code": "DNTM",
                "date_start": "2026-07-01",
                "date_end": "2026-12-31",
                "year_id": academic_year.id,
            }
        )
        grade = self.env["school_grade"].create(
            {"name": "DN Grade", "code": "DNGR", "type_id": grade_type.id}
        )
        grade_class = self.env["school_grade_class"].create(
            {
                "name": "DN Class",
                "code": "DNCL",
                "school_id": school.id,
                "grade_id": grade.id,
            }
        )
        contact = self.env["res.partner"].create({"name": "DN Contact"})
        student = self.env["school_student"].create(
            {
                "name": "DN Student",
                "code": "DNST",
                "contact_id": contact.id,
                "school_id": school.id,
            }
        )
        enrollment = self.env["school_enrollment"].create(
            {
                "academic_year_id": academic_year.id,
                "academic_term_id": academic_term.id,
                "school_id": school.id,
                "grade_id": grade.id,
                "grade_class_id": grade_class.id,
                "student_id": student.id,
            }
        )
        product = self.env["product.product"].create(
            {"name": "DN Product", "type": "service"}
        )
        journal = self.env["account.journal"].create(
            {"name": "DN Journal", "code": "JDN", "type": "sale"}
        )
        discount_account = self.env["account.account"].create(
            {
                "name": "DN Discount Account",
                "code": "DNDA",
                "user_type_id": self.env.ref("account.data_account_type_revenue").id,
                "reconcile": False,
            }
        )
        analytic = self.env["account.analytic.account"].create({"name": "DN Analytic"})
        funding_source = self.env["school_scholarship_funding_source"].create(
            {
                "name": "DN Funding Source",
                "code": "DNFS",
                "analytic_account_id": analytic.id,
            }
        )
        scholarship_type = self.env["school_scholarship_type"].create(
            {
                "name": "DN Type",
                "code": "DNTY",
                "deduction_journal_id": journal.id,
                "discount_account_id": discount_account.id,
            }
        )
        program = self.env["school_scholarship_program"].create(
            {
                "name": "DN Program",
                "code": "DNPRG",
                "type_id": scholarship_type.id,
                "school_id": school.id,
                "academic_year_id": academic_year.id,
                "funding_source_ids": [(6, 0, funding_source.ids)],
                "deduction_journal_id": journal.id,
                "discount_account_id": discount_account.id,
                "scope_ids": [
                    (
                        0,
                        0,
                        {
                            "scope_basis": "product",
                            "product_id": product.id,
                            "benefit_type": "fee_reduction",
                            "computation": "percentage",
                            "percentage": 40.0,
                        },
                    )
                ],
            }
        )
        award = self.env["school_scholarship_award"].create(
            {
                "name": "DN-AWARD-001",
                "program_id": program.id,
                "student_id": student.id,
                "enrollment_id": enrollment.id,
                "date_start": "2026-07-01",
                "date_end": "2026-12-31",
                "funding_ids": [
                    (
                        0,
                        0,
                        {
                            "funding_source_id": funding_source.id,
                            "percentage": 100.0,
                        },
                    )
                ],
            }
        )
        self.scope = program.scope_ids
        self.funding = award.funding_ids
        self.letter = self.env["school_scholarship_letter"].create(
            {
                "award_id": award.id,
                "letter_type": "award_letter",
                "date": "2026-07-15",
            }
        )

    def _search_ids(self, model, term):
        """Return the ids ``name_search`` finds for a term.

        :param model: technical name of the searched model
        :param term: text to search for
        :return: list of record ids
        """
        return [item[0] for item in self.env[model].name_search(term)]

    def test_funding_line_name(self):
        """A funding line is named and found by source or award.

        P1 (L-01): the return value of ``name_get`` and ``name_search``.
        """
        model = "school_scholarship_award_funding"
        self.assertEqual(self.funding.name_get()[0][1], "DN Funding Source (100%)")
        self.assertIn(self.funding.id, self._search_ids(model, "DN-AWARD-001"))
        self.assertIn(self.funding.id, self._search_ids(model, "DN Funding"))
        self.assertNotIn(self.funding.id, self._search_ids(model, "ZZ-NOPE"))

    def test_letter_name(self):
        """A letter is named and found by its award.

        P1 (L-01): the return value of ``name_get`` and ``name_search``.
        """
        model = "school_scholarship_letter"
        self.assertEqual(
            self.letter.name_get()[0][1], "DN-AWARD-001 - Award Letter (2026-07-15)"
        )
        self.assertIn(self.letter.id, self._search_ids(model, "DN-AWARD-001"))
        self.assertNotIn(self.letter.id, self._search_ids(model, "ZZ-NOPE"))

    def test_scope_line_name(self):
        """A scope line is named and found by program or target.

        P1 (L-01): the return value of ``name_get`` and ``name_search``.
        """
        model = "school_scholarship_program_scope"
        self.assertEqual(self.scope.name_get()[0][1], "DN Program - DN Product")
        self.assertIn(self.scope.id, self._search_ids(model, "DN Program"))
        self.assertIn(self.scope.id, self._search_ids(model, "DN Product"))
        self.assertNotIn(self.scope.id, self._search_ids(model, "ZZ-NOPE"))

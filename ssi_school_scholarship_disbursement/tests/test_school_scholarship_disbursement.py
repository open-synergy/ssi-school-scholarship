# Copyright 2026 OpenSynergy Indonesia
# Copyright 2026 PT. Simetri Sinergi Indonesia
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from unittest import mock

from odoo_yaml_test import YamlTransactionCase

from odoo.tests import tagged


@tagged("post_install", "-at_install")
class TestSchoolScholarshipDisbursement(YamlTransactionCase):
    """Scenario tests for ``school_scholarship_disbursement``."""

    def test_school_scholarship_disbursement(self):
        """Run the compute, workflow, reconcile, and negative path
        scenarios.

        :return: nothing
        """
        self.run_yaml_scenario("test_data_school_scholarship_disbursement.yaml")

    def test_get_due_cash_schedule_filters_fee_reduction(self):
        """``_get_due_cash_schedule`` must return only Cash lines.

        Built directly in Python (P1: nilai balik method; L-01/L-02,
        odoo-development-unit-test references/python-escape-hatch.md)
        because ``action: call`` in the YAML DSL discards a method's
        return value, and this method's return value -- which of two
        Schedule lines it selected -- is exactly what is under test.
        The Award carries one Fee Reduction Benefit line (its own
        Schedule line requires a Payment Term) and one Cash Benefit
        line (its own Schedule line must not carry one), both
        ``scheduled``.
        """
        grade_type = self.env["school_grade_type"].create(
            {"name": "E1 Grade Type", "code": "E1GT"}
        )
        school = self.env["school"].create(
            {
                "name": "E1 School",
                "code": "E1SC",
                "grade_type_id": grade_type.id,
            }
        )
        academic_year = self.env["school_academic_year"].create(
            {
                "name": "E1 Academic Year",
                "code": "E1AY",
                "date_start": "2026-07-01",
                "date_end": "2027-06-30",
            }
        )
        academic_term = self.env["school_academic_term"].create(
            {
                "name": "E1 Term",
                "code": "E1TM",
                "date_start": "2026-07-01",
                "date_end": "2026-12-31",
                "year_id": academic_year.id,
            }
        )
        grade = self.env["school_grade"].create(
            {"name": "E1 Grade", "code": "E1GR", "type_id": grade_type.id}
        )
        grade_class = self.env["school_grade_class"].create(
            {
                "name": "E1 Class",
                "code": "E1CL",
                "school_id": school.id,
                "grade_id": grade.id,
            }
        )
        contact = self.env["res.partner"].create({"name": "E1 Contact"})
        student = self.env["school_student"].create(
            {
                "name": "E1 Student",
                "code": "E1ST",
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
        analytic_account = self.env["account.analytic.account"].create(
            {"name": "E1 Analytic"}
        )
        funding_source = self.env["school_scholarship_funding_source"].create(
            {
                "name": "E1 Funding Source",
                "code": "E1FS",
                "analytic_account_id": analytic_account.id,
            }
        )
        product = self.env["product.product"].create(
            {"name": "E1 Product", "type": "service"}
        )
        deduction_journal = self.env["account.journal"].create(
            {"name": "E1 Deduction Journal", "code": "E1DJ", "type": "sale"}
        )
        account_type_income = self.env.ref("account.data_account_type_revenue")
        discount_account = self.env["account.account"].create(
            {
                "name": "E1 Discount Account",
                "code": "E1DA",
                "user_type_id": account_type_income.id,
                "reconcile": False,
            }
        )
        scholarship_type = self.env["school_scholarship_type"].create(
            {
                "name": "E1 Type",
                "code": "E1TY",
                "deduction_journal_id": deduction_journal.id,
                "discount_account_id": discount_account.id,
            }
        )
        program = self.env["school_scholarship_program"].create(
            {
                "name": "E1 Program",
                "code": "E1PRG",
                "type_id": scholarship_type.id,
                "school_id": school.id,
                "academic_year_id": academic_year.id,
                "funding_source_ids": [(6, 0, [funding_source.id])],
                "deduction_journal_id": deduction_journal.id,
                "discount_account_id": discount_account.id,
                "scope_ids": [
                    (
                        0,
                        0,
                        {
                            "scope_basis": "product",
                            "product_id": product.id,
                            "benefit_type": "cash",
                            "computation": "fixed",
                            "amount_fixed": 100000.0,
                        },
                    )
                ],
            }
        )
        award = self.env["school_scholarship_award"].create(
            {
                "program_id": program.id,
                "student_id": student.id,
                "enrollment_id": enrollment.id,
                "date_start": "2026-07-01",
                "date_end": "2026-12-31",
                "benefit_ids": [
                    (
                        0,
                        0,
                        {
                            "name": "E1 Fee Reduction Benefit",
                            "product_id": product.id,
                            "benefit_type": "fee_reduction",
                            "computation": "fixed",
                            "amount_fixed": 100000.0,
                            "periodicity": "per_payment_term",
                        },
                    ),
                    (
                        0,
                        0,
                        {
                            "name": "E1 Cash Benefit",
                            "product_id": product.id,
                            "benefit_type": "cash",
                            "computation": "fixed",
                            "amount_fixed": 500000.0,
                            "periodicity": "one_time",
                        },
                    ),
                ],
            }
        )
        fee_reduction_benefit = award.benefit_ids.filtered(
            lambda benefit: benefit.benefit_type == "fee_reduction"
        )
        cash_benefit = award.benefit_ids.filtered(
            lambda benefit: benefit.benefit_type == "cash"
        )
        payment_term = self.env["school_enrollment_payment_term"].create(
            {
                "enrollment_id": enrollment.id,
                "name": "E1 Payment Term",
                "sequence": 5,
            }
        )
        fee_reduction_schedule = self.env["school_scholarship_award_schedule"].create(
            {
                "benefit_id": fee_reduction_benefit.id,
                "payment_term_id": payment_term.id,
                "date": "2026-08-01",
                "state": "scheduled",
            }
        )
        cash_schedule = self.env["school_scholarship_award_schedule"].create(
            {
                "benefit_id": cash_benefit.id,
                "date": "2026-08-01",
                "state": "scheduled",
            }
        )

        result = award._get_due_cash_schedule()

        self.assertEqual(result, cash_schedule)
        self.assertNotIn(fee_reduction_schedule, result)

    def test_insert_form_element_view_element_disabled(self):
        """``_insert_form_element`` must skip the statusbar
        reconfiguration when ``_automatically_insert_view_element``
        is falsy.

        That attribute is a hardcoded ``True`` class constant on this
        model (mirroring the toggle ``mixin.transaction`` itself
        defaults to ``False``), so no business flow can ever reach
        the ``False`` branch on this concrete model -- exercised
        directly with ``mock.patch.object`` instead (P6: mock/patch;
        L-15, odoo-development-unit-test
        references/python-escape-hatch.md).
        """
        disbursement = self.env["school_scholarship_disbursement"]
        view_arch = "<form><header/></form>"
        with mock.patch.object(
            type(disbursement), "_automatically_insert_view_element", False
        ):
            result = disbursement._insert_form_element(view_arch)
        self.assertEqual(result, view_arch)

    def test_action_open_create_due_disbursement_wizard_returns_action(self):
        """Assert the action dict returned for an Award meeting policy.

        Built directly in Python (P1: nilai balik method; L-01/L-02,
        odoo-development-unit-test references/python-escape-hatch.md)
        because ``action: call`` in the YAML DSL discards a method's
        return value, and the "actual" side of every YAML assert is
        always a dotted ``getattr`` on a record, never a bare dict --
        this method's return value -- an ``ir.actions.act_window``
        dict targeting ``new`` with every selected Award id in
        ``context['active_ids']`` -- is exactly what is under test.
        Both Awards are confirmed and approved to Open first, so each
        passes its own ``create_disbursement_ok`` policy check for
        real -- the negative (policy-failing) path is exercised
        separately in YAML. Called on two Awards at once, mirroring
        the multi-select entry point from the Awards list view.
        """
        admin = self.env.ref("base.user_admin")
        grade_type = self.env["school_grade_type"].create(
            {"name": "P1 Grade Type", "code": "P1GT"}
        )
        school = self.env["school"].create(
            {
                "name": "P1 School",
                "code": "P1SC",
                "grade_type_id": grade_type.id,
            }
        )
        academic_year = self.env["school_academic_year"].create(
            {
                "name": "P1 Academic Year",
                "code": "P1AY",
                "date_start": "2026-07-01",
                "date_end": "2027-06-30",
            }
        )
        academic_term = self.env["school_academic_term"].create(
            {
                "name": "P1 Term",
                "code": "P1TM",
                "date_start": "2026-07-01",
                "date_end": "2026-12-31",
                "year_id": academic_year.id,
            }
        )
        grade = self.env["school_grade"].create(
            {"name": "P1 Grade", "code": "P1GR", "type_id": grade_type.id}
        )
        grade_class = self.env["school_grade_class"].create(
            {
                "name": "P1 Class",
                "code": "P1CL",
                "school_id": school.id,
                "grade_id": grade.id,
            }
        )
        contact_1 = self.env["res.partner"].create({"name": "P1 Contact A"})
        contact_2 = self.env["res.partner"].create({"name": "P1 Contact B"})
        student_1 = self.env["school_student"].create(
            {
                "name": "P1 Student A",
                "code": "P1STA",
                "contact_id": contact_1.id,
                "school_id": school.id,
            }
        )
        student_2 = self.env["school_student"].create(
            {
                "name": "P1 Student B",
                "code": "P1STB",
                "contact_id": contact_2.id,
                "school_id": school.id,
            }
        )
        enrollment_1 = self.env["school_enrollment"].create(
            {
                "academic_year_id": academic_year.id,
                "academic_term_id": academic_term.id,
                "school_id": school.id,
                "grade_id": grade.id,
                "grade_class_id": grade_class.id,
                "student_id": student_1.id,
            }
        )
        enrollment_2 = self.env["school_enrollment"].create(
            {
                "academic_year_id": academic_year.id,
                "academic_term_id": academic_term.id,
                "school_id": school.id,
                "grade_id": grade.id,
                "grade_class_id": grade_class.id,
                "student_id": student_2.id,
            }
        )
        analytic_account = self.env["account.analytic.account"].create(
            {"name": "P1 Analytic"}
        )
        funding_source = self.env["school_scholarship_funding_source"].create(
            {
                "name": "P1 Funding Source",
                "code": "P1FS",
                "analytic_account_id": analytic_account.id,
            }
        )
        product = self.env["product.product"].create(
            {"name": "P1 Product", "type": "service"}
        )
        deduction_journal = self.env["account.journal"].create(
            {"name": "P1 Deduction Journal", "code": "P1DJ", "type": "sale"}
        )
        account_type_income = self.env.ref("account.data_account_type_revenue")
        discount_account = self.env["account.account"].create(
            {
                "name": "P1 Discount Account",
                "code": "P1DA",
                "user_type_id": account_type_income.id,
                "reconcile": False,
            }
        )
        scholarship_type = self.env["school_scholarship_type"].create(
            {
                "name": "P1 Type",
                "code": "P1TY",
                "deduction_journal_id": deduction_journal.id,
                "discount_account_id": discount_account.id,
            }
        )
        program = self.env["school_scholarship_program"].create(
            {
                "name": "P1 Program",
                "code": "P1PRG",
                "type_id": scholarship_type.id,
                "school_id": school.id,
                "academic_year_id": academic_year.id,
                "funding_source_ids": [(6, 0, [funding_source.id])],
                "deduction_journal_id": deduction_journal.id,
                "discount_account_id": discount_account.id,
                "scope_ids": [
                    (
                        0,
                        0,
                        {
                            "scope_basis": "product",
                            "product_id": product.id,
                            "benefit_type": "cash",
                            "computation": "fixed",
                            "amount_fixed": 100000.0,
                        },
                    )
                ],
            }
        )
        # A Benefit line is required for ``action_confirm`` to succeed
        # (``_10_check_benefit_line``, ssi_school_scholarship); its
        # own Schedule generation is exercised elsewhere -- here it
        # only needs to exist so Confirm/Approve can be reached.
        award_1 = self.env["school_scholarship_award"].create(
            {
                "program_id": program.id,
                "student_id": student_1.id,
                "enrollment_id": enrollment_1.id,
                "date_start": "2026-07-01",
                "date_end": "2026-12-31",
                "benefit_ids": [
                    (
                        0,
                        0,
                        {
                            "name": "P1 Benefit A",
                            "product_id": product.id,
                            "benefit_type": "cash",
                            "computation": "fixed",
                            "amount_fixed": 100000.0,
                            "periodicity": "one_time",
                        },
                    )
                ],
            }
        )
        award_2 = self.env["school_scholarship_award"].create(
            {
                "program_id": program.id,
                "student_id": student_2.id,
                "enrollment_id": enrollment_2.id,
                "date_start": "2026-07-01",
                "date_end": "2026-12-31",
                "benefit_ids": [
                    (
                        0,
                        0,
                        {
                            "name": "P1 Benefit B",
                            "product_id": product.id,
                            "benefit_type": "cash",
                            "computation": "fixed",
                            "amount_fixed": 100000.0,
                            "periodicity": "one_time",
                        },
                    )
                ],
            }
        )
        awards = award_1 | award_2

        # Reach Open, the state the ``create_disbursement_ok`` policy
        # detail (ssi_school_scholarship_disbursement/policy_template/
        # school_scholarship_award.xml) restricts its grant to, so the
        # call below exercises the real policy check -- not a bypass.
        awards.action_confirm()
        awards.invalidate_cache()
        awards.with_user(admin).action_approve_approval()
        awards.invalidate_cache()

        action = awards.action_open_create_due_disbursement_wizard()

        self.assertEqual(action["res_model"], "create_due_scholarship_disbursement")
        self.assertEqual(action["type"], "ir.actions.act_window")
        self.assertEqual(action["target"], "new")
        self.assertEqual(action["context"]["active_model"], "school_scholarship_award")
        self.assertEqual(set(action["context"]["active_ids"]), {award_1.id, award_2.id})

    def test_payment_link_display_name_and_search(self):
        """Assert a payment link is named and searchable.

        Built directly in Python (P1: nilai balik method; L-01/L-02,
        odoo-development-unit-test references/python-escape-hatch.md)
        because ``action: call`` in the YAML DSL discards a method's
        return value, and the return values of ``name_get`` and
        ``name_search`` are exactly what is under test.
        """
        grade_type = self.env["school_grade_type"].create(
            {"name": "PL Grade Type", "code": "PLGT"}
        )
        school = self.env["school"].create(
            {
                "name": "PL School",
                "code": "PLSC",
                "grade_type_id": grade_type.id,
            }
        )
        academic_year = self.env["school_academic_year"].create(
            {
                "name": "PL Academic Year",
                "code": "PLAY",
                "date_start": "2026-07-01",
                "date_end": "2027-06-30",
            }
        )
        academic_term = self.env["school_academic_term"].create(
            {
                "name": "PL Term",
                "code": "PLTM",
                "date_start": "2026-07-01",
                "date_end": "2026-12-31",
                "year_id": academic_year.id,
            }
        )
        grade = self.env["school_grade"].create(
            {"name": "PL Grade", "code": "PLGR", "type_id": grade_type.id}
        )
        grade_class = self.env["school_grade_class"].create(
            {
                "name": "PL Class",
                "code": "PLCL",
                "school_id": school.id,
                "grade_id": grade.id,
            }
        )
        contact = self.env["res.partner"].create({"name": "PL Contact"})
        student = self.env["school_student"].create(
            {
                "name": "PL Student",
                "code": "PLST",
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
        analytic_account = self.env["account.analytic.account"].create(
            {"name": "PL Analytic"}
        )
        funding_source = self.env["school_scholarship_funding_source"].create(
            {
                "name": "PL Funding Source",
                "code": "PLFS",
                "analytic_account_id": analytic_account.id,
            }
        )
        product = self.env["product.product"].create(
            {"name": "PL Product", "type": "service"}
        )
        deduction_journal = self.env["account.journal"].create(
            {"name": "PL Deduction Journal", "code": "PLDJ", "type": "sale"}
        )
        account_type_income = self.env.ref("account.data_account_type_revenue")
        discount_account = self.env["account.account"].create(
            {
                "name": "PL Discount Account",
                "code": "PLDA",
                "user_type_id": account_type_income.id,
                "reconcile": False,
            }
        )
        scholarship_type = self.env["school_scholarship_type"].create(
            {
                "name": "PL Type",
                "code": "PLTY",
                "deduction_journal_id": deduction_journal.id,
                "discount_account_id": discount_account.id,
            }
        )
        program = self.env["school_scholarship_program"].create(
            {
                "name": "PL Program",
                "code": "PLPRG",
                "type_id": scholarship_type.id,
                "school_id": school.id,
                "academic_year_id": academic_year.id,
                "funding_source_ids": [(6, 0, [funding_source.id])],
                "deduction_journal_id": deduction_journal.id,
                "discount_account_id": discount_account.id,
                "scope_ids": [
                    (
                        0,
                        0,
                        {
                            "scope_basis": "product",
                            "product_id": product.id,
                            "benefit_type": "cash",
                            "computation": "fixed",
                            "amount_fixed": 100000.0,
                        },
                    )
                ],
            }
        )
        award = self.env["school_scholarship_award"].create(
            {
                "program_id": program.id,
                "student_id": student.id,
                "enrollment_id": enrollment.id,
                "date_start": "2026-07-01",
                "date_end": "2026-12-31",
            }
        )
        cash_journal = self.env["account.journal"].create(
            {"name": "PL Cash Journal", "code": "PLCJ", "type": "cash"}
        )
        payable_account = self.env["account.account"].create(
            {
                "name": "PL Payable Account",
                "code": "PLPA",
                "user_type_id": self.env.ref("account.data_account_type_payable").id,
                "reconcile": True,
            }
        )
        disbursement = self.env["school_scholarship_disbursement"].create(
            {
                "name": "PL-DISBURSEMENT-0001",
                "award_id": award.id,
                "date": "2026-08-05",
                "date_due": "2026-08-10",
                "journal_id": cash_journal.id,
                "payable_account_id": payable_account.id,
                "payment_method": "cash",
            }
        )
        payment = self.env["account.payment"].create(
            {
                "payment_type": "outbound",
                "partner_type": "supplier",
                "partner_id": contact.id,
                "amount": 100000.0,
                "date": "2026-08-20",
                "journal_id": cash_journal.id,
                "payment_method_id": self.env.ref(
                    "account.account_payment_method_manual_out"
                ).id,
                "destination_account_id": payable_account.id,
            }
        )
        payment.action_post()
        link = self.env["school_scholarship_payment_link"].create(
            {"disbursement_id": disbursement.id, "payment_id": payment.id}
        )
        link_model = self.env["school_scholarship_payment_link"]

        self.assertEqual(
            link.name_get(),
            [(link.id, "PL-DISBURSEMENT-0001 - %s" % payment.name)],
        )
        found = link_model.name_search("PL-DISBURSEMENT-0001")
        self.assertIn(link.id, [item[0] for item in found])
        found = link_model.name_search(payment.name)
        self.assertIn(link.id, [item[0] for item in found])
        not_found = link_model.name_search("zz-no-such-link-7f3a9c")
        self.assertNotIn(link.id, [item[0] for item in not_found])

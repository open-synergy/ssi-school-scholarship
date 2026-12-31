# Copyright 2026 OpenSynergy Indonesia
# Copyright 2026 PT. Simetri Sinergi Indonesia
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo_yaml_test import YamlTransactionCase

from odoo.tests import tagged


@tagged("post_install", "-at_install")
class TestSchoolScholarshipDeductionAllocationAmount(YamlTransactionCase):
    """Scenario tests for the per-invoice allocation and journal rules."""

    def test_school_scholarship_deduction_allocation_amount(self):
        """Run the allocation amount, journal, and label scenarios.

        Covers the per-invoice amount rejection, the bank and cash
        journal rejections, the exact partial reconciliation of each
        invoice, its reversal on cancel, and the settlement labels.
        """
        self.run_yaml_scenario(
            "test_data_school_scholarship_deduction_allocation_amount.yaml"
        )

    def test_allocation_and_recognition_line_display_names(self):
        """Check the display names and name search of both line models.

        Python is used because the return values of ``name_get`` and
        ``name_search`` are discarded by the YAML DSL (P1: nilai balik
        method; L-01, odoo-development-unit-test
        references/python-escape-hatch.md). The fixtures are the ones
        created by the YAML scenario.
        """
        self.run_yaml_scenario(
            "test_data_school_scholarship_deduction_allocation_amount.yaml"
        )
        allocation = self.env["school_scholarship_deduction_allocation"].search(
            [("customer_invoice_id.partner_id.name", "=", "AM Contact")], limit=1
        )
        deduction = allocation.deduction_id
        deduction.write({"name": "AM-DED-NAME"})
        invoice_name = allocation.customer_invoice_id.name
        self.assertEqual(
            allocation.name_get(),
            [(allocation.id, "AM-DED-NAME - %s" % invoice_name)],
        )
        self._assert_name_search(allocation, "AM-DED-NAME")

        recognition = self.env["school_scholarship_deduction_recognition"].create(
            {
                "deduction_id": deduction.id,
                "date": deduction.date,
                "amount": 1.0,
                "journal_id": deduction.journal_id.id,
            }
        )
        recognition.write({"name": "AM-REC-NAME"})
        line = self.env["school_scholarship_deduction_recognition_line"].create(
            {
                "recognition_id": recognition.id,
                "deduction_line_id": deduction.line_ids[0].id,
                "amount": 1.0,
            }
        )
        self.assertEqual(
            line.name_get(),
            [(line.id, "AM-REC-NAME - %s" % deduction.line_ids[0].name)],
        )
        self._assert_name_search(line, "AM-REC-NAME")

    def _assert_name_search(self, record, term):
        """Assert that ``name_search`` finds ``record`` by ``term``.

        :param record: the record expected in the result
        :param term: a parent name the record is found by
        """
        model = self.env[record._name]
        found = [res[0] for res in model.name_search(term)]
        self.assertIn(record.id, found)
        self.assertEqual(model.name_search("no-such-name-zzz"), [])
        self.assertTrue(model.name_search(""))
        negative = model.name_search(term, operator="not ilike")
        self.assertIn(record.id, [res[0] for res in negative])

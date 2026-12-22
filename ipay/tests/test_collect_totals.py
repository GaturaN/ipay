import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import today

from ipay.www import collect_payments as cp

UNPAID = {"docstatus": 1, "is_return": 0, "outstanding_amount": [">", 0]}


class TestOutstandingTotal(FrappeTestCase):
    def test_the_header_owes_what_todays_unpaid_invoices_still_owe(self):
        owed = frappe.get_all("Sales Invoice", filters={**UNPAID, "posting_date": today()},
                              pluck="outstanding_amount")
        stats = cp.collection_stats(all_terms=1)
        self.assertAlmostEqual(stats["outstanding_today"], sum(owed), places=6)

    def test_the_total_counts_only_the_invoices_it_names(self):
        named = frappe.get_all("Sales Invoice", filters=UNPAID, pluck="name", limit=5) or ["__none__"]
        owed = frappe.get_all("Sales Invoice", filters={"name": ["in", named]}, pluck="outstanding_amount")
        self.assertAlmostEqual(cp._sum_outstanding({"name": ["in", named]}), sum(owed), places=6)

    def test_a_draft_a_cancelled_or_a_return_invoice_is_never_counted(self):
        excluded = frappe.get_all("Sales Invoice", filters={"outstanding_amount": [">", 0]},
                                  or_filters={"docstatus": ["!=", 1], "is_return": 1},
                                  pluck="name", limit=20)
        if not excluded:
            self.skipTest("this site has no draft, cancelled or return invoice still owing")
        self.assertEqual(cp._sum_outstanding({"name": ["in", excluded]}), 0)

    def test_nothing_left_to_collect_totals_zero(self):
        self.assertEqual(cp._sum_outstanding({"name": ["in", ["__none__"]]}), 0)

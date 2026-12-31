import frappe
from erpnext.stock.doctype.item.test_item import make_item
from erpnext.stock.serial_batch_bundle import get_serial_nos_from_bundle
from erpnext.tests.utils import ERPNextTestSuite
from frappe.utils import add_days, today

from country_wise_serialno.country_wise_serialno.report.purchase_by_country import purchase_by_country
from country_wise_serialno.country_wise_serialno.report.sales_profit_by_country import (
	sales_profit_by_country,
)

COMPANY = "_Test Company with perpetual inventory"
WAREHOUSE = "Stores - TCP1"
REJECTED_WAREHOUSE = "Finished Goods - TCP1"
INDIA, UAE, QATAR = "India", "United Arab Emirates", "Qatar"
RATES = {INDIA: 100, UAE: 150, QATAR: 200}


class TestCountryWiseSerialNo(ERPNextTestSuite):
	def setUp(self):
		frappe.db.set_single_value("Selling Settings", "allow_multiple_items", 1)
		self.item = make_item(properties={"is_stock_item": 1, "has_serial_no": 1}).name
		self.suppliers = {country: self.make_supplier(country) for country in RATES}

	# Supplier

	def make_supplier(self, country, **values):
		doc = frappe.new_doc("Supplier")
		doc.update(
			{
				"supplier_name": f"{country} {frappe.generate_hash(length=6)}",
				"supplier_group": "_Test Supplier Group",
				"country": country,
				**values,
			}
		)
		return doc.insert().name

	def test_country_is_mandatory(self):
		self.assertRaises(frappe.MandatoryError, self.make_supplier, None)

	def test_country_code_follows_country_until_edited(self):
		supplier = frappe.get_doc("Supplier", self.suppliers[INDIA])
		self.assertEqual(supplier.country_code, "IN")

		supplier.country = QATAR
		supplier.save()
		self.assertEqual(supplier.country_code, "QA")

		supplier.country_code = "zq "
		supplier.save()
		self.assertEqual(supplier.country_code, "ZQ")

		supplier.supplier_details = "Edited"
		supplier.save()
		self.assertEqual(supplier.country_code, "ZQ")

	def test_country_code_is_validated(self):
		for code in ("IN", "Q-A", "Q A", "Q.#", "QATAR1"):
			with self.subTest(code=code):
				self.assertRaises(frappe.ValidationError, self.make_supplier, QATAR, country_code=code)

	# Purchase

	def make_purchase(self, country=INDIA, doctype="Purchase Receipt", qty=5, do_not_submit=False, **row):
		doc = frappe.new_doc(doctype)
		doc.update(
			{
				"company": COMPANY,
				"supplier": self.suppliers[country],
				"currency": "INR",
				"conversion_rate": 1,
				"rejected_warehouse": REJECTED_WAREHOUSE,
			}
		)
		if doctype == "Purchase Invoice":
			doc.update({"update_stock": 1, "credit_to": "Creditors - TCP1"})

		values = {
			"item_code": self.item,
			"qty": qty,
			"rate": RATES[country],
			"warehouse": WAREHOUSE,
			"cost_center": "Main - TCP1",
			**row,
		}
		if values.get("rejected_qty"):
			values["received_qty"] = qty + values["rejected_qty"]
		doc.append("items", values)
		doc.insert()
		return doc if do_not_submit else doc.submit()

	def buy_from_all_countries(self):
		return {country: self.make_purchase(country) for country in RATES}

	def serial_nos(self, doc, field="serial_and_batch_bundle"):
		doc.reload()
		return sorted(get_serial_nos_from_bundle(doc.items[0].get(field)))

	def assert_country(self, serial_nos, country, code):
		self.assertTrue(serial_nos)
		for serial_no in serial_nos:
			self.assertRegex(serial_no, rf"^{code}-\d{{7}}$")
			self.assertEqual(frappe.db.get_value("Serial No", serial_no, "purchase_country"), country)

	def test_each_piece_gets_country_coded_serial_no(self):
		created = set()
		for country, receipt in self.buy_from_all_countries().items():
			serial_nos = self.serial_nos(receipt)
			self.assertEqual(len(serial_nos), 5)
			self.assert_country(serial_nos, country, {INDIA: "IN", UAE: "AE", QATAR: "QA"}[country])
			created.update(serial_nos)

		self.assertEqual(len(created), 15)

	def test_purchase_invoice_updating_stock(self):
		invoice = self.make_purchase(UAE, "Purchase Invoice")
		self.assert_country(self.serial_nos(invoice), UAE, "AE")

	def test_rejected_pieces_are_serialised_but_not_reported(self):
		receipt = self.make_purchase(INDIA, qty=3, rejected_qty=2)
		accepted = self.serial_nos(receipt)
		rejected = self.serial_nos(receipt, "rejected_serial_and_batch_bundle")
		self.assertEqual((len(accepted), len(rejected)), (3, 2))
		self.assert_country(accepted + rejected, INDIA, "IN")
		self.assertEqual(self.purchase_report()[INDIA].qty, 3)

	def test_purchase_in_a_larger_unit(self):
		item = frappe.get_doc("Item", self.item)
		item.append("uoms", {"uom": "Box", "conversion_factor": 4})
		item.save()
		receipt = self.make_purchase(INDIA, qty=2, uom="Box", conversion_factor=4, rate=400)
		self.assertEqual(len(self.serial_nos(receipt)), 8)
		row = self.purchase_report()[INDIA]
		self.assertEqual((row.qty, row.purchase_value, row.cost_per_piece), (8, 800, 100))

	def test_supplier_without_country_code_stops_submission(self):
		frappe.db.set_value("Supplier", self.suppliers[INDIA], "country_code", None)
		for doctype in ("Purchase Receipt", "Purchase Invoice"):
			with self.subTest(doctype=doctype):
				doc = self.make_purchase(INDIA, doctype, do_not_submit=True)
				self.assertRaisesRegex(frappe.ValidationError, "has no Country Code", doc.submit)

	def test_other_items_do_not_need_a_country_code(self):
		frappe.db.set_value("Supplier", self.suppliers[INDIA], "country_code", None)
		item = make_item(properties={"is_stock_item": 1}).name
		self.assertEqual(self.make_purchase(INDIA, item_code=item).docstatus, 1)

	def test_typed_serial_nos(self):
		doc = self.make_purchase(INDIA, qty=1, do_not_submit=True, serial_no="AE-9000001")
		self.assertRaisesRegex(frappe.ValidationError, "does not start with", doc.submit)

		doc = self.make_purchase(INDIA, qty=1, serial_no="IN-9000001")
		self.assertEqual(self.serial_nos(doc), ["IN-9000001"])
		self.assert_country(["IN-9000001"], INDIA, "IN")

	def test_opening_stock_country_and_series_skips_typed_serials(self):
		last = int(self.serial_nos(self.make_purchase(INDIA, qty=1))[0].split("-")[1])
		typed = [f"IN-{last + 1:07d}", f"IN-{last + 2:07d}", f"OLD-{last}"]

		entry = frappe.new_doc("Stock Entry")
		entry.update({"stock_entry_type": "Material Receipt", "company": COMPANY})
		entry.append(
			"items",
			{
				"item_code": self.item,
				"qty": 3,
				"basic_rate": 90,
				"t_warehouse": WAREHOUSE,
				"use_serial_batch_fields": 1,
				"serial_no": "\n".join(typed),
			},
		)
		entry.insert().submit()
		self.assert_country(typed[:2], INDIA, "IN")
		self.assertFalse(frappe.db.get_value("Serial No", typed[2], "purchase_country"))

		serial_nos = self.serial_nos(self.make_purchase(INDIA, qty=2))
		self.assertEqual(serial_nos, [f"IN-{last + 3:07d}", f"IN-{last + 4:07d}"])

		self.sell({typed[2]: 100})
		self.assertEqual(self.profit_report()["Not Set"].gross_profit, 10)

	def test_opening_stock_by_stock_reconciliation(self):
		reco = frappe.new_doc("Stock Reconciliation")
		reco.update(
			{
				"company": COMPANY,
				"purpose": "Stock Reconciliation",
				"expense_account": "Temporary Opening - TCP1",
				"cost_center": "Main - TCP1",
			}
		)
		serial_nos = ["AE-9100001", "AE-9100002"]
		reco.append(
			"items",
			{
				"item_code": self.item,
				"warehouse": WAREHOUSE,
				"qty": 2,
				"valuation_rate": 90,
				"use_serial_batch_fields": 1,
				"serial_no": "\n".join(serial_nos),
			},
		)
		reco.insert().submit()
		self.assert_country(serial_nos, UAE, "AE")

	# Reports

	def filters(self, **kwargs):
		return {
			"company": COMPANY,
			"from_date": today(),
			"to_date": today(),
			"item_code": self.item,
			**kwargs,
		}

	def purchase_report(self, **kwargs):
		data = purchase_by_country.execute(self.filters(**kwargs))[1]
		return {row.get("country", "Total"): frappe._dict(row) for row in data}

	def profit_report(self, **kwargs):
		data = sales_profit_by_country.execute(self.filters(**kwargs))[1]
		return {row.get("country", "Total"): frappe._dict(row) for row in data}

	def add_landed_cost(self, receipt, amount):
		voucher = frappe.new_doc("Landed Cost Voucher")
		voucher.update({"company": COMPANY, "distribute_charges_based_on": "Qty"})
		voucher.append(
			"purchase_receipts",
			{
				"receipt_document_type": receipt.doctype,
				"receipt_document": receipt.name,
				"supplier": receipt.supplier,
				"posting_date": receipt.posting_date,
				"grand_total": receipt.base_grand_total,
			},
		)
		voucher.get_items_from_purchase_receipts()
		voucher.append(
			"taxes",
			{
				"description": "Freight",
				"expense_account": "Expenses Included In Valuation - TCP1",
				"amount": amount,
			},
		)
		voucher.insert().submit()

	def sell(self, prices, doctype="Sales Invoice", do_not_save=False):
		"""Sell the serial numbers in {serial_no: price}, one row for each."""
		doc = frappe.new_doc(doctype)
		doc.update(
			{"company": COMPANY, "customer": "_Test Customer", "currency": "INR", "conversion_rate": 1}
		)
		if doctype == "Sales Invoice":
			doc.update({"update_stock": 1, "debit_to": "Debtors - TCP1"})
		for serial_no, price in prices.items():
			doc.append(
				"items",
				{
					"item_code": self.item,
					"qty": 1,
					"rate": price,
					"warehouse": WAREHOUSE,
					"cost_center": "Main - TCP1",
					"use_serial_batch_fields": 1,
					"serial_no": serial_no,
				},
			)
		return doc if do_not_save else doc.insert().submit()

	def test_landed_cost_raises_cost_per_piece(self):
		receipts = self.buy_from_all_countries()
		self.add_landed_cost(receipts[INDIA], 50)
		self.add_landed_cost(receipts[UAE], 100)

		report = self.purchase_report()
		expected = {INDIA: (500, 50, 550, 110), UAE: (750, 100, 850, 170), QATAR: (1000, 0, 1000, 200)}
		for country, values in expected.items():
			row = report[country]
			self.assertEqual(row.qty, 5)
			self.assertEqual(
				(row.purchase_value, row.freight_and_duty, row.landed_cost, row.cost_per_piece), values
			)

		total = report["Total"]
		self.assertEqual((total.qty, total.landed_cost, total.cost_per_piece), (15, 2400, 160))
		self.assertEqual(list(self.purchase_report(country=UAE)), [UAE])
		self.assertFalse(self.purchase_report(from_date=add_days(today(), 1), to_date=add_days(today(), 1)))

	def test_profit_and_return_by_country(self):
		receipts = self.buy_from_all_countries()
		self.add_landed_cost(receipts[INDIA], 50)
		self.add_landed_cost(receipts[UAE], 100)

		for doctype in ("Sales Invoice", "Delivery Note"):
			sold = {
				serial_no: 300 for receipt in receipts.values() for serial_no in self.serial_nos(receipt)[:2]
			}
			sale = self.sell(sold, doctype)

			report = self.profit_report()
			for country, cost in {INDIA: 220, UAE: 340, QATAR: 400}.items():
				row = report[country]
				self.assertEqual((row.qty, row.sales, row.landed_cost), (2, 600, cost))
				self.assertEqual(row.gross_profit, 600 - cost)
				self.assertAlmostEqual(row.margin, (600 - cost) / 6)

			self.assertEqual(report["Total"].gross_profit, 840)
			self.assertAlmostEqual(report["Total"].margin, 840 / 18)

			self.return_one_dubai_piece(sale)
			report = self.profit_report()
			self.assertEqual(
				(report[UAE].qty, report[UAE].sales, report[UAE].landed_cost, report[UAE].gross_profit),
				(1, 300, 170, 130),
			)
			self.assertEqual(report[INDIA].qty, 2)

			# the Delivery Note round starts clean
			self.cancel_sales(doctype)
			self.assertFalse(self.profit_report())

	def return_one_dubai_piece(self, sale):
		from erpnext.controllers.sales_and_purchase_return import make_return_doc

		dubai_row = next(row for row in sale.items if row.serial_no.startswith("AE-"))
		return_doc = make_return_doc(sale.doctype, sale.name)
		field = "sales_invoice_item" if sale.doctype == "Sales Invoice" else "dn_detail"
		return_doc.items = [row for row in return_doc.items if row.get(field) == dubai_row.name]
		return_doc.insert().submit()

	def cancel_sales(self, doctype):
		for name in frappe.get_all(
			doctype,
			filters=[[f"{doctype} Item", "item_code", "=", self.item], ["docstatus", "=", 1]],
			order_by="is_return desc",
			pluck="name",
			distinct=True,
		):
			frappe.get_doc(doctype, name).cancel()

	def test_one_row_with_pieces_from_two_countries(self):
		serial_nos = [self.serial_nos(self.make_purchase(country))[0] for country in (INDIA, QATAR)]
		doc = self.sell({serial_nos[0]: 300}, do_not_save=True)
		doc.items[0].update({"qty": 2, "serial_no": "\n".join(serial_nos)})
		doc.insert().submit()
		report = self.profit_report()
		self.assertEqual((report[INDIA].sales, report[INDIA].gross_profit), (300, 200))
		self.assertEqual((report[QATAR].sales, report[QATAR].gross_profit), (300, 100))

	def test_landed_cost_added_after_the_sale(self):
		receipt = self.make_purchase(INDIA)
		self.sell({self.serial_nos(receipt)[0]: 300})
		self.assertEqual(self.profit_report()[INDIA].landed_cost, 100)
		self.add_landed_cost(receipt, 50)
		self.assertEqual(self.profit_report()[INDIA].landed_cost, 110)

	def test_cancelled_purchase_leaves_the_report(self):
		receipt = self.make_purchase(INDIA)
		self.assertIn(INDIA, self.purchase_report())
		receipt.reload()
		receipt.cancel()
		self.assertFalse(self.purchase_report())

	def test_purchase_return_reduces_the_purchase(self):
		from erpnext.controllers.sales_and_purchase_return import make_return_doc

		receipt = self.make_purchase(INDIA)
		return_doc = make_return_doc("Purchase Receipt", receipt.name)
		return_doc.items[0].update({"qty": -2, "received_qty": -2})
		return_doc.items[0].serial_no = "\n".join(self.serial_nos(receipt)[:2])
		return_doc.items[0].use_serial_batch_fields = 1
		return_doc.insert().submit()
		row = self.purchase_report()[INDIA]
		self.assertEqual((row.qty, row.purchase_value, row.landed_cost), (3, 300, 300))

	def test_reports_run_through_the_desk(self):
		from frappe.desk.query_report import run

		self.sell({self.serial_nos(self.make_purchase(INDIA))[0]: 300})
		for report in ("Purchase by Country", "Sales Profit by Country"):
			with self.subTest(report=report):
				result = run(report, filters=self.filters(), ignore_prepared_report=True)["result"]
				self.assertEqual(result[0]["country"], INDIA)

	# Label

	def test_label_has_item_serial_and_barcode(self):
		serial_no = self.serial_nos(self.make_purchase(INDIA, qty=1))[0]
		html = frappe.get_print("Serial No", serial_no, "Serial No Label", no_letterhead=1)
		for expected in (self.item, serial_no, "<svg"):
			self.assertIn(expected, html)

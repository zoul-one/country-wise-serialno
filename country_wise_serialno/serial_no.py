"""Country-coded serial numbers for purchased items."""

import frappe
from erpnext.stock.doctype.serial_no.serial_no import get_serial_nos
from erpnext.stock.serial_batch_bundle import get_serial_nos_from_bundle
from frappe import _
from frappe.model.naming import make_autoname
from frappe.utils import cint, flt

SERIAL_DIGITS = 7
PURCHASE_DOCTYPES = ("Purchase Receipt", "Purchase Invoice")
OPENING_STOCK_DOCTYPES = ("Stock Reconciliation", "Stock Entry")

# (quantity field, serial number field, bundle field)
ACCEPTED_FIELDS = ("qty", "serial_no", "serial_and_batch_bundle")
REJECTED_FIELDS = ("rejected_qty", "rejected_serial_no", "rejected_serial_and_batch_bundle")


def set_country_serial_nos(doc, method=None):
	"""Before submit of a purchase: give every serialised piece a serial number of the supplier's country.

	ERPNext builds the Serial and Batch Bundle from the row's serial number fields during on_submit.
	"""
	if not brings_in_new_pieces(doc):
		return

	rows = [row for row in doc.items if is_serialised_purchase(row)]
	if not rows:
		return

	code = get_supplier_country_code(doc.supplier)
	for row in rows:
		has_bundle = row.serial_and_batch_bundle or row.rejected_serial_and_batch_bundle
		for qty_field, serial_field, bundle_field in (ACCEPTED_FIELDS, REJECTED_FIELDS):
			if row.get(serial_field) or row.get(bundle_field):
				serial_nos = get_serial_nos(row.get(serial_field)) or get_serial_nos_from_bundle(
					row.get(bundle_field)
				)
				validate_serial_prefix(row, serial_nos, code)
			elif not has_bundle and (qty := get_whole_stock_qty(row, qty_field)):
				row.use_serial_batch_fields = 1
				row.set(serial_field, "\n".join(make_country_serial_nos(code, qty)))


def brings_in_new_pieces(doc):
	if doc.is_return or doc.get("is_internal_supplier"):
		return False

	return doc.doctype == "Purchase Receipt" or cint(doc.update_stock)


def is_serialised_purchase(row):
	if not row.item_code or row.get("from_warehouse"):
		return False

	return bool(frappe.get_cached_value("Item", row.item_code, "has_serial_no"))


def get_supplier_country_code(supplier):
	code = frappe.db.get_value("Supplier", supplier, "country_code")
	if not code:
		frappe.throw(
			_(
				"Supplier {0} has no Country Code, so serial numbers cannot be created. Set the Country and Country Code in the Supplier, then submit again."
			).format(frappe.utils.get_link_to_form("Supplier", supplier)),
			title=_("Country Code Missing"),
		)

	return code


def validate_serial_prefix(row, serial_nos, code):
	wrong = [serial_no for serial_no in serial_nos if not serial_no.upper().startswith(f"{code}-")]
	if wrong:
		frappe.throw(
			_(
				"Row #{0}: Serial No {1} does not start with the supplier's Country Code {2}. Clear the serial numbers in the row to have them created automatically."
			).format(row.idx, frappe.bold(wrong[0]), frappe.bold(f"{code}-")),
			title=_("Wrong Country Code"),
		)


def get_whole_stock_qty(row, qty_field):
	qty = flt(flt(row.get(qty_field)) * (flt(row.conversion_factor) or 1), row.precision("stock_qty"))
	if qty != cint(qty):
		frappe.throw(
			_("Row #{0}: Quantity of serialised item {1} must be a whole number in its stock unit.").format(
				row.idx, frappe.bold(row.item_code)
			)
		)

	return cint(qty)


def make_country_serial_nos(code, qty):
	"""Return `qty` unused serial numbers such as IN-0000001, skipping any typed in by hand."""
	series = f"{code}-.{'#' * SERIAL_DIGITS}"
	serial_nos = []
	while len(serial_nos) < qty:
		candidates = [make_autoname(series, "Serial No") for _i in range(qty - len(serial_nos))]
		used = set(frappe.get_all("Serial No", filters={"name": ("in", candidates)}, pluck="name"))
		serial_nos.extend(serial_no for serial_no in candidates if serial_no not in used)

	return serial_nos


def set_purchase_country(doc, method=None):
	"""On submit of an inward Serial and Batch Bundle: record the purchase country on new serial numbers.

	Purchases take the supplier's country. Opening stock takes the country whose code the serial
	number starts with. A country that is already recorded is never overwritten.
	"""
	if not doc.has_serial_no or doc.type_of_transaction != "Inward":
		return

	if doc.voucher_type not in PURCHASE_DOCTYPES + OPENING_STOCK_DOCTYPES:
		return

	serial_nos = frappe.get_all(
		"Serial No",
		filters={
			"name": ("in", [row.serial_no for row in doc.entries]),
			"purchase_country": ("is", "not set"),
		},
		pluck="name",
	)
	if not serial_nos:
		return

	if doc.voucher_type in PURCHASE_DOCTYPES:
		voucher = frappe.db.get_value(
			doc.voucher_type, doc.voucher_no, ["supplier", "is_return", "is_internal_supplier"], as_dict=True
		)
		if not voucher or voucher.is_return or voucher.is_internal_supplier:
			return

		country = frappe.db.get_value("Supplier", voucher.supplier, "country")
		countries = dict.fromkeys(serial_nos, country)
	else:
		code_map = get_country_code_map()
		countries = {serial_no: code_map.get(serial_no.split("-")[0].upper()) for serial_no in serial_nos}

	by_country = {}
	for serial_no, country in countries.items():
		if country:
			by_country.setdefault(country, []).append(serial_no)

	for country, names in by_country.items():
		frappe.db.set_value("Serial No", {"name": ("in", names)}, "purchase_country", country)


def get_country_code_map():
	suppliers = frappe.get_all(
		"Supplier",
		filters={"country_code": ("is", "set"), "country": ("is", "set")},
		fields=["country_code", "country"],
		distinct=True,
	)
	return {row.country_code: row.country for row in suppliers}

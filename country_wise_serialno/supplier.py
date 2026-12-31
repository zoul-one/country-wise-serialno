import re

import frappe
from frappe import _

# Five characters is the longest code whose barcode fits the 50 mm label.
COUNTRY_CODE_PATTERN = re.compile(r"[A-Z0-9]{1,5}")


def validate(doc, method=None):
	set_country_code(doc)
	validate_country_code(doc)


def set_country_code(doc):
	"""Fill the code from the country, keeping any code the user typed."""
	doc.country_code = (doc.country_code or "").strip().upper()

	country_changed = doc.has_value_changed("country") and not doc.has_value_changed("country_code")
	if country_changed and (before := doc.get_doc_before_save()):
		if doc.country_code == get_default_country_code(before.country):
			doc.country_code = ""

	if not doc.country_code:
		doc.country_code = get_default_country_code(doc.country)


def get_default_country_code(country):
	if not country:
		return ""

	return (frappe.db.get_value("Country", country, "code") or "").upper()


def validate_country_code(doc):
	if not doc.country_code:
		return

	if not COUNTRY_CODE_PATTERN.fullmatch(doc.country_code):
		frappe.throw(
			_("Country Code {0} must be 1 to 5 letters or numbers, without spaces or symbols.").format(
				frappe.bold(doc.country_code)
			),
			title=_("Invalid Country Code"),
		)

	# A code shared by two countries would make their serial numbers indistinguishable.
	other_country = frappe.db.get_value(
		"Supplier",
		{
			"country_code": doc.country_code,
			"country": ("not in", ["", doc.country]),
			"name": ("!=", doc.name),
		},
		"country",
	)
	if other_country:
		frappe.throw(
			_("Country Code {0} is already used for {1}. Use a different code for {2}.").format(
				frappe.bold(doc.country_code), frappe.bold(other_country), frappe.bold(doc.country)
			),
			title=_("Duplicate Country Code"),
		)

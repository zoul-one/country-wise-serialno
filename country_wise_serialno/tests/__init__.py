"""Load ERPNext's test records, which include suppliers without a country, before the tests need them."""

import frappe
from frappe.custom.doctype.property_setter.property_setter import make_property_setter

make_property_setter("Supplier", "country", "reqd", 0, "Check")
try:
	import erpnext.tests.utils
finally:
	make_property_setter("Supplier", "country", "reqd", 1, "Check")
	frappe.db.commit()  # nosemgrep

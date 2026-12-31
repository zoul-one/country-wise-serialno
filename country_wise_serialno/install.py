import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.custom.doctype.property_setter.property_setter import (
	delete_property_setter,
	make_property_setter,
)

CUSTOM_FIELDS = {
	"Supplier": [
		{
			"fieldname": "country_code",
			"fieldtype": "Data",
			"label": "Country Code",
			"insert_after": "country",
			"length": 5,
			"description": "Serial numbers of pieces bought from this supplier start with this code. Filled from the country.",
			"in_standard_filter": 1,
			"allow_in_quick_entry": 1,
		}
	],
	"Serial No": [
		{
			"fieldname": "purchase_country",
			"fieldtype": "Link",
			"options": "Country",
			"label": "Purchase Country",
			"insert_after": "item_code",
			"description": "Country the piece was bought from. Set automatically; used by the country reports.",
			"in_list_view": 1,
			"in_standard_filter": 1,
			"no_copy": 1,
			"search_index": 1,
		}
	],
}


def after_install():
	create_custom_fields(CUSTOM_FIELDS)
	make_property_setter("Supplier", "country", "reqd", 1, "Check")
	set_country_code_on_existing_suppliers()


def before_uninstall():
	delete_property_setter("Supplier", "reqd", "country")
	for doctype, fields in CUSTOM_FIELDS.items():
		for field in fields:
			frappe.delete_doc_if_exists("Custom Field", f"{doctype}-{field['fieldname']}")


def set_country_code_on_existing_suppliers():
	for country in frappe.get_all("Country", filters={"code": ("is", "set")}, fields=["name", "code"]):
		frappe.db.set_value(
			"Supplier",
			{"country": country.name, "country_code": ("is", "not set")},
			"country_code",
			country.code.upper(),
			update_modified=False,
		)

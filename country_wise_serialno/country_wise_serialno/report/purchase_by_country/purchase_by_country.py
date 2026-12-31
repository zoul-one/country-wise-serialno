import frappe
from frappe import _

from country_wise_serialno.country_wise_serialno.report.country_report import (
	currency_column,
	get_common_columns,
	get_rows,
	get_totals_by_item_and_country,
	validate_filters,
)

AMOUNT_FIELDS = {
	# The second field is the correction ERPNext makes when the invoice rate differs from the receipt.
	"Purchase Receipt": ["base_net_amount", "amount_difference_with_purchase_invoice"],
	"Purchase Invoice": ["base_net_amount"],
}


def execute(filters=None):
	filters = frappe._dict(filters or {})
	validate_filters(filters)
	return get_columns(), get_data(filters)


def get_columns():
	return [
		*get_common_columns(),
		{"fieldname": "qty", "label": _("Quantity Purchased"), "fieldtype": "Float", "width": 140},
		currency_column("purchase_value", _("Purchase Value")),
		currency_column("freight_and_duty", _("Freight and Duty")),
		currency_column("landed_cost", _("Landed Cost")),
		currency_column("cost_per_piece", _("Cost per Piece")),
	]


def get_data(filters):
	currency = frappe.get_cached_value("Company", filters.company, "default_currency")
	totals = get_totals_by_item_and_country(list(AMOUNT_FIELDS), AMOUNT_FIELDS, filters)

	return get_rows(totals, currency, get_values)


def get_values(total):
	return {
		"qty": total.qty,
		"purchase_value": total.amount,
		"freight_and_duty": total.cost - total.amount,
		"landed_cost": total.cost,
		"cost_per_piece": total.cost / total.qty if total.qty else 0,
	}

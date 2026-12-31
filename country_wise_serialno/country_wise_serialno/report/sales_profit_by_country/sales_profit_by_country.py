import frappe
from frappe import _

from country_wise_serialno.country_wise_serialno.report.country_report import (
	currency_column,
	get_common_columns,
	get_rows,
	get_totals_by_item_and_country,
	validate_filters,
)

# Only the document that moves the stock is counted, so a Delivery Note and its invoice are not both.
AMOUNT_FIELDS = {"Delivery Note": ["base_net_amount"], "Sales Invoice": ["base_net_amount"]}


def execute(filters=None):
	filters = frappe._dict(filters or {})
	validate_filters(filters)
	return get_columns(), get_data(filters)


def get_columns():
	return [
		*get_common_columns(),
		{"fieldname": "qty", "label": _("Quantity Sold"), "fieldtype": "Float", "width": 120},
		currency_column("sales", _("Sales")),
		currency_column("landed_cost", _("Landed Cost")),
		currency_column("gross_profit", _("Gross Profit")),
		{
			"fieldname": "margin",
			"label": _("Margin %"),
			"fieldtype": "Percent",
			"width": 100,
		},
	]


def get_data(filters):
	currency = frappe.get_cached_value("Company", filters.company, "default_currency")
	totals = get_totals_by_item_and_country(list(AMOUNT_FIELDS), AMOUNT_FIELDS, filters)

	return get_rows(totals, currency, get_values)


def get_values(total):
	# A sale takes stock out, so the movement is negative; a return is positive.
	sales, landed_cost = -total.amount, -total.cost
	return {
		"qty": -total.qty,
		"sales": sales,
		"landed_cost": landed_cost,
		"gross_profit": sales - landed_cost,
		"margin": (sales - landed_cost) / sales * 100 if sales else 0,
	}

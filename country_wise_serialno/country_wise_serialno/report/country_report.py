"""Shared parts of the Purchase by Country and Sales Profit by Country reports."""

import frappe
from frappe import _
from frappe.query_builder.functions import Sum
from frappe.utils import flt, getdate


def validate_filters(filters):
	for fieldname in ("company", "from_date", "to_date"):
		if not filters.get(fieldname):
			frappe.throw(_("{0} is mandatory").format(_(frappe.unscrub(fieldname))))

	if getdate(filters.from_date) > getdate(filters.to_date):
		frappe.throw(_("From Date must be before To Date"))

	frappe.has_permission("Company", doc=filters.company, throw=True)


def get_totals_by_item_and_country(doctypes, amount_fields, filters):
	"""Return {(item_code, country): {qty, amount, cost}} from the serial numbers moved by `doctypes`.

	Values are signed as stock movements: a piece coming in is positive, a piece going out is negative.
	"""
	totals = {}
	for doctype in doctypes:
		for row in get_movements(doctype, amount_fields[doctype], filters):
			total = totals.setdefault(
				(row.item_code, row.country or ""),
				frappe._dict(item_name=row.item_name, qty=0, amount=0, cost=0),
			)
			total.qty += flt(row.qty)
			total.amount += flt(row.amount)
			total.cost += flt(row.cost)

	return dict(sorted(totals.items()))


def get_movements(doctype, amount_fields, filters):
	parent = frappe.qb.DocType(doctype)
	child = frappe.qb.DocType(f"{doctype} Item")
	bundle = frappe.qb.DocType("Serial and Batch Bundle")
	entry = frappe.qb.DocType("Serial and Batch Entry")
	serial_no = frappe.qb.DocType("Serial No")
	item = frappe.qb.DocType("Item")

	amount = sum((child[field] for field in amount_fields[1:]), child[amount_fields[0]])
	internal_party = "is_internal_supplier" if doctype.startswith("Purchase") else "is_internal_customer"

	query = (
		frappe.qb.from_(entry)
		.inner_join(bundle)
		.on(bundle.name == entry.parent)
		.inner_join(child)
		# The item match leaves out components of product bundles, whose row is the bundle item.
		.on((child.name == bundle.voucher_detail_no) & (child.item_code == bundle.item_code))
		.inner_join(parent)
		.on(parent.name == child.parent)
		.inner_join(serial_no)
		.on(serial_no.name == entry.serial_no)
		.inner_join(item)
		.on(item.name == bundle.item_code)
		.select(
			bundle.item_code,
			item.item_name,
			serial_no.purchase_country.as_("country"),
			Sum(entry.qty).as_("qty"),
			Sum(entry.stock_value_difference).as_("cost"),
			# stock_qty is negative on returns, as is the amount, so this is the price of one piece
			Sum(amount / child.stock_qty * entry.qty).as_("amount"),
		)
		.where(
			(bundle.voucher_type == doctype)
			& (bundle.voucher_no == parent.name)
			& (bundle.docstatus == 1)
			& (bundle.is_cancelled == 0)
			& (bundle.is_rejected == 0)
			& (parent.docstatus == 1)
			& (parent[internal_party] == 0)
			& (parent.company == filters.company)
			& (parent.posting_date[filters.from_date : filters.to_date])
			& (child.stock_qty != 0)
		)
		.groupby(bundle.item_code, item.item_name, serial_no.purchase_country)
	)

	if filters.get("item_code"):
		query = query.where(bundle.item_code == filters.item_code)
	if filters.get("country"):
		query = query.where(serial_no.purchase_country == filters.country)

	return query.run(as_dict=True)


def get_rows(totals, currency, get_values):
	"""Return a row for each item and country, then a total worked out from the summed values."""
	data = []
	grand_total = frappe._dict(qty=0, amount=0, cost=0)
	for (item_code, country), total in totals.items():
		data.append(
			{
				"item_code": item_code,
				"item_name": total.item_name,
				"country": country or _("Not Set"),
				"currency": currency,
				**get_values(total),
			}
		)
		for field in grand_total:
			grand_total[field] += total[field]

	if len(data) > 1:
		data.append({"item_name": _("Total"), "currency": currency, "is_total": 1, **get_values(grand_total)})

	return data


def get_common_columns():
	return [
		{"fieldname": "item_code", "label": _("Item"), "fieldtype": "Link", "options": "Item", "width": 160},
		{"fieldname": "item_name", "label": _("Item Name"), "fieldtype": "Data", "width": 180},
		{"fieldname": "country", "label": _("Purchase Country"), "fieldtype": "Data", "width": 160},
	]


def currency_column(fieldname, label):
	return {
		"fieldname": fieldname,
		"label": label,
		"fieldtype": "Currency",
		"options": "currency",
		"width": 140,
	}

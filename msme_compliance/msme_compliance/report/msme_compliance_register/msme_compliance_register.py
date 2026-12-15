# Copyright (c) 2026, Vivek Choudhary and contributors
# For license information, please see license.txt

"""MSME Compliance Register: three statutory views over the same invoice data.

- Invoice-wise: Section 43B(h) disallowance and Section 16 interest (Form 3CD, clauses 22 and 26).
- Schedule III: year-end disclosure under Section 22 of the MSMED Act.
"""

from collections import defaultdict

import frappe
from frappe import _
from frappe.query_builder import DocType
from frappe.utils import add_days, date_diff, flt, getdate, today

from msme_compliance.msme_compliance.report.msme_non_compliance.msme_non_compliance import (
	COVERED_MSME_TYPES,
	get_payable_days,
	get_payments,
)

INVOICE_WISE = "Invoice-wise (43B(h) / Form 3CD)"
SCHEDULE_III = "Schedule III Disclosure"
DAYS_PER_MONTH = 365 / 12


def execute(filters=None):
	filters = frappe._dict(filters or {})
	filters.view = filters.view or INVOICE_WISE
	as_on = min(getdate(filters.to_date), getdate(today()))
	monthly_rate = flt(frappe.db.get_single_value("MSME Settings", "rbi_bank_rate")) * 3 / 100 / 12

	message = None
	if not monthly_rate:
		message = _("Set RBI Bank Rate in MSME Settings to calculate interest under Section 16.")

	if filters.view == SCHEDULE_III:
		invoices = build_invoices(filters, as_on, monthly_rate, from_start=False)
		return schedule_iii_columns(), schedule_iii_data(invoices, filters), message

	invoices = build_invoices(filters, as_on, monthly_rate, from_start=True)
	data = invoice_data(invoices)
	totals = ["amount", "paid_on_time", "paid_late", "overdue_unpaid", "disallowed_43bh", "interest_u_s_16"]
	return invoice_columns(filters), add_total(data, "supplier_name", totals), message


def add_total(data, label_field, fields):
	if data:
		total = {label_field: _("Total"), "bold": 1}
		for f in fields:
			total[f] = flt(sum(flt(row.get(f)) for row in data), 2)
		data.append(total)
	return data


def get_invoices(filters, from_start):
	PI = DocType("Purchase Invoice")
	Supplier = DocType("Supplier")
	has_pan = frappe.get_meta("Supplier").has_field("pan")

	query = (
		frappe.qb.from_(PI)
		.join(Supplier)
		.on(PI.supplier == Supplier.name)
		.select(
			PI.name,
			PI.supplier,
			PI.supplier_name,
			PI.posting_date,
			PI.bill_no,
			PI.bill_date,
			PI.base_rounded_total,
			PI.base_grand_total,
			(Supplier.pan if has_pan else Supplier.tax_id).as_("pan"),
			Supplier.custom_msme_registration_no.as_("udyam_no"),
			Supplier.custom_msme_type.as_("msme_type"),
			Supplier.custom_contract_done.as_("contract_done"),
			Supplier.custom_udyam_registration_date.as_("udyam_date"),
		)
		.where(
			(PI.docstatus == 1)
			& (PI.is_return == 0)
			& (PI.company == filters.company)
			& (PI.posting_date <= filters.to_date)
			& (Supplier.custom_msme_registered == "Yes")
			& (Supplier.custom_msme_type.isin(COVERED_MSME_TYPES))
		)
		.orderby(PI.supplier)
		.orderby(PI.posting_date)
	)
	if from_start:
		query = query.where(PI.posting_date >= filters.from_date)
	if filters.supplier:
		query = query.where(PI.supplier == filters.supplier)
	if filters.supplier_group:
		query = query.where(Supplier.supplier_group == filters.supplier_group)
	if filters.msme_type:
		query = query.where(Supplier.custom_msme_type == filters.msme_type)
	return query.run(as_dict=True)


def compound_interest(amount, from_date, to_date, monthly_rate):
	"""Section 16: three times the bank rate, compounded monthly, from the appointed day."""
	days = date_diff(to_date, from_date)
	if not monthly_rate or amount <= 0 or days <= 0:
		return 0.0
	return flt(amount * ((1 + monthly_rate) ** (days / DAYS_PER_MONTH) - 1), 2)


def build_invoices(filters, as_on, monthly_rate, from_start):
	"""Each invoice with its MSME due date, split of payments up to `as_on`, and interest."""
	rows = get_invoices(filters, from_start)
	payments = get_payments([r.name for r in rows])
	payable_days = get_payable_days()
	date_basis = filters.ageing_based_on

	result = []
	for inv in rows:
		if date_basis == "Supplier Invoice Date":
			base_date = getdate(inv.bill_date or inv.posting_date)
		else:
			base_date = getdate(inv.posting_date or inv.bill_date)
		if inv.udyam_date and base_date < getdate(inv.udyam_date):
			continue

		inv.base_date = base_date
		inv.due_date = add_days(base_date, payable_days["Yes" if inv.contract_done == "Yes" else "No"] - 1)
		inv.amount = flt(inv.base_rounded_total) or flt(inv.base_grand_total)
		inv.paid_on_time = inv.paid_late = inv.paid_late_in_period = inv.interest_on_paid = inv.interest_in_period = 0.0
		inv.last_payment_date = None

		for p in sorted(payments.get(inv.name, []), key=lambda x: x.posting_date):
			pay_date = getdate(p.posting_date)
			if pay_date > as_on:
				continue
			amount = flt(p.amount)
			inv.last_payment_date = pay_date
			if pay_date <= inv.due_date:
				inv.paid_on_time += amount
			else:
				inv.paid_late += amount
				interest = compound_interest(amount, inv.due_date, pay_date, monthly_rate)
				inv.interest_on_paid += interest
				if pay_date >= getdate(filters.from_date):
					inv.paid_late_in_period += amount
					inv.interest_in_period += interest

		inv.unpaid = max(flt(inv.amount - inv.paid_on_time - inv.paid_late, 2), 0)
		inv.overdue_unpaid = inv.unpaid if inv.due_date < as_on else 0.0
		inv.interest_on_unpaid = compound_interest(inv.overdue_unpaid, inv.due_date, as_on, monthly_rate)
		inv.days_delayed = 0
		if inv.overdue_unpaid:
			inv.days_delayed = date_diff(as_on, inv.due_date)
		elif inv.paid_late and inv.last_payment_date:
			inv.days_delayed = date_diff(inv.last_payment_date, inv.due_date)
		result.append(inv)
	return result


# Invoice-wise view ----------------------------------------------------------


def invoice_columns(filters):
	date_label = _("Supplier Invoice Date") if filters.ageing_based_on == "Supplier Invoice Date" else _("Posting Date")
	return [
		{"fieldname": "supplier", "label": _("Supplier Code"), "fieldtype": "Link", "options": "Supplier", "width": 110},
		{"fieldname": "supplier_name", "label": _("Supplier Name"), "fieldtype": "Data", "width": 180},
		{"fieldname": "pan", "label": _("PAN"), "fieldtype": "Data", "width": 110},
		{"fieldname": "udyam_no", "label": _("Udyam No"), "fieldtype": "Data", "width": 170},
		{"fieldname": "msme_type", "label": _("MSME Type"), "fieldtype": "Data", "width": 80},
		{"fieldname": "contract_done", "label": _("Contract"), "fieldtype": "Data", "width": 70},
		{"fieldname": "invoice", "label": _("Purchase Invoice"), "fieldtype": "Link", "options": "Purchase Invoice", "width": 160},
		{"fieldname": "bill_no", "label": _("Supplier Invoice No"), "fieldtype": "Data", "width": 120},
		{"fieldname": "base_date", "label": date_label, "fieldtype": "Date", "width": 100},
		{"fieldname": "due_date", "label": _("MSME Due Date"), "fieldtype": "Date", "width": 100},
		{"fieldname": "amount", "label": _("Invoice Amount"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "paid_on_time", "label": _("Paid Within Time"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "paid_late", "label": _("Paid After Due Date"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "last_payment_date", "label": _("Last Payment Date"), "fieldtype": "Date", "width": 100},
		{"fieldname": "overdue_unpaid", "label": _("Unpaid Beyond Due Date"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "days_delayed", "label": _("Days Delayed"), "fieldtype": "Int", "width": 80},
		{"fieldname": "disallowed_43bh", "label": _("Disallowed u/s 43B(h)"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "interest_u_s_16", "label": _("Interest u/s 16"), "fieldtype": "Currency", "width": 110},
	]


def invoice_data(invoices):
	data = []
	for inv in invoices:
		if not inv.paid_late and not inv.overdue_unpaid:
			continue
		data.append(
			{
				"supplier": inv.supplier,
				"supplier_name": inv.supplier_name,
				"pan": inv.pan,
				"udyam_no": inv.udyam_no,
				"msme_type": inv.msme_type,
				"contract_done": inv.contract_done,
				"invoice": inv.name,
				"bill_no": inv.bill_no,
				"base_date": inv.base_date,
				"due_date": inv.due_date,
				"amount": inv.amount,
				"paid_on_time": inv.paid_on_time,
				"paid_late": inv.paid_late,
				"last_payment_date": inv.last_payment_date,
				"overdue_unpaid": inv.overdue_unpaid,
				"days_delayed": inv.days_delayed,
				# Paid late within the year is still deductible; only what is unpaid at year end is disallowed.
				"disallowed_43bh": inv.overdue_unpaid,
				"interest_u_s_16": inv.interest_on_paid + inv.interest_on_unpaid,
			}
		)
	return data


# Schedule III -----------------------------------------------------------------


def schedule_iii_columns():
	return [
		{"fieldname": "sr", "label": _("Sr"), "fieldtype": "Data", "width": 60},
		{"fieldname": "particulars", "label": _("Particulars"), "fieldtype": "Data", "width": 620},
		{"fieldname": "amount", "label": _("Amount"), "fieldtype": "Currency", "width": 160},
	]


def schedule_iii_data(invoices, filters):
	principal_unpaid = sum(inv.unpaid for inv in invoices)
	interest_on_unpaid = sum(inv.interest_on_unpaid for inv in invoices)
	paid_late_in_year = sum(inv.paid_late_in_period for inv in invoices)
	# Interest for payments made late during the year; the system does not record interest actually paid.
	interest_on_late_payments = sum(inv.interest_in_period for inv in invoices)
	accrued_unpaid = interest_on_unpaid + interest_on_late_payments

	rows = [
		("(i)(a)", _("Principal amount remaining unpaid to Micro and Small suppliers at the end of the year"), principal_unpaid),
		("(i)(b)", _("Interest due on the above"), interest_on_unpaid),
		("(ii)(a)", _("Interest paid under Section 16 of the MSMED Act during the year"), 0),
		("(ii)(b)", _("Payments made to suppliers beyond the appointed day during the year"), paid_late_in_year),
		("(iii)", _("Interest due and payable for the period of delay (paid beyond the appointed day but without interest)"), interest_on_late_payments),
		("(iv)", _("Interest accrued and remaining unpaid at the end of the year"), accrued_unpaid),
		("(v)", _("Further interest remaining due and payable in succeeding years, until actually paid (disallowed under Section 23)"), accrued_unpaid),
	]
	return [{"sr": sr, "particulars": text, "amount": flt(amount, 2)} for sr, text, amount in rows]

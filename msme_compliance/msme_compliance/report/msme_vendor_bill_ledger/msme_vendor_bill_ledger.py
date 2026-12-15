# Copyright (c) 2026, Vivek Choudhary and contributors
# For license information, please see license.txt

"""Vendor-wise bill-to-bill ledger: vendor > bill > the vouchers that settled it.

Each vendor also gets an "Unallocated" node for payments not linked to any bill,
so it is clear where Payment Reconciliation is still pending.
"""

from collections import defaultdict

import frappe
from frappe import _
from frappe.query_builder import DocType
from frappe.query_builder.functions import Sum
from frappe.utils import add_days, date_diff, flt, getdate, today

from msme_compliance.msme_compliance.report.msme_non_compliance.msme_non_compliance import (
	COMMON_PARTY,
	COVERED_MSME_TYPES,
	get_payable_days,
)

ON_TIME, LATE, OVERDUE, NOT_DUE = "On Time", "Paid Late", "Overdue", "Not Due"


def execute(filters=None):
	filters = frappe._dict(filters or {})
	return get_columns(), get_data(filters)


def get_columns():
	return [
		{"fieldname": "label", "label": _("Vendor / Bill / Voucher"), "fieldtype": "Data", "width": 300},
		{"fieldname": "voucher_type", "label": _("Type"), "fieldtype": "Data", "width": 120},
		{"fieldname": "mode", "label": _("Mode"), "fieldtype": "Data", "width": 160},
		{"fieldname": "voucher_no", "label": _("Voucher"), "fieldtype": "Dynamic Link", "options": "voucher_type", "width": 160},
		{"fieldname": "pan", "label": _("PAN"), "fieldtype": "Data", "width": 110},
		{"fieldname": "msme_type", "label": _("MSME Type"), "fieldtype": "Data", "width": 80},
		{"fieldname": "date", "label": _("Date"), "fieldtype": "Date", "width": 100},
		{"fieldname": "due_date", "label": _("MSME Due Date"), "fieldtype": "Date", "width": 100},
		{"fieldname": "bill_amount", "label": _("Bill Amount"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "paid_amount", "label": _("Paid Amount"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "balance", "label": _("Balance"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "days", "label": _("Days"), "fieldtype": "Int", "width": 70},
		{"fieldname": "status", "label": _("Status"), "fieldtype": "Data", "width": 110},
	]


def get_bills(filters):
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
			PI.bill_date,
			PI.base_rounded_total,
			PI.base_grand_total,
			(Supplier.pan if has_pan else Supplier.tax_id).as_("pan"),
			Supplier.custom_msme_type.as_("msme_type"),
			Supplier.custom_contract_done.as_("contract_done"),
		)
		.where(
			(PI.docstatus == 1)
			& (PI.is_return == 0)
			& (PI.company == filters.company)
			& (PI.posting_date.between(filters.from_date, filters.to_date))
			& (Supplier.custom_msme_registered == "Yes")
			& (Supplier.custom_msme_type.isin(COVERED_MSME_TYPES))
		)
		.orderby(PI.supplier_name)
		.orderby(PI.posting_date)
		.orderby(PI.name)
	)
	if filters.supplier:
		query = query.where(PI.supplier == filters.supplier)
	if filters.msme_type:
		query = query.where(Supplier.custom_msme_type == filters.msme_type)
	return query.run(as_dict=True)


def get_settlements(bill_names, as_on):
	"""Voucher-wise amounts settling each bill up to `as_on`, in company currency."""
	result = defaultdict(list)
	if not bill_names:
		return result

	PE, PER = DocType("Payment Entry"), DocType("Payment Entry Reference")
	for row in (
		frappe.qb.from_(PER)
		.join(PE)
		.on(PER.parent == PE.name)
		.select(
			PER.reference_name.as_("bill"),
			PE.name.as_("voucher_no"),
			PE.posting_date,
			PE.mode_of_payment,
			Sum(PER.allocated_amount * PER.exchange_rate).as_("amount"),
		)
		.where(
			(PE.docstatus == 1)
			& (PER.reference_doctype == "Purchase Invoice")
			& (PER.reference_name.isin(bill_names))
			& (PE.posting_date <= as_on)
		)
		.groupby(PER.reference_name, PE.name, PE.posting_date, PE.mode_of_payment)
		.run(as_dict=True)
	):
		row.voucher_type = "Payment Entry"
		row.mode = row.mode_of_payment or _("Payment Entry")
		result[row.bill].append(row)

	JE, JEA = DocType("Journal Entry"), DocType("Journal Entry Account")
	je_rows = (
		frappe.qb.from_(JEA)
		.join(JE)
		.on(JEA.parent == JE.name)
		.select(
			JEA.reference_name.as_("bill"),
			JE.name.as_("voucher_no"),
			JE.posting_date,
			Sum(JEA.debit - JEA.credit).as_("amount"),
		)
		.where(
			(JE.docstatus == 1)
			& (JEA.reference_type == "Purchase Invoice")
			& (JEA.reference_name.isin(bill_names))
			& (JE.posting_date <= as_on)
		)
		.groupby(JEA.reference_name, JE.name, JE.posting_date)
		.run(as_dict=True)
	)
	common = journals_with_customer_line([r.voucher_no for r in je_rows])
	for row in je_rows:
		row.voucher_type = "Journal Entry"
		row.mode = common.get(row.voucher_no) or _("Journal Entry")
		result[row.bill].append(row)

	PI = DocType("Purchase Invoice")
	for row in (
		frappe.qb.from_(PI)
		.select(
			PI.return_against.as_("bill"),
			PI.name.as_("voucher_no"),
			PI.posting_date,
			(-PI.base_grand_total).as_("amount"),
		)
		.where(
			(PI.docstatus == 1)
			& (PI.is_return == 1)
			& (PI.return_against.isin(bill_names))
			& (PI.posting_date <= as_on)
		)
		.run(as_dict=True)
	):
		row.voucher_type = "Purchase Invoice"
		row.mode = _("Debit Note")
		result[row.bill].append(row)

	for rows in result.values():
		rows.sort(key=lambda r: (r.posting_date, r.voucher_no))
	return result


AUTO_COMMON_PARTY = f"{COMMON_PARTY} (Auto)"


def journals_with_customer_line(names):
	"""Journal entries that also carry a Customer line, mapped to their mode label.

	ERPNext marks the entries it creates from a Party Link as system generated;
	those show as "Common Party (Auto)", manual contra JVs as "Common Party".
	"""
	if not names:
		return {}
	JE, JEA = DocType("Journal Entry"), DocType("Journal Entry Account")
	rows = (
		frappe.qb.from_(JEA)
		.join(JE)
		.on(JEA.parent == JE.name)
		.select(JE.name, JE.is_system_generated)
		.distinct()
		.where(JEA.parent.isin(list(set(names))) & (JEA.party_type == "Customer"))
		.run(as_dict=True)
	)
	return {r.name: AUTO_COMMON_PARTY if r.is_system_generated else COMMON_PARTY for r in rows}


def get_unallocated(suppliers, filters, as_on):
	"""Payments to each vendor that are not linked to any bill."""
	result = defaultdict(list)
	if not suppliers:
		return result

	PE = DocType("Payment Entry")
	for row in (
		frappe.qb.from_(PE)
		.select(
			PE.party.as_("supplier"),
			PE.name.as_("voucher_no"),
			PE.posting_date,
			PE.mode_of_payment,
			(PE.unallocated_amount * PE.source_exchange_rate).as_("amount"),
		)
		.where(
			(PE.docstatus == 1)
			& (PE.company == filters.company)
			& (PE.party_type == "Supplier")
			& (PE.payment_type == "Pay")
			& (PE.party.isin(suppliers))
			& (PE.unallocated_amount > 0.01)
			& (PE.posting_date <= as_on)
		)
		.run(as_dict=True)
	):
		row.voucher_type = "Payment Entry"
		row.mode = row.mode_of_payment or _("Payment Entry")
		result[row.supplier].append(row)

	JE, JEA = DocType("Journal Entry"), DocType("Journal Entry Account")
	je_rows = (
		frappe.qb.from_(JEA)
		.join(JE)
		.on(JEA.parent == JE.name)
		.select(
			JEA.party.as_("supplier"),
			JE.name.as_("voucher_no"),
			JE.posting_date,
			Sum(JEA.debit - JEA.credit).as_("amount"),
		)
		.where(
			(JE.docstatus == 1)
			& (JE.company == filters.company)
			& (JEA.party_type == "Supplier")
			& (JEA.party.isin(suppliers))
			& ((JEA.reference_name.isnull()) | (JEA.reference_name == ""))
			& (JE.posting_date <= as_on)
		)
		.groupby(JEA.party, JE.name, JE.posting_date)
		.having(Sum(JEA.debit - JEA.credit) > 0.01)
		.run(as_dict=True)
	)
	common = journals_with_customer_line([r.voucher_no for r in je_rows])
	for row in je_rows:
		row.voucher_type = "Journal Entry"
		row.mode = common.get(row.voucher_no) or _("Journal Entry")
		result[row.supplier].append(row)

	for rows in result.values():
		rows.sort(key=lambda r: (r.posting_date, r.voucher_no))
	return result


def get_data(filters):
	as_on = min(getdate(filters.to_date), getdate(today()))
	bills = get_bills(filters)
	settlements = get_settlements([b.name for b in bills], as_on)
	payable_days = get_payable_days()

	by_vendor = defaultdict(list)
	vendor_info = {}
	for bill in bills:
		base_date = getdate(bill.bill_date or bill.posting_date) if filters.ageing_based_on == "Supplier Invoice Date" else getdate(bill.posting_date)
		due_date = add_days(base_date, payable_days["Yes" if bill.contract_done == "Yes" else "No"] - 1)

		amount = flt(bill.base_rounded_total) or flt(bill.base_grand_total)
		vouchers = settlements.get(bill.name, [])
		paid = sum(flt(v.amount) for v in vouchers)
		balance = flt(amount - paid, 2)
		paid_late = any(getdate(v.posting_date) > due_date for v in vouchers)

		if balance > 0.01:
			status = OVERDUE if due_date < as_on else NOT_DUE
			days = max(date_diff(as_on, due_date), 0) if status == OVERDUE else 0
		else:
			status = LATE if paid_late else ON_TIME
			last = max((getdate(v.posting_date) for v in vouchers), default=due_date)
			days = max(date_diff(last, due_date), 0)

		if not keep(status, filters.status):
			continue

		by_vendor[bill.supplier].append((bill, base_date, due_date, amount, paid, balance, status, days, vouchers))
		vendor_info[bill.supplier] = bill

	unallocated = get_unallocated(list(by_vendor), filters, as_on)

	data = []
	for supplier, entries in by_vendor.items():
		info = vendor_info[supplier]
		vendor_id = f"V::{supplier}"
		extra = sum(flt(u.amount) for u in unallocated.get(supplier, []))
		data.append(
			{
				"row_id": vendor_id,
				"parent_row": "",
				"indent": 0,
				"label": f"{supplier}: {info.supplier_name}",
				"voucher_type": "Supplier",
				"voucher_no": supplier,
				"pan": info.pan,
				"msme_type": info.msme_type,
				"bill_amount": sum(e[3] for e in entries),
				"paid_amount": sum(e[4] for e in entries),
				"balance": flt(sum(e[5] for e in entries) - extra, 2),
				"status": worst_status([e[6] for e in entries]),
				"is_vendor": 1,
			}
		)
		for bill, base_date, due_date, amount, paid, balance, status, days, vouchers in entries:
			bill_id = f"B::{bill.name}"
			data.append(
				{
					"row_id": bill_id,
					"parent_row": vendor_id,
					"indent": 1,
					"label": bill.name,
					"voucher_type": "Purchase Invoice",
					"voucher_no": bill.name,
					"date": base_date,
					"due_date": due_date,
					"bill_amount": amount,
					"paid_amount": paid,
					"balance": balance,
					"days": days,
					"status": status,
				}
			)
			for v in vouchers:
				data.append(
					{
						"row_id": f"P::{bill.name}::{v.voucher_no}",
						"parent_row": bill_id,
						"indent": 2,
						"label": v.voucher_no,
						"voucher_type": v.voucher_type,
						"voucher_no": v.voucher_no,
						"date": v.posting_date,
						"paid_amount": flt(v.amount),
						"mode": v.mode,
						"days": date_diff(v.posting_date, base_date),
						"status": _("Within Due") if getdate(v.posting_date) <= due_date else _("After Due"),
					}
				)

		if unallocated.get(supplier):
			un_id = f"U::{supplier}"
			data.append(
				{
					"row_id": un_id,
					"parent_row": vendor_id,
					"indent": 1,
					"label": _("Unallocated (not linked to any bill)"),
					"paid_amount": extra,
					"status": _("Reconcile"),
					"is_unallocated": 1,
				}
			)
			for u in unallocated[supplier]:
				data.append(
					{
						"row_id": f"UP::{supplier}::{u.voucher_no}",
						"parent_row": un_id,
						"indent": 2,
						"label": u.voucher_no,
						"voucher_type": u.voucher_type,
						"voucher_no": u.voucher_no,
						"date": u.posting_date,
						"paid_amount": flt(u.amount),
						"mode": u.mode,
						"status": _("Reconcile"),
					}
				)
	return data


def keep(status, wanted):
	if not wanted or wanted == "All":
		return True
	if wanted == "Late / Overdue":
		return status in (LATE, OVERDUE)
	if wanted == "Pending":
		return status in (OVERDUE, NOT_DUE)
	return status == wanted


def worst_status(statuses):
	for s in (OVERDUE, LATE, NOT_DUE, ON_TIME):
		if s in statuses:
			return s
	return ""

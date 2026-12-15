# Copyright (c) 2024, Sigzen Msme and contributors
# For license information, please see license.txt

from collections import defaultdict

import frappe
from frappe import _
from frappe.query_builder import DocType
from frappe.query_builder.functions import Sum
from frappe.utils import add_days, date_diff, flt, getdate, today

# Section 43B(h) covers Micro and Small enterprises only.
COVERED_MSME_TYPES = ("Micro", "Small")
COMMON_PARTY = "Common Party"


def execute(filters=None):
	filters = frappe._dict(filters or {})
	return get_columns(filters), get_data(filters)


def get_columns(filters):
	date_column = (
		{"fieldname": "posting_date", "label": _("Posting Date"), "fieldtype": "Date", "width": 110}
		if filters.ageing_based_on != "Supplier Invoice Date"
		else {"fieldname": "bill_date", "label": _("Supplier Invoice Date"), "fieldtype": "Date", "width": 110}
	)
	return [
		{"fieldname": "purchase_id", "label": _("Purchase Invoice"), "fieldtype": "Link", "options": "Purchase Invoice", "width": 170},
		{"fieldname": "supplier", "label": _("Supplier Code"), "fieldtype": "Link", "options": "Supplier", "width": 120},
		{"fieldname": "supplier_name", "label": _("Supplier Name"), "fieldtype": "Data", "width": 180},
		{"fieldname": "pan", "label": _("PAN"), "fieldtype": "Data", "width": 110},
		{"fieldname": "udyam_no", "label": _("Udyam No"), "fieldtype": "Data", "width": 170},
		{"fieldname": "msme_type", "label": _("MSME Type"), "fieldtype": "Data", "width": 90},
		{"fieldname": "contract_yes_no", "label": _("MSME Contract Done"), "fieldtype": "Data", "width": 90},
		{"fieldname": "supplier_no", "label": _("Supplier Invoice No"), "fieldtype": "Data", "width": 130},
		date_column,
		{"fieldname": "due_date", "label": _("MSME Due Date"), "fieldtype": "Date", "width": 110},
		{"fieldname": "invoice_amount", "label": _("Invoice Amount"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "paid_amount_before", "label": _("Paid On or Before Due Date"), "fieldtype": "Currency", "width": 140},
		{"fieldname": "paid_amount_after", "label": _("Paid After Due Date"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "outstanding", "label": _("Current Outstanding"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "disallowed_amount", "label": _("Disallowed Amount"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "days_delayed", "label": _("Days Delayed"), "fieldtype": "Int", "width": 90},
	]


def get_invoices(filters):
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
			PI.outstanding_amount,
			PI.conversion_rate,
			(Supplier.pan if has_pan else Supplier.tax_id).as_("pan"),
			Supplier.custom_msme_registration_no.as_("udyam_no"),
			Supplier.custom_contract_done,
			Supplier.custom_msme_type,
			Supplier.custom_udyam_registration_date,
		)
		.where(
			(PI.docstatus == 1)
			& (PI.is_return == 0)
			& (PI.company == filters.company)
			& (PI.posting_date.between(filters.from_date, filters.to_date))
			& (Supplier.custom_msme_registered == "Yes")
			& (Supplier.custom_msme_type.isin(COVERED_MSME_TYPES))
		)
		.orderby(PI.posting_date)
	)

	if filters.supplier:
		query = query.where(PI.supplier == filters.supplier)
	if filters.supplier_group:
		query = query.where(Supplier.supplier_group == filters.supplier_group)
	if filters.custom_msme_type:
		query = query.where(Supplier.custom_msme_type == filters.custom_msme_type)
	if filters.custom_contract_done:
		query = query.where(Supplier.custom_contract_done == filters.custom_contract_done)

	return query.run(as_dict=True)


def get_payments(invoice_names):
	"""Amounts allocated to each invoice by submitted Payment Entries and Journal Entries, in company currency."""
	payments = defaultdict(list)
	if not invoice_names:
		return payments

	PE = DocType("Payment Entry")
	PER = DocType("Payment Entry Reference")
	pe_rows = (
		frappe.qb.from_(PER)
		.join(PE)
		.on(PER.parent == PE.name)
		.select(
			PER.reference_name,
			PE.posting_date,
			PE.mode_of_payment.as_("mode"),
			Sum(PER.allocated_amount * PER.exchange_rate).as_("amount"),
		)
		.where(
			(PE.docstatus == 1)
			& (PER.reference_doctype == "Purchase Invoice")
			& (PER.reference_name.isin(invoice_names))
		)
		.groupby(PER.reference_name, PE.posting_date, PE.mode_of_payment)
		.run(as_dict=True)
	)

	JE = DocType("Journal Entry")
	JEA = DocType("Journal Entry Account")
	je_rows = (
		frappe.qb.from_(JEA)
		.join(JE)
		.on(JEA.parent == JE.name)
		.select(
			JEA.reference_name,
			JE.name.as_("journal_entry"),
			JE.posting_date,
			Sum(JEA.debit - JEA.credit).as_("amount"),
		)
		.where(
			(JE.docstatus == 1)
			& (JEA.reference_type == "Purchase Invoice")
			& (JEA.reference_name.isin(invoice_names))
		)
		.groupby(JEA.reference_name, JE.name, JE.posting_date)
		.run(as_dict=True)
	)

	# A Party Link journal entry settles the bill against the same party's
	# receivable (common party). Form I reports it under TReDS (i).
	journal_entries = list({row.journal_entry for row in je_rows})
	common_party_jes = set()
	if journal_entries:
		# Only entries ERPNext created from a Party Link (system generated) count;
		# manual contra JVs stay under "Journal Entry".
		common_party_jes = set(
			frappe.qb.from_(JEA)
			.join(JE)
			.on(JEA.parent == JE.name)
			.select(JEA.parent)
			.distinct()
			.where(
				(JEA.parent.isin(journal_entries))
				& (JEA.party_type == "Customer")
				& (JE.is_system_generated == 1)
			)
			.run(pluck=True)
		)
	for row in je_rows:
		row.mode = COMMON_PARTY if row.journal_entry in common_party_jes else "Journal Entry"

	# Debit notes settle the invoice as of their posting date.
	PI = DocType("Purchase Invoice")
	return_rows = (
		frappe.qb.from_(PI)
		.select(
			PI.return_against.as_("reference_name"),
			PI.posting_date,
			(-Sum(PI.base_grand_total)).as_("amount"),
		)
		.where((PI.docstatus == 1) & (PI.is_return == 1) & (PI.return_against.isin(invoice_names)))
		.groupby(PI.return_against, PI.posting_date)
		.run(as_dict=True)
	)

	for row in pe_rows + je_rows + return_rows:
		if flt(row.amount):
			payments[row.reference_name].append(row)
	return payments


def get_payable_days():
	settings = frappe.get_cached_doc("MSME Settings")
	return {"Yes": settings.yes or 45, "No": settings.no or 15}


def get_data(filters):
	invoices = get_invoices(filters)
	payments = get_payments([inv.name for inv in invoices])
	payable_days = get_payable_days()
	as_on = getdate(today())

	data = []
	for inv in invoices:
		if filters.ageing_based_on == "Supplier Invoice Date":
			base_date = inv.bill_date or inv.posting_date
		else:
			base_date = inv.posting_date or inv.bill_date
		base_date = getdate(base_date)

		# Invoices from before the supplier became an MSME are not covered.
		if inv.custom_udyam_registration_date and base_date < getdate(inv.custom_udyam_registration_date):
			continue

		days = payable_days["Yes" if inv.custom_contract_done == "Yes" else "No"]
		due_date = add_days(base_date, days - 1)

		invoice_amount = flt(inv.base_rounded_total) or flt(inv.base_grand_total)
		paid_before = paid_after = 0.0
		last_late_payment = None
		for p in payments.get(inv.name, []):
			if getdate(p.posting_date) <= due_date:
				paid_before += flt(p.amount)
			else:
				paid_after += flt(p.amount)
				last_late_payment = max(last_late_payment or p.posting_date, p.posting_date)

		outstanding = max(flt(inv.outstanding_amount) * flt(inv.conversion_rate or 1), 0)
		unpaid_overdue = outstanding if due_date < as_on else 0

		# Fully paid within the due date, or not yet due: compliant.
		if flt(invoice_amount - paid_before, 2) <= 0.01 or (not paid_after and not unpaid_overdue):
			continue

		delay_until = as_on if unpaid_overdue else getdate(last_late_payment)
		data.append(
			{
				"purchase_id": inv.name,
				"supplier": inv.supplier,
				"supplier_name": inv.supplier_name,
				"pan": inv.pan,
				"udyam_no": inv.udyam_no,
				"msme_type": inv.custom_msme_type,
				"contract_yes_no": inv.custom_contract_done,
				"supplier_no": inv.bill_no,
				"posting_date": inv.posting_date,
				"bill_date": inv.bill_date,
				"due_date": due_date,
				"invoice_amount": invoice_amount,
				"paid_amount_before": paid_before,
				"paid_amount_after": paid_after,
				"outstanding": outstanding,
				"disallowed_amount": paid_after + unpaid_overdue,
				"days_delayed": max(date_diff(delay_until, due_date), 0),
			}
		)
	return data

# Copyright (c) 2026, Vivek Choudhary and contributors
# For license information, please see license.txt

"""MSME Form I (half-yearly return to MCA), in the notified layout:

(a) S.No. (b) Name of MSE supplier (c) PAN
(d) Paid within 45 days: (i) through TReDS (common-party set-off), (ii) other modes - No. and Amount
(e) Paid after 45 days - No. and Amount
(f) Outstanding for 45 days or less - No. and Amount
(g) Outstanding for more than 45 days - No. and Amount
(h) Reason for delay in payment / amount outstanding
"""

import frappe
from frappe import _
from frappe.utils import date_diff, flt, getdate

from msme_compliance.msme_compliance.report.msme_compliance_register.msme_compliance_register import (
	get_invoices,
)
from msme_compliance.msme_compliance.report.msme_non_compliance.msme_non_compliance import (
	COMMON_PARTY,
	get_payments,
)

FORM_I_DAYS = 45
BUCKETS = ("treds", "other", "after", "os_upto_45", "os_over_45")


def execute(filters=None):
	filters = frappe._dict(filters or {})
	return get_columns(), get_data(filters)


def get_columns():
	def pair(key, head):
		return [
			{"fieldname": f"{key}_no", "label": _("No.") + f" - {head}", "fieldtype": "Int", "width": 90},
			{"fieldname": f"{key}_amt", "label": _("Amount (Rs.)") + f" - {head}", "fieldtype": "Currency", "width": 140},
		]

	return [
		{"fieldname": "sr", "label": _("(a) S.No."), "fieldtype": "Data", "width": 60},
		{"fieldname": "supplier", "label": _("Supplier Code"), "fieldtype": "Link", "options": "Supplier", "width": 110},
		{"fieldname": "supplier_name", "label": _("(b) Name of MSE Supplier"), "fieldtype": "Data", "width": 230},
		{"fieldname": "pan", "label": _("(c) PAN of the Supplier"), "fieldtype": "Data", "width": 120},
		*pair("treds", _("(d)(i) Paid within 45 days through TReDS")),
		*pair("other", _("(d)(ii) Paid within 45 days other mode")),
		*pair("after", _("(e) Paid after 45 days")),
		*pair("os_upto_45", _("(f) Outstanding 45 days or less")),
		*pair("os_over_45", _("(g) Outstanding more than 45 days")),
		{"fieldname": "reason", "label": _("(h) Reason for delay / amount outstanding"), "fieldtype": "Data", "width": 220},
	]


def get_data(filters):
	from_date, to_date = getdate(filters.from_date), getdate(filters.to_date)
	invoices = get_invoices(filters, from_start=False)
	payments = get_payments([inv.name for inv in invoices])

	suppliers = {}
	for inv in invoices:
		base_date = getdate(inv.bill_date or inv.posting_date) if filters.ageing_based_on == "Supplier Invoice Date" else getdate(inv.posting_date)
		if inv.udyam_date and base_date < getdate(inv.udyam_date):
			continue

		amount = flt(inv.base_rounded_total) or flt(inv.base_grand_total)
		in_period = dict.fromkeys(BUCKETS, 0.0)
		paid_till_end = 0.0
		for p in payments.get(inv.name, []):
			pay_date = getdate(p.posting_date)
			if pay_date > to_date:
				continue
			paid_till_end += flt(p.amount)
			if pay_date < from_date:
				continue
			if date_diff(pay_date, base_date) <= FORM_I_DAYS:
				# Party Link (auto) set-off goes under TReDS (i); every other payment is "other mode".
				key = "treds" if p.get("mode") == COMMON_PARTY else "other"
			else:
				key = "after"
			in_period[key] += flt(p.amount)

		unpaid = flt(amount - paid_till_end, 2)
		if unpaid > 0.01:
			in_period["os_upto_45" if date_diff(to_date, base_date) <= FORM_I_DAYS else "os_over_45"] += unpaid

		if not any(abs(v) > 0.01 for v in in_period.values()):
			continue

		row = suppliers.get(inv.supplier)
		if not row:
			row = suppliers[inv.supplier] = frappe._dict(
				supplier=inv.supplier, supplier_name=inv.supplier_name, pan=inv.pan
			)
			for key in BUCKETS:
				row[f"{key}_no"] = 0
				row[f"{key}_amt"] = 0.0
		for key, value in in_period.items():
			if abs(value) > 0.01:
				row[f"{key}_no"] += 1
				row[f"{key}_amt"] += value

	data = sorted(suppliers.values(), key=lambda r: (r.supplier_name or "").upper())
	for i, row in enumerate(data, 1):
		row.sr = str(i)
		if row.os_over_45_amt:
			row.reason = ""  # to be filled in by the company before filing
		elif row.os_upto_45_amt:
			row.reason = _("Amount yet not due")

	if data:
		total = frappe._dict(supplier_name=_("Total"), bold=1)
		for key in BUCKETS:
			total[f"{key}_no"] = sum(r[f"{key}_no"] for r in data)
			total[f"{key}_amt"] = flt(sum(r[f"{key}_amt"] for r in data), 2)
		data.append(total)
	return data

# Copyright (c) 2026, Vivek Choudhary and contributors
# For license information, please see license.txt

"""Excel export of MSME Form I in the MCA layout, with the three-row merged header."""

import json
from io import BytesIO

import frappe
from frappe import _
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from msme_compliance.msme_compliance.report.msme_form_i.msme_form_i import execute

REPORT_NAME = "MSME Form I"
HEADER_FILL = PatternFill("solid", fgColor="DCE6F1")
THIN = Side(style="thin", color="000000")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)

# (first column, last column, first row, last row, text)
HEADER_CELLS = [
	(1, 1, 1, 3, "(a)\nS.No."),
	(2, 2, 1, 3, "(b)\nName of MSE Supplier"),
	(3, 3, 1, 3, "(c)\nPAN of the Supplier"),
	(4, 7, 1, 1, "(d)\nPaid within 45 days"),
	(4, 5, 2, 2, "Through TReDS\n(i)"),
	(6, 7, 2, 2, "Other mode of payments\n(ii)"),
	(8, 9, 1, 2, "(e)\nPaid after 45 days"),
	(10, 11, 1, 2, "(f)\nOutstanding for 45 days or less"),
	(12, 13, 1, 2, "(g)\nOutstanding for more than 45 days"),
	(14, 14, 1, 3, "(h)\nReason for delay in payment / amount outstanding"),
	(4, 4, 3, 3, "No.\n\nThrough TReDS"),
	(5, 5, 3, 3, "Amount\n(Rs.)\n\nThrough TReDS"),
	(6, 6, 3, 3, "No.\n\nOther mode of payments"),
	(7, 7, 3, 3, "Amount\n(Rs.)\n\nOther mode of payments"),
	(8, 8, 3, 3, "No.\n\nPaid after 45 days"),
	(9, 9, 3, 3, "Amount\n(Rs.)\n\nPaid after 45 days"),
	(10, 10, 3, 3, "No.\n\nOutstanding for 45 days or less"),
	(11, 11, 3, 3, "Amount\n(Rs.)\n\nOutstanding for 45 days or less"),
	(12, 12, 3, 3, "No.\n\nOutstanding for more than 45 days"),
	(13, 13, 3, 3, "Amount\n(Rs.)\n\nOutstanding for more than 45 days"),
]
COLUMN_WIDTHS = [8, 40, 16, 10, 16, 12, 16, 12, 16, 14, 16, 14, 16, 34]
DATA_FIELDS = [
	"sr", "supplier_name", "pan",
	"treds_no", "treds_amt", "other_no", "other_amt", "after_no", "after_amt",
	"os_upto_45_no", "os_upto_45_amt", "os_over_45_no", "os_over_45_amt", "reason",
]


@frappe.whitelist()
def download(filters):
	report = frappe.get_doc("Report", REPORT_NAME)
	if not report.is_permitted():
		frappe.throw(_("You are not permitted to view the {0} report.").format(REPORT_NAME), frappe.PermissionError)
	if not frappe.has_permission(report.ref_doctype, "export"):
		frappe.throw(_("You are not permitted to export {0}.").format(_(report.ref_doctype)), frappe.PermissionError)

	filters = frappe._dict(json.loads(filters) if isinstance(filters, str) else filters)
	_columns, data = execute(filters)

	frappe.response.filename = f"MSME Form I {filters.from_date} to {filters.to_date}.xlsx"
	frappe.response.filecontent = build_workbook(data)
	frappe.response.type = "binary"


def build_workbook(data):
	wb = Workbook()
	ws = wb.active
	ws.title = "MSME Form I"

	for first_col, last_col, first_row, last_row, text in HEADER_CELLS:
		if (first_col, first_row) != (last_col, last_row):
			ws.merge_cells(start_row=first_row, start_column=first_col, end_row=last_row, end_column=last_col)
		ws.cell(row=first_row, column=first_col, value=text)

	for row in ws.iter_rows(min_row=1, max_row=3, min_col=1, max_col=len(DATA_FIELDS)):
		for cell in row:
			cell.font = Font(bold=True)
			cell.fill = HEADER_FILL
			cell.alignment = CENTER
			cell.border = BORDER

	for i, width in enumerate(COLUMN_WIDTHS, 1):
		ws.column_dimensions[get_column_letter(i)].width = width
	ws.row_dimensions[1].height = 45
	ws.row_dimensions[2].height = 45
	ws.row_dimensions[3].height = 110

	for r, row in enumerate(data, 4):
		is_total = bool(row.get("bold"))
		for c, field in enumerate(DATA_FIELDS, 1):
			value = row.get(field)
			if field == "sr" and value:
				value = int(value)
			elif field.endswith("_no"):
				value = int(value or 0)
			elif field.endswith("_amt"):
				value = float(value or 0)
			cell = ws.cell(row=r, column=c, value=value)
			cell.border = BORDER
			if field.endswith("_amt"):
				cell.number_format = "0.00"
			if field not in ("supplier_name", "reason") or is_total:
				cell.alignment = Alignment(horizontal="center" if field in ("sr", "pan", "reason") or field.endswith("_no") else "right")
			if is_total:
				cell.font = Font(bold=True)

	ws.freeze_panes = "D4"
	out = BytesIO()
	wb.save(out)
	return out.getvalue()

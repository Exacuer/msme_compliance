import re

import frappe
from frappe import _

UDYAM_PATTERN = re.compile(r"^UDYAM-[A-Z]{2}-\d{2}-\d{7}$")


def validate_msme_details(doc, method=None):
	if doc.get("custom_msme_registered") != "Yes" or not doc.get("custom_msme_registration_no"):
		return

	# Old records may hold Udyog Aadhaar numbers: check only new or changed values.
	if not doc.is_new() and not doc.has_value_changed("custom_msme_registration_no"):
		return

	reg_no = doc.custom_msme_registration_no.strip().upper()
	if not UDYAM_PATTERN.match(reg_no):
		frappe.throw(
			_("MSME Registration No {0} is not valid. Use the Udyam format, for example UDYAM-MH-01-0001234.").format(
				frappe.bold(doc.custom_msme_registration_no)
			),
			title=_("Invalid Udyam Number"),
		)
	doc.custom_msme_registration_no = reg_no

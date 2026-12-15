# Copyright (c) 2024, Sigzen Msme and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

# MSMED Act, Section 15: 15 days without a written agreement, at most 45 days with one.
MAX_DAYS_WITH_CONTRACT = 45
MAX_DAYS_WITHOUT_CONTRACT = 15


class MSMESettings(Document):
	def validate(self):
		self.check_days("yes", MAX_DAYS_WITH_CONTRACT)
		self.check_days("no", MAX_DAYS_WITHOUT_CONTRACT)

	def check_days(self, fieldname, limit):
		value = self.get(fieldname)
		label = _(self.meta.get_label(fieldname))
		if not value or value < 1:
			frappe.throw(_("{0} must be at least 1 day.").format(label))
		if value > limit:
			frappe.throw(_("{0} cannot be more than {1} days under the MSMED Act.").format(label, limit))

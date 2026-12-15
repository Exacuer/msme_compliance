"""Keep the MSME tab in place on the Supplier form.

Other apps on a site may ship their own Supplier "field_order" property setter and
re-sync it on every migrate. That list does not know our fields, so the MSME tab
disappears. After each migrate we put our block back right after the Details tab.
"""

import json

import frappe

MSME_FIELDS = [
	"custom_msme_tab",
	"custom_msme_registered",
	"custom_msme_type",
	"custom_msme_registration_no",
	"custom_msme_column_break",
	"custom_udyam_registration_date",
	"custom_udyam_certificate",
	"custom_contract_done",
	"custom_msme_contract",
]


def ensure_supplier_layout():
	name = frappe.db.get_value(
		"Property Setter", {"doc_type": "Supplier", "property": "field_order", "field_name": ["in", ("", None)]}
	) or frappe.db.get_value("Property Setter", {"doc_type": "Supplier", "property": "field_order"})
	if not name:
		return  # no saved order: insert_after on the custom fields decides the place

	existing = set(frappe.get_all("Custom Field", {"dt": "Supplier", "fieldname": ["in", MSME_FIELDS]}, pluck="fieldname"))
	block = [f for f in MSME_FIELDS if f in existing]
	if not block:
		return

	order = json.loads(frappe.db.get_value("Property Setter", name, "value") or "[]")
	rest = [f for f in order if f not in block]
	new_order = rest[: next_tab_after_details(rest)] + block + rest[next_tab_after_details(rest) :]
	if new_order != order:
		frappe.db.set_value("Property Setter", name, "value", json.dumps(new_order))
		frappe.clear_cache(doctype="Supplier")


def next_tab_after_details(order):
	"""Index of the first Tab Break after details_tab, so our tab sits right after Details."""
	meta = frappe.get_meta("Supplier")
	# A saved order may leave out details_tab; Frappe then keeps it at the top,
	# so the Details tab starts at the beginning of the list.
	start = order.index("details_tab") + 1 if "details_tab" in order else 0
	for i in range(start, len(order)):
		if order[i] in ("overview_tab", "details_tab"):
			continue
		df = meta.get_field(order[i])
		if df and df.fieldtype == "Tab Break":
			return i
	return len(order)

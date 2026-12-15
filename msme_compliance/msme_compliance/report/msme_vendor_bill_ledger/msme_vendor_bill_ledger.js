// Copyright (c) 2026, Vivek Choudhary and contributors
// For license information, please see license.txt

const STATUS_COLORS = {
	"On Time": "var(--green-600)",
	"Within Due": "var(--green-600)",
	"Paid Late": "var(--red-600)",
	"After Due": "var(--red-600)",
	Overdue: "var(--red-600)",
	"Not Due": "var(--yellow-600)",
	Reconcile: "var(--orange-600)",
};

frappe.query_reports["MSME Vendor Bill Ledger"] = {
	filters: [
		{
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company",
			reqd: 1,
			default: frappe.defaults.get_user_default("Company"),
		},
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			reqd: 1,
			default: frappe.defaults.get_user_default("year_start_date"),
		},
		{
			fieldname: "to_date",
			label: __("To Date / As On"),
			fieldtype: "Date",
			reqd: 1,
			default: frappe.defaults.get_user_default("year_end_date"),
		},
		{
			fieldname: "supplier",
			label: __("Supplier"),
			fieldtype: "Link",
			options: "Supplier",
		},
		{
			fieldname: "msme_type",
			label: __("MSME Type"),
			fieldtype: "Select",
			options: "\nMicro\nSmall",
		},
		{
			fieldname: "status",
			label: __("Bill Status"),
			fieldtype: "Select",
			options: "All\nLate / Overdue\nPending\nOn Time\nPaid Late\nOverdue\nNot Due",
			default: "All",
		},
		{
			fieldname: "ageing_based_on",
			label: __("Due Date Based On"),
			fieldtype: "Select",
			options: "Posting Date\nSupplier Invoice Date",
			default: "Posting Date",
		},
	],

	tree: true,
	name_field: "row_id",
	parent_field: "parent_row",
	initial_depth: 1,

	onload: function (report) {
		if (frappe.model.can_export("Purchase Invoice")) {
			report.page.add_inner_button(__("Export Excel"), () => report.export_report());
		}
	},

	formatter: function (value, row, column, data, default_formatter) {
		if (data && !data.indent && column.fieldname === "pan" && !data.pan) {
			return `<span style="color: var(--red-600); font-weight: 600">${__("Missing")}</span>`;
		}
		value = default_formatter(value, row, column, data);
		if (!data) return value;
		if (column.fieldname === "status" && STATUS_COLORS[data.status]) {
			value = `<span style="color: ${STATUS_COLORS[data.status]}; font-weight: 600">${value}</span>`;
		}
		if (data.is_vendor || data.is_unallocated) {
			value = `<b>${value}</b>`;
		}
		return value;
	},
};

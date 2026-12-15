// Copyright (c) 2026, Vivek Choudhary and contributors
// For license information, please see license.txt

frappe.query_reports["MSME Compliance Register"] = {
	filters: [
		{
			fieldname: "view",
			label: __("Report View"),
			fieldtype: "Select",
			options: [
				"Invoice-wise (43B(h) / Form 3CD)",
				"Schedule III Disclosure",
			],
			default: "Invoice-wise (43B(h) / Form 3CD)",
			reqd: 1,
		},
		{
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company",
			reqd: 1,
			default: frappe.defaults.get_user_default("Company"),
		},
		{
			fieldname: "fiscal_year",
			label: __("Fiscal Year"),
			fieldtype: "Link",
			options: "Fiscal Year",
			on_change: function (report) {
				const fiscal_year = report.get_filter_value("fiscal_year");
				if (!fiscal_year) return;
				frappe.db
					.get_value("Fiscal Year", fiscal_year, ["year_start_date", "year_end_date"])
					.then(({ message }) => {
						report.set_filter_value({
							from_date: message.year_start_date,
							to_date: message.year_end_date,
						});
					});
			},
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
			fieldname: "supplier_group",
			label: __("Supplier Group"),
			fieldtype: "Link",
			options: "Supplier Group",
		},
		{
			fieldname: "msme_type",
			label: __("MSME Type"),
			fieldtype: "Select",
			options: "\nMicro\nSmall",
		},
		{
			fieldname: "ageing_based_on",
			label: __("Due Date Based On"),
			fieldtype: "Select",
			options: "Posting Date\nSupplier Invoice Date",
			default: "Posting Date",
		},
	],

	formatter: function (value, row, column, data, default_formatter) {
		const must_have = ["pan", "udyam_no"];
		if (data && !data.bold && must_have.includes(column.fieldname) && !data[column.fieldname]) {
			return `<span style="color: var(--red-600); font-weight: 600">${__("Missing")}</span>`;
		}
		value = default_formatter(value, row, column, data);
		if (data && data.bold) {
			value = `<b>${value}</b>`;
		}
		if (data && column.fieldname === "days_delayed" && data.days_delayed > 0) {
			value = `<span style="color: var(--red-600)">${value}</span>`;
		}
		return value;
	},
};

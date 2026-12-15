// Copyright (c) 2026, Vivek Choudhary and contributors
// For license information, please see license.txt

function half_year_dates(period) {
	// Form I periods: April-September and October-March.
	const today = frappe.datetime.str_to_obj(frappe.datetime.get_today());
	const fy_start = today.getMonth() >= 3 ? today.getFullYear() : today.getFullYear() - 1;
	return period === "Apr - Sep"
		? [`${fy_start}-04-01`, `${fy_start}-09-30`]
		: [`${fy_start}-10-01`, `${fy_start + 1}-03-31`];
}

frappe.query_reports["MSME Form I"] = {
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
			fieldname: "half_year",
			label: __("Half Year (current FY)"),
			fieldtype: "Select",
			options: "\nApr - Sep\nOct - Mar",
			on_change: function (report) {
				const period = report.get_filter_value("half_year");
				if (!period) return;
				const [from_date, to_date] = half_year_dates(period);
				report.set_filter_value({ from_date, to_date });
			},
		},
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			reqd: 1,
			default: half_year_dates(new Date().getMonth() >= 3 && new Date().getMonth() <= 8 ? "Apr - Sep" : "Oct - Mar")[0],
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
			reqd: 1,
			default: half_year_dates(new Date().getMonth() >= 3 && new Date().getMonth() <= 8 ? "Apr - Sep" : "Oct - Mar")[1],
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
			fieldname: "ageing_based_on",
			label: __("45 Days Counted From"),
			fieldtype: "Select",
			options: "Posting Date\nSupplier Invoice Date",
			default: "Posting Date",
		},
	],

	onload: function (report) {
		// Same export as Menu > Export, shown only to roles allowed to export Purchase Invoice.
		if (frappe.model.can_export("Purchase Invoice")) {
			report.page.add_inner_button(__("Export Excel"), () => {
				const filters = report.get_values();
				if (!filters) return;
				open_url_post(
					"/api/method/msme_compliance.msme_compliance.report.msme_form_i.export.download",
					{ filters: JSON.stringify(filters) }
				);
			});
		}
	},

	formatter: function (value, row, column, data, default_formatter) {
		if (data && !data.bold && column.fieldname === "pan" && !data.pan) {
			return `<span style="color: var(--red-600); font-weight: 600">${__("Missing")}</span>`;
		}
		value = default_formatter(value, row, column, data);
		if (data && data.bold) {
			value = `<b>${value}</b>`;
		} else if (data && column.fieldname.startsWith("os_over_45") && data.os_over_45_amt) {
			value = `<span style="color: var(--red-600)">${value}</span>`;
		}
		return value;
	},
};

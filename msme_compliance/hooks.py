app_name = "msme_compliance"
app_title = "MSME Compliance"
app_publisher = "Vivek Choudhary"
app_description = "Manage MSME vendor registration, payments, and compliance tracking"
app_email = "choudharyvivek195@gmail.com"
app_license = "mit"

# Apps
# ------------------

required_apps = ["erpnext"]

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "msme_compliance",
# 		"logo": "/assets/msme_compliance/logo.png",
# 		"title": "MSME Compliance",
# 		"route": "/msme_compliance",
# 		"has_permission": "msme_compliance.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/msme_compliance/css/msme_compliance.css"
# app_include_js = "/assets/msme_compliance/js/msme_compliance.js"

# include js, css files in header of web template
# web_include_css = "/assets/msme_compliance/css/msme_compliance.css"
# web_include_js = "/assets/msme_compliance/js/msme_compliance.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "msme_compliance/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "msme_compliance/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "msme_compliance.utils.jinja_methods",
# 	"filters": "msme_compliance.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "msme_compliance.install.before_install"
# after_install = "msme_compliance.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "msme_compliance.uninstall.before_uninstall"
# after_uninstall = "msme_compliance.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "msme_compliance.utils.before_app_install"
# after_app_install = "msme_compliance.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "msme_compliance.utils.before_app_uninstall"
# after_app_uninstall = "msme_compliance.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "msme_compliance.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# DocType Class
# ---------------
# Override standard doctype classes

# override_doctype_class = {
# 	"ToDo": "custom_app.overrides.CustomToDo"
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"msme_compliance.tasks.all"
# 	],
# 	"daily": [
# 		"msme_compliance.tasks.daily"
# 	],
# 	"hourly": [
# 		"msme_compliance.tasks.hourly"
# 	],
# 	"weekly": [
# 		"msme_compliance.tasks.weekly"
# 	],
# 	"monthly": [
# 		"msme_compliance.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "msme_compliance.install.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "msme_compliance.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "msme_compliance.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["msme_compliance.utils.before_request"]
# after_request = ["msme_compliance.utils.after_request"]

# Job Events
# ----------
# before_job = ["msme_compliance.utils.before_job"]
# after_job = ["msme_compliance.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"msme_compliance.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }


# Fixtures
# --------
fixtures = [
	{
		"dt": "Custom Field",
		"filters": [
			[
				"name",
				"in",
				[
					"Supplier-custom_msme_tab",
					"Supplier-custom_msme_registered",
					"Supplier-custom_msme_type",
					"Supplier-custom_msme_registration_no",
					"Supplier-custom_msme_column_break",
					"Supplier-custom_udyam_registration_date",
					"Supplier-custom_udyam_certificate",
					"Supplier-custom_contract_done",
					"Supplier-custom_msme_contract",
				],
			]
		],
	}
]

doc_events = {
	"Supplier": {
		"validate": "msme_compliance.msme_compliance.supplier.validate_msme_details",
	}
}

after_migrate = ["msme_compliance.msme_compliance.layout.ensure_supplier_layout"]
after_install = "msme_compliance.msme_compliance.layout.ensure_supplier_layout"

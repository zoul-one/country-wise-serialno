app_name = "country_wise_serialno"
app_title = "Country Wise Serialno"
app_publisher = "Zoul Technologies Pvt Ltd"
app_description = "Frappe App for erpnext serial no is countrywise"
app_email = "erp@zoul.one"
app_license = "mit"

# Apps
# ------------------

required_apps = ["erpnext"]

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "country_wise_serialno",
# 		"logo": "/assets/country_wise_serialno/logo.png",
# 		"title": "Country Wise Serialno",
# 		"route": "/country_wise_serialno",
# 		"has_permission": "country_wise_serialno.api.permission.has_app_permission",
# 	}
# ]

# The dock, the rail down the left of the desk, is a document rather than a hook. Author it in
# Manage Dock on a developer-mode site and press Export to App, and it is written to
# `country_wise_serialno/dock/country_wise_serialno/country_wise_serialno.json` for git to carry. An app that ships none has no
# rail: its sidebar gets a switcher in the header instead.
#
# A companion app, one that extends a host app rather than standing on its own, says so with
# `mount_on` on that same record, and its entries are appended to the host's rail. Mounting keeps
# the companion off the apps screen, so it takes precedence over any add_to_apps_screen above.

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/country_wise_serialno/css/country_wise_serialno.css"
# app_include_js = "/assets/country_wise_serialno/js/country_wise_serialno.js"

# include js, css files in header of web template
# web_include_css = "/assets/country_wise_serialno/css/country_wise_serialno.css"
# web_include_js = "/assets/country_wise_serialno/js/country_wise_serialno.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "country_wise_serialno/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
doctype_js = {"Supplier": "public/js/supplier.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_kanban_js = {"doctype" : "public/js/doctype_kanban.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "country_wise_serialno/public/icons.svg"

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

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
jinja = {"methods": ["country_wise_serialno.barcode.serial_no_barcode"]}

# Installation
# ------------

# before_install = "country_wise_serialno.install.before_install"
after_install = "country_wise_serialno.install.after_install"

# Uninstallation
# ------------

before_uninstall = "country_wise_serialno.install.before_uninstall"
# after_uninstall = "country_wise_serialno.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "country_wise_serialno.utils.before_app_install"
# after_app_install = "country_wise_serialno.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "country_wise_serialno.utils.before_app_uninstall"
# after_app_uninstall = "country_wise_serialno.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "country_wise_serialno.build.after_build"

# To hook into the build process of other apps
# The list of apps being built is passed as an argument

# after_app_build = "country_wise_serialno.build.after_app_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "country_wise_serialno.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["country_wise_serialno.search.awesomebar_results"]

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

# Document Events
# ---------------
# Hook on document methods and events

doc_events = {
	"Supplier": {"validate": "country_wise_serialno.supplier.validate"},
	"Purchase Receipt": {"before_submit": "country_wise_serialno.serial_no.set_country_serial_nos"},
	"Purchase Invoice": {"before_submit": "country_wise_serialno.serial_no.set_country_serial_nos"},
	"Serial and Batch Bundle": {"on_submit": "country_wise_serialno.serial_no.set_purchase_country"},
}

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"country_wise_serialno.tasks.all"
# 	],
# 	"daily": [
# 		"country_wise_serialno.tasks.daily"
# 	],
# 	"hourly": [
# 		"country_wise_serialno.tasks.hourly"
# 	],
# 	"weekly": [
# 		"country_wise_serialno.tasks.weekly"
# 	],
# 	"monthly": [
# 		"country_wise_serialno.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "country_wise_serialno.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "country_wise_serialno.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "country_wise_serialno.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "country_wise_serialno.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["country_wise_serialno.utils.before_request"]
# after_request = ["country_wise_serialno.utils.after_request"]

# Job Events
# ----------
# before_job = ["country_wise_serialno.utils.before_job"]
# after_job = ["country_wise_serialno.utils.after_job"]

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
# 	"country_wise_serialno.auth.validate"
# ]

# on_social_login = "country_wise_serialno.auth.on_social_login"

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

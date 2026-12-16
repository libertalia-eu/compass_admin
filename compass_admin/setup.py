"""The setup of the other Frappe apps of the site (COMPASS REQ-108), run after install and after every migrate.

Each step runs only when its app is installed (compass_admin.app_setup) and is safe to repeat. A Python error stops
install-app or migrate, so a failed step is never silent.
"""
import os

import frappe
from frappe.desk.page.setup_wizard.setup_wizard import setup_complete
from frappe.permissions import add_permission, update_permission_property
from frappe.utils import getdate, nowdate

from compass_admin import app_setup

COMPANY_ADMIN = "Company Admin"
FULL_RIGHTS = ("read", "write", "create", "delete", "report", "export", "import", "share", "print", "email")


def run():
	installed = frappe.get_installed_apps()
	for step in app_setup.steps_for(installed):
		STEPS[step](installed)


def raven_workspace(installed):
	"""The first workspace of Raven carries the company name and has one public channel for everyone (a place like a
	coffee corner, not "general"); Raven counts as set up, so its own wizard does not ask every admin for what is known."""
	name = os.environ.get("COMPASS_COMPANY_NAME") or "Libertalia"
	if not frappe.db.exists("Raven Workspace", {"workspace_name": name}):
		frappe.get_doc(doctype="Raven Workspace", workspace_name=name, type="Public").insert(ignore_permissions=True)
	workspace = frappe.db.get_value("Raven Workspace", {"workspace_name": name})
	channel = os.environ.get("COMPASS_DEFAULT_CHANNEL") or "coffee-station"
	if not frappe.db.exists("Raven Channel", {"workspace": workspace, "channel_name": channel}):
		frappe.get_doc(doctype="Raven Channel", channel_name=channel, type="Public", workspace=workspace).insert(
			ignore_permissions=True
		)
	frappe.db.set_single_value("Raven Settings", "setup_completed", 1)
	frappe.db.set_single_value("Website Settings", "app_name", "Chat")
	frappe.cache.delete_key("bootinfo")


def crm_currency(installed):
	"""CRM without a currency converts every amount to USD with a rate it fetches online (COMPASS REQ-126): it gets the
	currency of the site (COMPASS_CURRENCY, set by the setup of the site). A currency set in CRM stays."""
	currency = frappe.db.get_default("currency")
	if _site_is_set_up() and currency and not frappe.db.get_single_value("FCRM Settings", "currency"):
		frappe.db.set_single_value("FCRM Settings", "currency", currency)


def erpnext_company(installed):
	"""ERPNext gets its company from the customer configuration with the stages of its setup wizard (COMPASS REQ-124): the
	wizard needs System Manager, which no Keycloak group gives. Only once: a site with a company keeps it and its accounts,
	also when the configuration changed. It waits until the site itself is set up (language, country, currency)."""
	if not _site_is_set_up():
		return
	if frappe.db.count("Company"):
		frappe.db.set_value("Installed Application", {"app_name": "erpnext"}, "is_setup_complete", 1)
		return
	chart = os.environ.get("COMPASS_CHART_OF_ACCOUNTS", "")
	if chart not in app_setup.CHARTS:
		frappe.throw(
			f"COMPASS_CHART_OF_ACCOUNTS must be one of {', '.join(app_setup.CHARTS)}, not {chart!r}",
			title="ERPNext company: no chart of accounts",
		)
	name = os.environ.get("COMPASS_COMPANY_NAME") or "Libertalia"
	first, last = app_setup.fiscal_year(getdate(nowdate()), os.environ.get("COMPASS_FISCAL_YEAR_START") or "01-01")
	# The stages read the currency of the System Settings, which the setup of the site keeps as a default value.
	frappe.db.set_single_value("System Settings", "currency", frappe.db.get_default("currency"))
	frappe.db.set_value("Installed Application", {"app_name": "erpnext"}, "is_setup_complete", 0)
	setup_complete(
		{
			"company_name": name,
			"company_abbr": os.environ.get("COMPASS_COMPANY_ABBR") or app_setup.company_abbr(name),
			"chart_of_accounts": app_setup.CHARTS[chart],
			"fy_start_date": str(first),
			"fy_end_date": str(last),
		}
	)
	# setup_complete returns without a word when another setup holds its lock: the company must exist now.
	if not frappe.db.count("Company"):
		frappe.throw("The setup stages of ERPNext ended without a company", title="ERPNext company: not created")


def crm_erpnext_integration(installed):
	"""CRM and ERPNext on one site: the ERPNext integration of CRM is switched on once, so a deal in the status Won creates an
	ERPNext customer (COMPASS REQ-124). Saving it creates Custom Fields, which needs System Manager, so Company Admin cannot.
	Once means while CRM has no ERPNext company: a site where Sales Manager switched it off stays off."""
	company = frappe.defaults.get_global_default("company")
	if "crm" not in installed or not company or frappe.db.get_single_value("ERPNext CRM Settings", "erpnext_company"):
		return
	frappe.db.set_single_value("CRM Settings", "enable_frappe_crm_data_synchronization", 1)
	settings = frappe.get_single("ERPNext CRM Settings")
	settings.update(
		{
			"enabled": 1,
			"is_erpnext_in_different_site": 0,
			"erpnext_company": company,
			"create_customer_on_status_change": 1,
			"deal_status": "Won",
		}
	)
	settings.save(ignore_permissions=True)


def grant_helpdesk_settings_permissions(installed):
	"""Helpdesk shows the Telephony settings to every agent and the email domain field to every agent manager, but grants
	neither role the rights the pages need (COMPASS REQ-031). Workaround: remove it when frappe/helpdesk#4005 is fixed."""
	grants = {"Agent": ["TP Telephony Agent"], "Agent Manager": ["TP Telephony Agent", "Email Domain"]}
	for role, doctypes in grants.items():
		for doctype in doctypes:
			add_permission(doctype, role)
			for permission_type in ("create", "write"):
				update_permission_property(doctype, role, 0, permission_type, 1)


def remove_welcome_ticket(installed):
	"""Helpdesk creates the ticket "Welcome to Helpdesk" on every new site; a customer would take it for a real request
	(COMPASS REQ-079). Only a ticket with exactly that subject goes."""
	for name in frappe.get_all("HD Ticket", filters={"subject": "Welcome to Helpdesk"}, pluck="name"):
		frappe.delete_doc("HD Ticket", name, force=1, ignore_permissions=True)


def company_admin_role(installed):
	"""Company Admin (COMPASS REQ-048) opens Desk and manages the data of every installed app (app_setup.managed_apps),
	but not the login or the code of the site: read only on User and Role (a write right on User would let a Company Admin
	give themselves System Manager); nothing on System Settings and the like, because a role has only what is granted.
	Created here, not as a fixture: Frappe syncs fixtures only after the after_install hooks."""
	if not frappe.db.exists("Role", COMPANY_ADMIN):
		frappe.get_doc(doctype="Role", role_name=COMPANY_ADMIN, desk_access=1).insert(ignore_permissions=True)
	frappe.db.set_value("Role", COMPANY_ADMIN, "desk_access", 1)
	modules = frappe.get_all("Module Def", filters={"app_name": ["in", app_setup.managed_apps(installed)]}, pluck="name")
	doctypes = frappe.get_all("DocType", filters={"module": ["in", modules], "istable": 0, "issingle": 0}, pluck="name")
	for doctype in doctypes:
		# Setting ten rights on every doctype takes minutes; a doctype that already has them is skipped (COMPASS REQ-059).
		if _has_rights(doctype, FULL_RIGHTS):
			continue
		try:
			_grant(doctype, FULL_RIGHTS)
		except Exception as error:  # one doctype that refuses must not keep the others from getting their rights
			print("company_admin_role:", doctype, error)
	for doctype in ("User", "Role"):
		if not _has_rights(doctype, ("read",)):
			_grant(doctype, ("read",))


def app_subdomains(installed):
	"""One subdomain per app (COMPASS REQ-065), such as crm. or chat.: a link in the sites folder to this site, because
	Frappe answers only hosts that exist as a site folder. The site label comes from the stack (COMPASS_FRAPPE_LABEL)."""
	site = frappe.local.site
	for host in app_setup.app_hosts(site, os.environ.get("COMPASS_FRAPPE_LABEL", "team"), installed):
		path = os.path.join(frappe.local.sites_path, host)
		if os.path.islink(path):
			if os.readlink(path) == site:
				continue
			os.remove(path)
		os.symlink(site, path)


def _site_is_set_up():
	"""The setup of the site (language, country, currency, COMPASS REQ-030) is done: before it, after_install of a new site
	sees the defaults of Frappe, such as the currency INR."""
	return bool(frappe.db.get_value("Installed Application", {"app_name": "frappe"}, "is_setup_complete"))


def _has_rights(doctype, rights):
	filters = {"parent": doctype, "role": COMPANY_ADMIN, "permlevel": 0, **{right: 1 for right in rights}}
	return frappe.db.exists("Custom DocPerm", filters)


def _grant(doctype, rights):
	add_permission(doctype, COMPANY_ADMIN)
	for permission_type in rights:
		update_permission_property(doctype, COMPANY_ADMIN, 0, permission_type, 1)


STEPS = {
	"raven_workspace": raven_workspace,
	"crm_currency": crm_currency,
	"erpnext_company": erpnext_company,
	"crm_erpnext_integration": crm_erpnext_integration,
	"grant_helpdesk_settings_permissions": grant_helpdesk_settings_permissions,
	"remove_welcome_ticket": remove_welcome_ticket,
	"company_admin_role": company_admin_role,
	"app_subdomains": app_subdomains,
}

"""Which setup step runs for which installed app (COMPASS REQ-108). No Frappe needed, so it is unit tested."""

from datetime import date, timedelta

# Each step of compass_admin.setup and the app it sets up; an empty app means the step always runs.
STEPS = (
	("raven_workspace", "raven"),
	("crm_currency", "crm"),
	("erpnext_company", "erpnext"),
	("crm_erpnext_integration", "erpnext"),
	("grant_helpdesk_settings_permissions", "helpdesk"),
	("remove_welcome_ticket", "helpdesk"),
	("company_admin_role", ""),
	("app_subdomains", ""),
)
# The Company Admin manages the data of every app but the framework, the login and this app (decision 2026-12-03, issue #207).
NOT_MANAGED_APPS = ("frappe", "compass_sso", "compass_admin")
# The host label under which the site also answers for an app (COMPASS REQ-065).
APP_HOSTS = {"crm": "crm", "helpdesk": "support", "raven": "chat"}


def steps_for(installed: list[str]) -> list[str]:
	return [step for step, app in STEPS if not app or app in installed]


def managed_apps(installed: list[str]) -> list[str]:
	return [app for app in installed if app not in NOT_MANAGED_APPS]


def app_hosts(site: str, label: str, installed: list[str]) -> list[str]:
	"""The host names of the installed apps: the site name with the app label in place of the site label; none for a foreign site."""
	if not label or not site.startswith(label):
		return []
	suffix = site[len(label) :]
	return [host + suffix for app, host in APP_HOSTS.items() if app in installed]


# The German charts of accounts that ERPNext ships, by the value of COMPASS_CHART_OF_ACCOUNTS (COMPASS REQ-124).
CHARTS = {"SKR03": "SKR03 mit Kontonummern", "SKR04": "SKR04 mit Kontonummern"}


def company_abbr(name: str) -> str:
	"""The abbreviation the setup wizard of ERPNext proposes: the first letters of the words of the name."""
	return "".join(word[0] for word in name.split()).upper()


def fiscal_year(today: date, start: str) -> tuple[date, date]:
	"""The fiscal year that holds today, starting on the month and day of start (MM-DD)."""
	month, day = (int(part) for part in start.split("-"))
	first = date(today.year, month, day)
	if first > today:
		first = first.replace(year=today.year - 1)
	return first, first.replace(year=first.year + 1) - timedelta(days=1)


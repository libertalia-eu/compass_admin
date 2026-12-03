"""Which setup step runs for which installed app (COMPASS REQ-108). No Frappe needed, so it is unit tested."""

# Each step of compass_admin.setup and the app it sets up; an empty app means the step always runs.
STEPS = (
	("raven_workspace", "raven"),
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

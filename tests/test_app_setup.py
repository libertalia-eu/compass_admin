"""Unit tests for which setup step runs for which installed app (COMPASS REQ-108). No Frappe needed: python -m unittest."""
import unittest

from compass_admin.app_setup import app_hosts, managed_apps, steps_for

ALL = ["frappe", "telephony", "helpdesk", "crm", "raven", "compass_sso", "compass_admin"]


class StepsForTest(unittest.TestCase):
	def test_all_product_apps_run_every_step(self):
		self.assertEqual(
			steps_for(ALL),
			["raven_workspace", "grant_helpdesk_settings_permissions", "remove_welcome_ticket", "company_admin_role", "app_subdomains"],
		)

	def test_a_missing_app_skips_its_steps(self):
		steps = steps_for([app for app in ALL if app not in ("helpdesk", "raven")])
		self.assertEqual(steps, ["company_admin_role", "app_subdomains"])


class ManagedAppsTest(unittest.TestCase):
	def test_today_the_four_product_apps(self):
		self.assertEqual(managed_apps(ALL), ["telephony", "helpdesk", "crm", "raven"])

	def test_a_customer_app_is_managed_and_a_missing_app_is_not(self):
		self.assertEqual(managed_apps(["frappe", "crm", "customer_app", "compass_sso", "compass_admin"]), ["crm", "customer_app"])


class AppHostsTest(unittest.TestCase):
	def test_hosts_of_the_installed_apps_share_the_suffix(self):
		self.assertEqual(app_hosts("team.libertalia.localhost", "team", ALL), ["crm.libertalia.localhost", "support.libertalia.localhost", "chat.libertalia.localhost"])

	def test_a_missing_app_has_no_host(self):
		self.assertEqual(app_hosts("team.x.test", "team", ["frappe", "crm"]), ["crm.x.test"])

	def test_a_site_without_the_label_gets_no_links(self):
		self.assertEqual(app_hosts("other.x.test", "team", ALL), [])

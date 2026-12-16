"""Unit tests for which setup step runs for which installed app (COMPASS REQ-108). No Frappe needed: python -m unittest."""
import unittest

from datetime import date

from compass_admin.app_setup import app_hosts, company_abbr, fiscal_year, managed_apps, steps_for

ALL = ["frappe", "telephony", "helpdesk", "crm", "raven", "compass_sso", "compass_admin"]


class StepsForTest(unittest.TestCase):
	def test_all_product_apps_run_every_step(self):
		self.assertEqual(
			steps_for(ALL),
			["raven_workspace", "crm_currency", "grant_helpdesk_settings_permissions", "remove_welcome_ticket", "company_admin_role", "app_subdomains"],
		)

	def test_a_missing_app_skips_its_steps(self):
		steps = steps_for([app for app in ALL if app not in ("helpdesk", "raven")])
		self.assertEqual(steps, ["crm_currency", "company_admin_role", "app_subdomains"])


	def test_erpnext_sets_up_its_company_before_the_crm_integration(self):
		steps = steps_for(ALL + ["erpnext"])
		self.assertLess(steps.index("erpnext_company"), steps.index("crm_erpnext_integration"))


class CompanyTest(unittest.TestCase):
	def test_the_abbreviation_is_the_first_letters(self):
		self.assertEqual(company_abbr("Acme Handel GmbH"), "AHG")

	def test_the_fiscal_year_holds_today(self):
		self.assertEqual(fiscal_year(date(2026, 12, 16), "01-01"), (date(2026, 1, 1), date(2026, 12, 31)))
		self.assertEqual(fiscal_year(date(2026, 3, 1), "07-01"), (date(2025, 7, 1), date(2026, 6, 30)))
		self.assertEqual(fiscal_year(date(2026, 7, 1), "07-01"), (date(2026, 7, 1), date(2027, 6, 30)))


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

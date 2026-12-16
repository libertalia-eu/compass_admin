"""Unit tests for the checks of the user management (REQ-088). No Frappe needed: python -m unittest."""
import unittest

from compass_admin import validation


class UsernameTest(unittest.TestCase):
	def test_accepts_lower_case_names(self):
		for name in ("ann", "ann.lee", "a_b-c9", "x" * 64):
			self.assertEqual(validation.username(name), name)

	def test_refuses_the_rest(self):
		for name in ("", "ab", "Ann", "ann lee", "ann/../x", ".ann", "ann.", "x" * 65, None, 5):
			with self.assertRaises(ValueError, msg=repr(name)):
				validation.username(name)


class EmailTest(unittest.TestCase):
	def test_accepts_an_address(self):
		self.assertEqual(validation.email("ann@example.test"), "ann@example.test")

	def test_refuses_the_rest(self):
		for value in ("", "ann", "ann@", "@example.test", "a b@example.test", "ann@example", "a@b.c" + "x" * 260, None):
			with self.assertRaises(ValueError, msg=repr(value)):
				validation.email(value)


class NameTest(unittest.TestCase):
	def test_trims_and_limits(self):
		self.assertEqual(validation.name(" Ann "), "Ann")
		for value in ("", "  ", "x" * 65, None):
			with self.assertRaises(ValueError, msg=repr(value)):
				validation.name(value)


class PasswordTest(unittest.TestCase):
	def test_length_limits(self):
		self.assertEqual(validation.password("x"), "x")
		for value in ("", "x" * 129, None):
			with self.assertRaises(ValueError, msg=repr(value)):
				validation.password(value)


class UserIdTest(unittest.TestCase):
	def test_accepts_a_uuid(self):
		self.assertEqual(validation.user_id("22011c1e-af56-487e-8074-221293b8095f"), "22011c1e-af56-487e-8074-221293b8095f")

	def test_refuses_what_could_change_the_url(self):
		for value in ("", "../users", "22011c1e-af56-487e-8074-221293b8095f/credentials", "22011C1E-AF56-487E-8074-221293B8095F", None):
			with self.assertRaises(ValueError, msg=repr(value)):
				validation.user_id(value)


class LocaleTest(unittest.TestCase):
	def test_accepts_the_languages_of_the_realm(self):
		self.assertEqual(validation.locale("de"), "de")
		self.assertEqual(validation.locale("en"), "en")

	def test_refuses_everything_else(self):
		for value in ("", "fr", "DE", None):
			with self.assertRaises(ValueError, msg=repr(value)):
				validation.locale(value)


class RoleTest(unittest.TestCase):
	def test_only_the_roles_of_the_apps(self):
		self.assertEqual(validation.role("crm", "CRM Admin"), ("crm", "CRM Admin"))
		for client, name in (("compass-admin", "Company Admin"), ("realm-management", "manage-clients"), ("nextcloud", "admin"), ("crm", "Raven Nutzer"), ("x", "y")):
			with self.assertRaises(ValueError, msg=name):
				validation.role(client, name)

	def test_refuses_the_roles_of_an_absent_app(self):
		with self.assertRaises(ValueError):
			validation.role("raven", "Raven Nutzer", validation.offered_roles(["frappe", "crm"]))


class OfferedRolesTest(unittest.TestCase):
	def test_leaves_out_absent_product_apps(self):
		self.assertEqual(list(validation.offered_roles(["frappe", "crm", "compass_admin"])), ["crm", "nextcloud"])

	def test_erpnext_without_hrms_offers_only_its_own_roles(self):
		offered = validation.offered_roles(["frappe", "erpnext"])
		self.assertEqual(offered["erpnext"], ("ERPNext User", "ERPNext Admin"))
		self.assertNotIn("hrms", offered)

	def test_all_apps_offer_all_roles(self):
		self.assertEqual(validation.offered_roles(["frappe", "telephony", "helpdesk", "crm", "raven", "erpnext", "hrms"]), validation.ROLES)

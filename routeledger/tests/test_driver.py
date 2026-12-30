from datetime import timedelta

from psycopg2 import IntegrityError

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import tagged
from odoo.tools import mute_logger

from .common import RouteLedgerCase


@tagged('post_install', '-at_install')
class TestDriver(RouteLedgerCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.today = fields.Date.context_today(cls.env.user)
        cls.Driver = cls.env['routeledger.driver'].with_user(cls.safety)
        cls.driver = cls.Driver.create(cls._vals('TEST-DL 0001'))

    @classmethod
    def _vals(cls, number, **extra):
        return {'name': 'Test Asha', 'phone': '+91 98765 43210', 'license_number': number,
                'license_category': 'light', 'license_expiry': cls.today + timedelta(days=100), **extra}

    def test_duplicate_licence_is_refused(self):
        self.assertEqual(self.driver.license_number, 'TEST-DL 0001')
        for number in ('TEST-DL 0001', 'testdl0001', 'test/dl/00-01'):
            with self.subTest(number=number):
                self._assert_database_refuses(lambda n=number: self.Driver.create(self._vals(n)))

    def test_bad_text_is_refused(self):
        for bad in ({'license_number': '--'}, {'name': '  '}, {'phone': '12345'}, {'phone': 'call me 9876543'},
                    {'phone': '1234567890123456'}):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                self.Driver.create({**self._vals('TEST-DL-2'), **bad})

    def test_missing_fields_are_refused(self):
        for name in ('name', 'phone', 'license_number', 'license_category', 'license_expiry'):
            vals = self._vals('TEST-DL-3')
            del vals[name]
            with self.subTest(field=name), mute_logger('odoo.sql_db'), \
                    self.assertRaises((IntegrityError, ValidationError)), self.cr.savepoint():
                self.Driver.create(vals)

    def test_licence_is_valid_on_its_expiry_date(self):
        self.driver.license_expiry = self.today
        self.assertFalse(self.driver.license_expired)
        self.driver.license_expiry = self.today - timedelta(days=1)
        self.assertTrue(self.driver.license_expired)

    def test_status_follows_duty(self):
        self.assertEqual(self.driver.status, 'available')
        for duty in ('off_duty', 'suspended', 'available'):
            self.driver.duty_status = duty
            self.assertEqual(self.driver.status, duty)

    def test_status_cannot_be_typed(self):
        with self.assertRaises(UserError):
            self.driver.write({'status': 'on_trip'})
        with self.assertRaises(UserError):
            self.Driver.create(self._vals('TEST-DL-4', status='on_trip'))
        driver = self.Driver.with_context(default_status='on_trip').create(self._vals('TEST-DL-5'))
        self.assertEqual(driver.status, 'available')

    def test_access_by_role(self):
        for user in self.manager + self.dispatcher:
            self.assertTrue(self.driver.with_user(user).read(['name', 'status']))
        for user in self.finance + self.employee:
            with self.subTest(user=user.login), self.assertRaises(AccessError):
                self.driver.with_user(user).read(['name'])
        for user in self.manager + self.dispatcher + self.finance + self.employee:
            driver = self.driver.with_user(user)
            with self.subTest(user=user.login):
                with self.assertRaises(AccessError):
                    driver.create(self._vals('TEST-DL-6'))
                with self.assertRaises(AccessError):
                    driver.write({'duty_status': 'off_duty'})
                with self.assertRaises(AccessError):
                    driver.unlink()
        self.driver.unlink()

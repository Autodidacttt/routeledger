from psycopg2 import IntegrityError

from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form, tagged
from odoo.tools import mute_logger

from .common import RouteLedgerCase


@tagged('post_install', '-at_install')
class TestVehicle(RouteLedgerCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Vehicle = cls.env['routeledger.vehicle'].with_user(cls.manager)
        cls.van = cls.Vehicle.create(cls._vals('TEST-01-AB-1234', purchase_cost=600000))

    @staticmethod
    def _vals(number, **extra):
        return {'registration_number': number, 'model_name': 'Tata Ace',
                'vehicle_type': 'van', 'capacity_kg': 500, **extra}

    # Registration number (rule R1)

    def test_number_is_shown_as_typed(self):
        self.van.registration_number = 'test 02/ab-99'
        self.assertEqual(self.van.registration_number, 'test 02/ab-99')
        self.assertEqual(self.van.registration_key, 'TEST02AB99')

    def test_duplicate_number_is_refused(self):
        for number in ('TEST-01-AB-1234', 'test-01-ab-1234', 'TEST01AB1234', ' test 01.ab/1234 '):
            with self.subTest(number=number):
                self._assert_database_refuses(lambda n=number: self.Vehicle.create(self._vals(n)))

    def test_changing_to_a_duplicate_number_is_refused(self):
        other = self.Vehicle.create(self._vals('TEST-03'))
        self._assert_database_refuses(lambda: other.write({'registration_number': 'test-01-ab-1234'}))

    # Invalid input

    def test_blank_text_is_refused(self):
        for number in ('   ', '---', ' - / . '):
            with self.subTest(number=number), self.assertRaises(ValidationError):
                self.Vehicle.create(self._vals(number))
        with self.assertRaises(ValidationError):
            self.Vehicle.create(self._vals('TEST-04', model_name='  '))

    def test_missing_fields_are_refused(self):
        for name in ('registration_number', 'model_name', 'vehicle_type'):
            vals = self._vals('TEST-05')
            del vals[name]
            with self.subTest(field=name), mute_logger('odoo.sql_db'), self.cr.savepoint(), \
                    self.assertRaises((IntegrityError, ValidationError)), self.cr.savepoint():
                self.Vehicle.create(vals)

    def test_bad_numbers_are_refused(self):
        bad_values = [{'capacity_kg': 0}, {'capacity_kg': -5}, {'capacity_kg': 0.001},
                      {'odometer': -1}, {'purchase_cost': -1}]
        for bad in bad_values:
            with self.subTest(bad=bad):
                self._assert_database_refuses(lambda b=bad: self.Vehicle.create(self._vals('TEST-06', **b)))

    # Status

    def test_status_cannot_be_typed(self):
        for vals in ({'status': 'on_trip'}, {'retired': True}, {'registration_key': 'X'}, {'total_cost': 1}, {'km_per_litre': 9}):
            with self.subTest(vals=vals):
                with self.assertRaises(UserError):
                    self.van.write(vals)
                with self.assertRaises(UserError):
                    self.Vehicle.create(self._vals('TEST-07', **vals))

    def test_status_cannot_come_from_the_context(self):
        vehicle = self.Vehicle.with_context(default_status='on_trip', default_retired=True).create(
            self._vals('TEST-08'))
        self.assertEqual(vehicle.status, 'available')
        self.assertFalse(vehicle.retired)

    def test_retire_and_reactivate(self):
        self.assertEqual(self.van.status, 'available')
        with self.assertRaises(UserError):
            self.van.action_reactivate()
        self.van.action_retire()
        self.assertEqual(self.van.status, 'retired')
        with self.assertRaises(UserError):
            self.van.action_retire()
        self.van.action_reactivate()
        self.assertEqual(self.van.status, 'available')

    # Access by role

    def test_manager_can_add_edit_and_delete(self):
        with Form(self.Vehicle) as form:
            form.registration_number = 'TEST-09'
            form.model_name = 'Eicher Pro'
            form.vehicle_type = 'truck'
            form.capacity_kg = 5000
        vehicle = form.record
        self.assertEqual(vehicle.registration_number, 'TEST-09')
        vehicle.odometer = 120
        vehicle.unlink()
        self.assertFalse(vehicle.exists())

    def test_other_roles_cannot_change_vehicles(self):
        for user in self.dispatcher + self.safety + self.finance + self.employee:
            van = self.van.with_user(user)
            with self.subTest(user=user.login):
                with self.assertRaises(AccessError):
                    van.create(self._vals('TEST-10'))
                with self.assertRaises(AccessError):
                    van.write({'odometer': 5})
                with self.assertRaises(AccessError):
                    van.unlink()
                with self.assertRaises(AccessError):
                    van.action_retire()
                with self.assertRaises(AccessError):
                    van.action_reactivate()

    def test_who_can_read_vehicles(self):
        for user in self.manager + self.dispatcher + self.finance:
            self.assertEqual(self.van.with_user(user).read(['status'])[0]['status'], 'available')
        for user in self.safety + self.employee:
            with self.subTest(user=user.login), self.assertRaises(AccessError):
                self.van.with_user(user).read(['status'])

    def test_who_can_see_the_purchase_cost(self):
        for user in self.manager + self.finance:
            self.assertEqual(self.van.with_user(user).purchase_cost, 600000)
        with self.assertRaises(AccessError):
            self.van.with_user(self.dispatcher).read(['purchase_cost'])
        with self.assertRaises(AccessError):
            self.van.with_user(self.dispatcher).search([('purchase_cost', '>', 1)])
        for view_type in ('list', 'form'):
            arch = self.van.with_user(self.dispatcher).get_view(view_type=view_type)['arch']
            self.assertNotIn('purchase_cost', arch)

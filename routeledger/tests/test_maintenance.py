from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import tagged

from .common import RouteLedgerCase


@tagged('post_install', '-at_install')
class TestMaintenance(RouteLedgerCase):

    def setUp(self):
        super().setUp()
        self.van = self._vehicle()

    def _open(self, user=None, **extra):
        return self.env['routeledger.maintenance'].with_user(user or self.manager).create(
            {'vehicle_id': self.van.id, 'problem': 'Brakes', 'cost': 500, **extra})

    def test_open_and_close(self):
        repair = self._open()
        self.assertEqual((repair.state, self.van.status), ('open', 'in_shop'))
        repair.action_close()
        self.assertEqual((repair.state, self.van.status), ('closed', 'available'))
        self.assertTrue(repair.closed_on)
        with self.assertRaises(UserError):
            repair.action_close()

    def test_two_open_repairs(self):
        first, second = self._open(), self._open(problem='Tyres')
        first.action_close()
        self.assertEqual(self.van.status, 'in_shop')
        second.action_close()
        self.assertEqual(self.van.status, 'available')

    def test_retired_vehicle_stays_retired(self):
        repair = self._open()
        self.van.action_retire()
        self.assertEqual(self.van.status, 'retired')
        repair.action_close()
        self.assertEqual(self.van.status, 'retired')

    def test_vehicle_in_shop_cannot_be_dispatched(self):
        trip = self._trip(self.van, self._driver())
        repair = self._open()
        with self.assertRaisesRegex(UserError, 'In Shop'):
            trip.action_dispatch()
        repair.action_close()
        trip.action_dispatch()
        self.assertEqual(self.van.status, 'on_trip')

    def test_vehicle_on_trip_cannot_enter_maintenance(self):
        self._trip(self.van, self._driver()).action_dispatch()
        with self.assertRaisesRegex(UserError, 'On Trip'):
            self._open()

    def test_deleting_an_open_record_frees_the_vehicle(self):
        self._open().unlink()
        self.assertEqual(self.van.status, 'available')

    def test_bad_input_is_refused(self):
        tomorrow = fields.Date.context_today(self.van) + timedelta(days=1)
        for bad in ({'problem': '  '}, {'date': tomorrow}):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                self._open(**bad)
        self._assert_database_refuses(lambda: self._open(cost=-1))

    def test_protected_values(self):
        repair = self._open()
        for vals in ({'state': 'closed'}, {'closed_on': '2026-01-01'}, {'vehicle_id': self._vehicle('TEST-V2').id}):
            with self.subTest(vals=vals), self.assertRaises(UserError):
                repair.write(vals)
        with self.assertRaises(UserError):
            self._open(state='closed')
        repair.action_close()
        with self.assertRaises(UserError):
            repair.cost = 1

    def test_access_by_role(self):
        repair = self._open()
        self.assertTrue(repair.with_user(self.finance).read(['cost']))
        for user in self.dispatcher + self.safety + self.employee:
            with self.subTest(user=user.login), self.assertRaises(AccessError):
                repair.with_user(user).read(['problem'])
        for user in self.dispatcher + self.safety + self.finance + self.employee:
            with self.subTest(user=user.login):
                for action in (repair.with_user(user).action_close, repair.with_user(user).unlink,
                               lambda u=user: self._open(user=u),
                               lambda u=user: repair.with_user(u).write({'cost': 1})):
                    with self.assertRaises(AccessError):
                        action()

from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import tagged

from .common import RouteLedgerCase


@tagged('post_install', '-at_install')
class TestTrip(RouteLedgerCase):

    def setUp(self):
        super().setUp()
        self.van = self._vehicle()
        self.driver = self._driver()
        self.trip = self._trip(self.van, self.driver)

    def _assert_statuses(self, expected):
        self.assertEqual((self.van.status, self.driver.status), (expected, expected))

    def _refused(self, trip, text):
        """Dispatch must be refused, and the form must already show the same reason."""
        self.assertIn(text, trip.dispatch_warning)
        with self.assertRaisesRegex(UserError, text):
            trip.action_dispatch()
        self.assertEqual(trip.state, 'draft')

    # Creating a trip

    def test_new_trip(self):
        self.assertEqual(self.trip.state, 'draft')
        self.assertRegex(self.trip.name, r'^TRIP/\d{5}$')
        self.assertFalse(self.trip.dispatch_warning)
        self._assert_statuses('available')

    def test_bad_input_is_refused(self):
        for bad in ({'cargo_weight': 0}, {'cargo_weight': -1}, {'planned_distance': 0}, {'planned_distance': -9}):
            with self.subTest(bad=bad):
                self._assert_database_refuses(lambda b=bad: self._trip(self.van, self.driver, **b))
        for bad in ({'source': ' '}, {'destination': '  '}):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                self._trip(self.van, self.driver, **bad)

    def test_two_drafts_can_use_one_vehicle(self):
        self.assertEqual(self._trip(self.van, self.driver).state, 'draft')

    # R2: only Available vehicles and drivers

    def test_busy_vehicle_and_driver_are_refused(self):
        same_van = self._trip(self.van, self._driver('TEST-L2'))
        same_driver = self._trip(self._vehicle('TEST-V2'), self.driver)
        self.trip.action_dispatch()
        self._refused(same_van, 'TEST-V1 is On Trip')
        self._refused(same_driver, 'Driver TEST-L1 is On Trip')

    def test_retired_vehicle_is_refused(self):
        self.van.action_retire()
        self._refused(self.trip, 'is Retired')

    def test_driver_off_duty_or_suspended_is_refused(self):
        self.driver.duty_status = 'off_duty'
        self._refused(self.trip, 'is Off Duty')
        self.driver.duty_status = 'suspended'
        self._refused(self.trip, 'is Suspended')

    # R3: licence

    def test_expired_licence_is_refused(self):
        today = fields.Date.context_today(self.driver)
        self.driver.license_expiry = today - timedelta(days=1)
        self._refused(self.trip, 'licence expired')
        self.driver.license_expiry = today  # still valid on its expiry date
        self.trip.action_dispatch()
        self.assertEqual(self.trip.state, 'dispatched')

    # R4: cargo

    def test_cargo_limit(self):
        self.trip.cargo_weight = 500  # equal to the capacity is allowed
        with self.assertRaises(ValidationError):
            self.trip.cargo_weight = 500.01
        with self.assertRaises(ValidationError):
            self._trip(self.van, self.driver, cargo_weight=501)
        self.van.capacity_kg = 400  # the vehicle changed after the trip was planned
        self._refused(self.trip, 'can carry only 400 kg')

    # R5 and R6: automatic status

    def test_dispatch_and_complete(self):
        self.trip.action_dispatch()
        self._assert_statuses('on_trip')
        self.assertEqual(self.trip.start_odometer, 1000)
        self.assertTrue(self.trip.dispatched_at)
        self._complete(self.trip, final=1260, litres=20)
        self._assert_statuses('available')
        self.assertEqual(self.trip.state, 'completed')
        self.assertEqual(self.trip.distance_km, 260)
        self.assertEqual(self.van.odometer, 1260)

    def test_cancel(self):
        self.trip.action_dispatch()
        self.trip.action_cancel()
        self._assert_statuses('available')
        self.assertEqual(self.van.odometer, 1000)
        draft = self._trip(self.van, self.driver)
        draft.action_cancel()
        self.assertEqual(draft.state, 'cancelled')

    def test_buttons_work_only_in_the_right_status(self):
        with self.assertRaises(UserError):
            self._complete(self.trip)
        self.trip.action_dispatch()
        with self.assertRaises(UserError):
            self.trip.action_dispatch()
        self._complete(self.trip)
        for action in (self.trip.action_dispatch, self.trip.action_cancel, lambda: self._complete(self.trip)):
            with self.assertRaises(UserError):
                action()

    # R7: odometer

    def test_completion_input(self):
        self.trip.action_dispatch()
        for final, litres, cost in (
                (999.9, 20, 100), (0, 20, 100), (1260, 0, 100), (1260, -1, 100), (1260, 20, 0), (1260, 20, -5)):
            with self.subTest(final=final, litres=litres, cost=cost), self.assertRaises(UserError):
                self._complete(self.trip, final=final, litres=litres, cost=cost)
        self._assert_statuses('on_trip')
        self._complete(self.trip, final=1000)  # equal to the start is allowed
        self.assertEqual(self.trip.distance_km, 0)

    def test_database_checks_completion(self):
        self.trip.action_dispatch()
        for vals in ({'final_odometer': 999, 'fuel_litres': 5}, {'final_odometer': 1200, 'fuel_litres': 0}):
            with self.subTest(vals=vals):
                self._assert_database_refuses(lambda v=vals: self.trip._write_protected({'state': 'completed', **v}))

    def test_vehicle_odometer_is_guarded(self):
        self.trip.action_dispatch()
        for vals in ({'odometer': 5000}, {'capacity_kg': 10}):
            with self.assertRaises(UserError):
                self.van.write(vals)
        self._complete(self.trip)
        with self.assertRaises(UserError):
            self.van.odometer = 1259
        self.van.odometer = 1300

    # Double-booking in the database itself

    def test_database_refuses_double_booking(self):
        same_van = self._trip(self.van, self._driver('TEST-L2'))
        same_driver = self._trip(self._vehicle('TEST-V2'), self.driver)
        self.trip.action_dispatch()
        for trip in same_van + same_driver:
            self._assert_database_refuses(lambda t=trip: t._write_protected({'state': 'dispatched'}))

    # Protected values and history

    def test_protected_values_cannot_be_typed(self):
        for vals in ({'state': 'completed'}, {'start_odometer': 1}, {'final_odometer': 9}, {'fuel_litres': 1},
                     {'distance_km': 5}, {'name': 'X'}):
            with self.subTest(vals=vals):
                with self.assertRaises(UserError):
                    self.trip.write(vals)
                with self.assertRaises(UserError):
                    self._trip(self.van, self.driver, **vals)
        trip = self.trip.with_context(default_state='completed').create({
            'source': 'A', 'destination': 'B', 'vehicle_id': self.van.id, 'driver_id': self.driver.id,
            'cargo_weight': 1, 'planned_distance': 1})
        self.assertEqual(trip.state, 'draft')

    def test_plan_is_locked_after_dispatch(self):
        self.trip.action_dispatch()
        for vals in ({'vehicle_id': self._vehicle('TEST-V2').id}, {'driver_id': self._driver('TEST-L2').id},
                     {'cargo_weight': 1}, {'source': 'X'}):
            with self.subTest(vals=vals), self.assertRaises(UserError):
                self.trip.write(vals)

    def test_history_cannot_be_deleted(self):
        for record in (self.van, self.driver):
            with self.assertRaises(UserError):
                record.unlink()
        self.trip.action_dispatch()
        with self.assertRaises(AccessError):
            self.trip.unlink()
        with self.assertRaises(UserError):
            self.trip.sudo().unlink()
        self._trip(self.van, self.driver).unlink()  # a draft can go

    def test_driver_and_vehicle_are_locked_during_a_trip(self):
        self.trip.action_dispatch()
        with self.assertRaises(UserError):
            self.driver.duty_status = 'suspended'
        with self.assertRaises(UserError):
            self.van.action_retire()

    # Access by role

    def test_access_by_role(self):
        for user in self.manager + self.finance:
            self.assertTrue(self.trip.with_user(user).read(['name', 'driver_id', 'dispatch_warning']))
        for user in self.safety + self.employee:
            with self.subTest(user=user.login), self.assertRaises(AccessError):
                self.trip.with_user(user).read(['name'])
        for user in self.manager + self.finance + self.safety + self.employee:
            trip = self.trip.with_user(user)
            with self.subTest(user=user.login):
                for action in (trip.action_dispatch, trip.action_cancel, trip.unlink,
                               lambda t=trip: t.write({'source': 'X'}),
                               lambda t=trip: t._complete(2000, 5, 100),
                               lambda u=user: self.env['routeledger.trip.complete'].with_user(u).create(
                                   {'trip_id': self.trip.id, 'final_odometer': 1, 'fuel_litres': 1})):
                    with self.assertRaises(AccessError):
                        action()

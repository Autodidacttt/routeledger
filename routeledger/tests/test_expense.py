from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form, tagged

from .common import RouteLedgerCase


@tagged('post_install', '-at_install')
class TestExpense(RouteLedgerCase):

    def setUp(self):
        super().setUp()
        self.van = self._vehicle()
        self.trip = self._trip(self.van, self._driver())

    def _expense(self, user=None, **extra):
        return self.env['routeledger.expense'].with_user(user or self.finance).create(
            {'vehicle_id': self.van.id, 'category': 'toll', 'amount': 150, **extra})

    def _finish_trip(self):
        self.trip.action_dispatch()
        self._complete(self.trip, final=1260, litres=20, cost=1800)
        return self.env['routeledger.expense'].with_user(self.finance).search([('trip_id', '=', self.trip.id)])

    def test_completing_a_trip_makes_one_fuel_entry(self):
        fuel = self._finish_trip()
        self.assertRecordValues(fuel, [{
            'vehicle_id': self.van.id, 'category': 'fuel', 'litres': 20, 'amount': 1800, 'from_completion': True}])
        for vals in ({'litres': 5}, {'category': 'toll'}, {'vehicle_id': self._vehicle('TEST-V2').id},
                     {'trip_id': False}, {'from_completion': False}):
            with self.subTest(vals=vals), self.assertRaises(UserError):
                fuel.write(vals)
        with self.assertRaises(UserError):
            fuel.unlink()
        fuel.amount = 1750  # Finance may correct the cost
        self.assertEqual(self.van.with_user(self.finance).fuel_cost, 1750)

    def test_totals_by_hand(self):
        # Trip 1: 1000 to 1260 = 260 km on 20 litres. Trip 2: 1260 to 1500 = 240 km on 30 litres.
        self._finish_trip()
        second = self._trip(self.van, self.trip.driver_id)
        second.action_dispatch()
        self._complete(second, final=1500, litres=30, cost=2700)
        cancelled = self._trip(self.van, self.trip.driver_id)
        cancelled.action_dispatch()
        cancelled.action_cancel()
        self._expense(category='toll', amount=150, trip_id=self.trip.id)
        self._expense(category='misc', amount=50)
        repair = self._expense(category='repair', amount=300)
        self._expense(category='fuel', amount=900, litres=10)  # fuel bought outside a trip
        self.env['routeledger.maintenance'].with_user(self.manager).create(
            {'vehicle_id': self.van.id, 'problem': 'Brakes', 'cost': 4000})
        van = self.van.with_user(self.finance)
        self.assertEqual(van.fuel_cost, 5400)           # 1800 + 2700 + 900
        self.assertEqual(van.maintenance_cost, 4000)
        self.assertEqual(van.other_cost, 500)           # 150 + 50 + 300
        self.assertEqual(van.total_cost, 9900)
        self.assertEqual(van.distance_km, 500)          # 260 + 240
        self.assertEqual(van.trip_litres, 50)           # 20 + 30, not the 10 bought outside a trip
        self.assertAlmostEqual(van.km_per_litre, 10)    # 500 / 50
        repair.unlink()
        self.assertEqual(van.total_cost, 9600)

    def test_no_trip_means_no_efficiency(self):
        self.assertEqual((self.van.trip_litres, self.van.km_per_litre), (0, 0))

    def test_bad_input_is_refused(self):
        for bad in ({'amount': 0}, {'amount': -5}, {'category': 'fuel'}, {'category': 'fuel', 'litres': 0},
                    {'category': 'fuel', 'litres': -1}, {'category': 'toll', 'litres': 5}):
            with self.subTest(bad=bad):
                self._assert_database_refuses(lambda b=bad: self._expense(**b))
        tomorrow = fields.Date.context_today(self.van) + timedelta(days=1)
        with self.assertRaises(ValidationError):
            self._expense(date=tomorrow)
        with self.assertRaises(UserError):
            self._expense(from_completion=True)

    def test_trip_must_match_the_vehicle(self):
        with self.assertRaisesRegex(ValidationError, 'has not started'):
            self._expense(trip_id=self.trip.id)
        self.trip.action_dispatch()
        self.assertTrue(self._expense(trip_id=self.trip.id))
        with self.assertRaisesRegex(ValidationError, 'did not use'):
            self._expense(vehicle_id=self._vehicle('TEST-V2').id, trip_id=self.trip.id)

    def test_form_clears_litres(self):
        with Form(self.env['routeledger.expense'].with_user(self.finance)) as form:
            form.category = 'fuel'
            form.vehicle_id = self.van
            form.amount = 100
            form.litres = 5
            form.category = 'toll'
        self.assertEqual(form.record.litres, 0)

    def test_vehicle_with_costs_cannot_be_deleted(self):
        other = self._vehicle('TEST-V2')
        self._expense(vehicle_id=other.id)
        with self.assertRaises(UserError):
            other.unlink()

    def test_access_by_role(self):
        toll = self._expense()
        self.assertTrue(toll.with_user(self.manager).read(['amount']))
        for user in self.dispatcher + self.safety + self.employee:
            with self.subTest(user=user.login), self.assertRaises(AccessError):
                toll.with_user(user).read(['amount'])
        for user in self.manager + self.dispatcher + self.safety + self.employee:
            with self.subTest(user=user.login):
                for action in (toll.with_user(user).unlink, lambda u=user: self._expense(user=u),
                               lambda u=user: toll.with_user(u).write({'amount': 1})):
                    with self.assertRaises(AccessError):
                        action()
        for name in ('fuel_cost', 'maintenance_cost', 'other_cost', 'total_cost', 'purchase_cost'):
            with self.subTest(field=name), self.assertRaises(AccessError):
                self.van.with_user(self.dispatcher).read([name])

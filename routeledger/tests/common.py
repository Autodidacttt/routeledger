from datetime import timedelta

from psycopg2 import IntegrityError

from odoo import fields
from odoo.tests import TransactionCase, new_test_user
from odoo.tools import mute_logger


class RouteLedgerCase(TransactionCase):
    """Shared start for our tests: one user for each role, and one with no role."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.manager = new_test_user(cls.env, 'rl_manager', groups='routeledger.group_fleet_manager')
        cls.dispatcher = new_test_user(cls.env, 'rl_dispatcher', groups='routeledger.group_dispatcher')
        cls.safety = new_test_user(cls.env, 'rl_safety', groups='routeledger.group_safety_officer')
        cls.finance = new_test_user(cls.env, 'rl_finance', groups='routeledger.group_finance_analyst')
        cls.employee = new_test_user(cls.env, 'rl_employee', groups='base.group_user')

    def _assert_database_refuses(self, function):
        """The database itself must say no, even if our Python checks were skipped."""
        with self.assertRaises(IntegrityError), mute_logger('odoo.sql_db'), self.cr.savepoint():
            function()
            self.env.flush_all()

    def _visible_menus(self, user):
        """Return the RouteLedger menus this user sees, by name."""
        root = self.env.ref('routeledger.menu_root')
        loaded = self.env['ir.ui.menu'].with_user(user).load_menus(False)
        ours = self.env['ir.ui.menu'].search([('id', 'child_of', root.id), ('action', '!=', False)])
        return set(ours.filtered(lambda menu: menu.id in loaded).mapped('name'))

    # Small helpers that make test records

    def _vehicle(self, number='TEST-V1', **extra):
        return self.env['routeledger.vehicle'].with_user(self.manager).create({
            'registration_number': number, 'model_name': 'Tata Ace', 'vehicle_type': 'van',
            'capacity_kg': 500, 'odometer': 1000, **extra})

    def _driver(self, number='TEST-L1', **extra):
        return self.env['routeledger.driver'].with_user(self.safety).create({
            'name': f'Driver {number}', 'phone': '9876543210', 'license_number': number,
            'license_category': 'light', 'license_expiry': fields.Date.today() + timedelta(days=100), **extra})

    def _trip(self, vehicle, driver, **extra):
        return self.env['routeledger.trip'].with_user(self.dispatcher).create({
            'source': 'Ahmedabad', 'destination': 'Surat', 'vehicle_id': vehicle.id, 'driver_id': driver.id,
            'cargo_weight': 450, 'planned_distance': 260, **extra})

    def _complete(self, trip, final=1260, litres=20, cost=1800, **extra):
        self.env['routeledger.trip.complete'].with_user(self.dispatcher).create(
            {'trip_id': trip.id, 'final_odometer': final, 'fuel_litres': litres, 'fuel_cost': cost, **extra}).action_complete()

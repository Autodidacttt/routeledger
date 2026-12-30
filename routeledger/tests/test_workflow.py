from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import tagged

from .common import RouteLedgerCase


@tagged('post_install', '-at_install')
class TestWorkflow(RouteLedgerCase):

    def test_seven_steps(self):
        """Test A1: the workflow from the problem statement, each step as the correct user."""
        # 1. The Fleet Manager adds a van that carries 500 kg.
        van = self.env['routeledger.vehicle'].with_user(self.manager).create({
            'registration_number': 'TEST-GJ-01-AB-1234', 'model_name': 'Tata Ace', 'vehicle_type': 'van',
            'capacity_kg': 500, 'odometer': 10000})
        # 2. The Safety Officer adds Asha with a valid licence.
        asha = self.env['routeledger.driver'].with_user(self.safety).create({
            'name': 'Asha', 'phone': '9876543210', 'license_number': 'TEST-ASHA', 'license_category': 'light',
            'license_expiry': fields.Date.today() + timedelta(days=365)})
        # 3. The Dispatcher plans a trip with 450 kg. It is a draft.
        trip = self._trip(van, asha, cargo_weight=450)
        self.assertEqual(trip.state, 'draft')
        # 4. The Dispatcher dispatches it. The van and driver become On Trip.
        trip.action_dispatch()
        self.assertEqual((trip.state, van.status, asha.status), ('dispatched', 'on_trip', 'on_trip'))
        # 5. A second trip with the same van is refused.
        with self.assertRaisesRegex(UserError, 'On Trip'):
            self._trip(van, self._driver('TEST-OTHER')).action_dispatch()
        # 6. The Dispatcher completes the trip. Both become Available.
        self._complete(trip, final=10260, litres=20, cost=1900)
        self.assertEqual((trip.state, van.status, asha.status), ('completed', 'available', 'available'))
        # 7. The Finance Analyst adds a toll, and the report updates.
        report = van.with_user(self.finance)
        self.assertEqual((report.total_cost, report.km_per_litre), (1900, 13))
        self.env['routeledger.expense'].with_user(self.finance).create(
            {'vehicle_id': van.id, 'trip_id': trip.id, 'category': 'toll', 'amount': 150})
        self.assertEqual((report.fuel_cost, report.other_cost, report.total_cost), (1900, 150, 2050))

from odoo.exceptions import AccessError
from odoo.tests import tagged

from .common import RouteLedgerCase


@tagged('post_install', '-at_install')
class TestDashboard(RouteLedgerCase):

    def _data(self, user):
        return self.env['routeledger.dashboard'].with_user(user).get_data()

    def _numbers(self, user):
        return {(section['title'], card['label']): card['value']
                for section in self._data(user)['sections'] for card in section['cards']}

    def _make_records(self):
        """Add 1 vehicle in each status, 1 draft and 1 dispatched trip, and 1 driver in each status."""
        self._vehicle('TEST-FREE')
        self._vehicle('TEST-OLD').action_retire()
        busy, shop = self._vehicle('TEST-BUSY'), self._vehicle('TEST-SHOP')
        self.env['routeledger.maintenance'].with_user(self.manager).create(
            {'vehicle_id': shop.id, 'problem': 'Brakes', 'cost': 700})
        self._driver('TEST-OFF', duty_status='off_duty')
        self._driver('TEST-STOP', duty_status='suspended')
        self._trip(busy, self._driver('TEST-ON')).action_dispatch()
        self._trip(shop, self._driver('TEST-READY'))

    def test_numbers(self):
        # Compare before and after, so records already in the database do not matter.
        before, fleet_before = self._numbers(self.manager), self._data(self.manager)['utilisation']
        self._make_records()
        after, fleet_after = self._numbers(self.manager), self._data(self.manager)['utilisation']
        self.assertEqual({key: after[key] - before[key] for key in after}, {
            ('Vehicles', 'Available'): 1, ('Vehicles', 'On Trip'): 1, ('Vehicles', 'In Shop'): 1,
            ('Trips', 'Draft'): 1, ('Trips', 'Dispatched'): 1,
            ('Drivers', 'On Duty'): 2, ('Drivers', 'Off Duty'): 1, ('Drivers', 'Suspended'): 1,
        })
        self.assertEqual(fleet_after['fleet'] - fleet_before['fleet'], 3)  # the retired one does not count
        self.assertEqual(fleet_after['on_trip'] - fleet_before['on_trip'], 1)
        self.assertEqual(fleet_after['percent'], round(fleet_after['on_trip'] / fleet_after['fleet'] * 100, 1))

    def test_each_card_opens_the_same_number_of_records(self):
        self._make_records()
        for user in self.manager + self.dispatcher + self.safety + self.finance:
            for section in self._data(user)['sections']:
                for card in section['cards']:
                    with self.subTest(user=user.login, card=card['label']):
                        action = card['action']
                        records = self.env[action['res_model']].with_user(user).search(action['domain'])
                        self.assertEqual(len(records), card['value'])

    def test_each_role_sees_only_its_parts(self):
        expected = {
            self.manager: (['Vehicles', 'Trips', 'Drivers'], True, True),
            self.dispatcher: (['Vehicles', 'Trips', 'Drivers'], True, False),
            self.safety: (['Drivers'], False, False),
            self.finance: (['Vehicles', 'Trips'], True, True),
        }
        for user, parts in expected.items():
            data = self._data(user)
            with self.subTest(user=user.login):
                self.assertEqual((
                    [section['title'] for section in data['sections']],
                    bool(data['utilisation']), bool(data['costs'])), parts)
        with self.assertRaises(AccessError):
            self._data(self.employee)

    def test_costs(self):
        before = self._data(self.finance)['costs']['total']
        self._make_records()
        costs = self._data(self.finance)['costs']
        self.assertEqual(costs['total'] - before, 700)

    def test_empty_fleet_shows_zero_percent(self):
        # Retire everything that can be retired, inside this test only.
        self.env['routeledger.vehicle'].search([('status', 'not in', ['retired', 'on_trip'])]).action_retire()
        if not self.env['routeledger.vehicle'].search_count([('status', '=', 'on_trip')]):
            self.assertEqual(self._data(self.manager)['utilisation']['percent'], 0)

    def test_dashboard_action_opens(self):
        self.assertEqual(self.env.ref('routeledger.dashboard_action').tag, 'routeledger.Dashboard')

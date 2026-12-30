from odoo.tests import tagged

from .common import RouteLedgerCase

ROLES = [
    'routeledger.group_fleet_manager',
    'routeledger.group_dispatcher',
    'routeledger.group_safety_officer',
    'routeledger.group_finance_analyst',
]


@tagged('post_install', '-at_install')
class TestRoles(RouteLedgerCase):

    def _roles_of(self, user):
        return [role for role in ROLES if user.has_group(role)]

    def test_each_user_has_only_their_own_role(self):
        users = [self.manager, self.dispatcher, self.safety, self.finance]
        for user, role in zip(users, ROLES):
            with self.subTest(role=role):
                self.assertEqual(self._roles_of(user), [role])
                self.assertTrue(user._is_internal())

    def test_normal_employee_has_no_role(self):
        self.assertEqual(self._roles_of(self.employee), [])

    def test_administrator_has_all_roles(self):
        self.assertEqual(self._roles_of(self.env.ref('base.user_admin')), ROLES)

    def test_roles_do_not_give_odoo_admin_rights(self):
        for user in self.manager + self.dispatcher + self.safety + self.finance:
            with self.subTest(user=user.login):
                self.assertFalse(user.has_group('base.group_erp_manager'))
                self.assertFalse(user.has_group('base.group_system'))

    def test_one_person_can_have_two_roles(self):
        # Each role needs its own privilege, or the user form allows only one.
        groups = self.env['res.groups'].browse([self.env.ref(role).id for role in ROLES])
        self.assertEqual(len(groups.privilege_id), 4)
        self.safety.group_ids += self.env.ref('routeledger.group_dispatcher')
        self.assertEqual(self._roles_of(self.safety), [
            'routeledger.group_dispatcher', 'routeledger.group_safety_officer'])

    def test_each_role_sees_only_its_own_menus(self):
        expected = {
            self.manager: {
                'Dashboard', 'Trips', 'Vehicles', 'Maintenance', 'Drivers', 'Costs', 'Reports', 'Team'},
            self.dispatcher: {'Dashboard', 'Trips', 'Vehicles', 'Drivers'},
            self.safety: {'Dashboard', 'Drivers'},
            self.finance: {'Dashboard', 'Trips', 'Vehicles', 'Maintenance', 'Costs', 'Reports'},
            self.employee: set(),
        }
        for user, menus in expected.items():
            with self.subTest(user=user.login):
                self.assertEqual(self._visible_menus(user), menus)

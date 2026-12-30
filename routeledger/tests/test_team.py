from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import new_test_user, tagged

from .common import RouteLedgerCase


@tagged('post_install', '-at_install')
class TestTeam(RouteLedgerCase):

    def _add(self, user=None, **vals):
        wizard = self.env['routeledger.team.add'].with_user(user or self.manager).create({
            'name': 'New Person', 'login': 'New.Person@Example.com', 'password': 'long-enough-1',
            'is_dispatcher': True, **vals})
        wizard.action_add()
        self.assertFalse(wizard.password)
        return self.env['res.users'].search([('login', '=', 'new.person@example.com')])

    def _member(self, user):
        return self.env['routeledger.team.member'].with_user(self.manager).browse(user.id)

    def _change_roles(self, user, **roles):
        self.env['routeledger.team.roles'].with_user(self.manager).create(
            {'member_id': user.id, **roles}).action_save()

    def test_manager_adds_a_dispatcher(self):
        user = self._add()
        self.assertEqual(len(user), 1)
        self.assertTrue(user.has_group('routeledger.group_dispatcher'))
        self.assertFalse(user.has_group('routeledger.group_fleet_manager'))
        self.assertFalse(user.has_group('base.group_erp_manager'))
        self.assertIn(user.id, self.env['routeledger.team.member'].with_user(self.manager).search([]).ids)
        self.assertEqual(self._member(user).roles, 'Dispatcher')

    def test_context_cannot_add_other_rights(self):
        admin = self.env.ref('base.group_system')
        wizard = self.env['routeledger.team.add'].with_user(self.manager).with_context(
            default_group_ids=[(4, admin.id)], default_role='group_system').create({
                'name': 'Sneaky', 'login': 'sneaky@example.com', 'password': 'long-enough-1', 'is_dispatcher': True})
        wizard.action_add()
        user = self.env['res.users'].search([('login', '=', 'sneaky@example.com')])
        self.assertFalse(user.has_group('base.group_system'))
        self.assertFalse(user.has_group('base.group_erp_manager'))

    def test_bad_input_is_refused(self):
        for bad in ({'login': 'not an email'}, {'name': ' '}, {'password': 'short'}, {'password': False}, {'is_dispatcher': False}):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                self._add(**bad)
        self._add()
        with self.assertRaises(ValidationError):
            self._add()

    def test_manager_changes_roles(self):
        user = self._add()
        self._change_roles(user, is_safety_officer=True, is_finance_analyst=True)
        self.assertEqual(self._member(user).roles, 'Safety Officer, Finance Analyst')
        self.assertFalse(user.has_group('routeledger.group_dispatcher'))
        with self.assertRaises(ValidationError):
            self._change_roles(user)

    def test_manager_stops_and_returns_access(self):
        user = self._add()
        self._member(user).action_disable()
        self.assertFalse(user.active)
        self._member(user).action_enable()
        self.assertTrue(user.active)

    def test_manager_sets_a_password(self):
        user = self._add()
        wizard = self.env['routeledger.team.password'].with_user(self.manager).create(
            {'member_id': user.id, 'password': 'another-long-1'})
        wizard.action_save()
        self.assertFalse(wizard.password)

    def test_powerful_people_are_out_of_reach(self):
        admin = self.env.ref('base.user_admin')
        other = new_test_user(self.env, 'rl_both', groups='routeledger.group_dispatcher,base.group_erp_manager')
        # admin, a user with other rights, the manager themselves, and someone who is not on the team
        for user in admin + other + self.manager + self.employee:
            member = self._member(user)
            with self.subTest(user=user.login):
                with self.assertRaises(UserError):
                    member.action_disable()
                with self.assertRaises(UserError):
                    self._change_roles(user, is_dispatcher=True)
                with self.assertRaises(UserError):
                    self.env['routeledger.team.password'].with_user(self.manager).create(
                        {'member_id': user.id, 'password': 'another-long-1'}).action_save()

    def test_manager_has_no_direct_right_on_users(self):
        with self.assertRaises(AccessError):
            self.dispatcher.with_user(self.manager).write({'name': 'X'})
        with self.assertRaises(AccessError):
            self.env['res.users'].with_user(self.manager).create({'name': 'X', 'login': 'x'})

    def test_other_roles_cannot_use_the_team_screen(self):
        for user in self.dispatcher + self.safety + self.finance + self.employee:
            with self.subTest(user=user.login):
                with self.assertRaises(AccessError):
                    self.env['routeledger.team.member'].with_user(user).search([]).read(['name'])
                with self.assertRaises(AccessError):
                    self._add(user=user)
                with self.assertRaises(AccessError):
                    self._member(self.dispatcher).with_user(user).action_disable()

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError
from odoo.tools import SQL

# Field on the Team screens -> the role it gives.
ROLE_GROUPS = {
    'is_fleet_manager': 'routeledger.group_fleet_manager',
    'is_dispatcher': 'routeledger.group_dispatcher',
    'is_safety_officer': 'routeledger.group_safety_officer',
    'is_finance_analyst': 'routeledger.group_finance_analyst',
}


class TeamMember(models.Model):
    """A read-only list of the users who have a RouteLedger role.

    It has no table of its own. It reads Odoo's users, so there is only one list of people.
    The Fleet Manager never gets Odoo's own user rights, because those would let
    a person make themselves full administrator.
    """
    _name = 'routeledger.team.member'
    _description = 'Team Member'
    _auto = False
    _order = 'id'
    _depends = {'res.users': ['active', 'group_ids']}

    user_id = fields.Many2one('res.users', readonly=True)
    name = fields.Char(related='user_id.name')
    login = fields.Char(related='user_id.login', string='Email')
    enabled = fields.Boolean(string='Can Log In', readonly=True)
    is_fleet_manager = fields.Boolean(string='Fleet Manager', readonly=True)
    is_dispatcher = fields.Boolean(string='Dispatcher', readonly=True)
    is_safety_officer = fields.Boolean(string='Safety Officer', readonly=True)
    is_finance_analyst = fields.Boolean(string='Finance Analyst', readonly=True)
    roles = fields.Char(compute='_compute_roles')
    can_manage = fields.Boolean(compute='_compute_can_manage')

    @property
    def _table_sql(self):
        find_id = self.env['ir.model.data']._xmlid_to_res_id
        flags = [
            SQL('BOOL_OR(rel.gid = %s) AS %s', find_id(xmlid), SQL.identifier(name))
            for name, xmlid in ROLE_GROUPS.items()
        ]
        return SQL(
            """(SELECT u.id, u.id AS user_id, u.active AS enabled, %s
                  FROM res_users u
                  JOIN res_groups_users_rel rel ON rel.uid = u.id
                 WHERE rel.gid IN %s AND u.id != %s
              GROUP BY u.id, u.active)""",
            SQL(', ').join(flags),
            tuple(find_id(xmlid) for xmlid in ROLE_GROUPS.values()),
            api.SUPERUSER_ID,
        )

    @api.depends(*ROLE_GROUPS)
    def _compute_roles(self):
        for member in self:
            member.roles = ', '.join(
                member._fields[name].string for name in ROLE_GROUPS if member[name])

    @api.depends('user_id')
    @api.depends_context('uid')
    def _compute_can_manage(self):
        for member in self:
            member.can_manage = not member._why_not_manageable()

    @api.model
    def _role_groups(self):
        groups = self.env['res.groups'].sudo()
        for xmlid in ROLE_GROUPS.values():
            groups |= self.env.ref(xmlid).sudo()
        return groups

    def _why_not_manageable(self):
        """Return why this person cannot be changed here, or an empty text if they can."""
        self.ensure_one()
        user = self.user_id.sudo()
        if user == self.env.user:
            return self.env._('You cannot change your own roles or access. Ask another Fleet Manager.')
        # Anyone with other Odoo rights, such as an administrator, is out of reach.
        roles = self._role_groups()
        if user.all_group_ids - roles - roles.all_implied_ids:
            return self.env._(
                '%s also has other Odoo rights. Only the Odoo administrator can change this person.', user.name)
        return ''

    def _check_can_manage(self):
        if not self.env.user.has_group('routeledger.group_fleet_manager'):
            raise AccessError(self.env._('Only a Fleet Manager can manage the team.'))
        for member in self:
            # exists() on this list means: the person already has a RouteLedger role.
            if not member.exists():
                raise UserError(self.env._('This person is not on the RouteLedger team.'))
            reason = member._why_not_manageable()
            if reason:
                raise UserError(reason)

    def action_edit_roles(self):
        self.ensure_one()
        self._check_can_manage()
        context = {f'default_{name}': self[name] for name in ROLE_GROUPS}
        return self._open_window(self.env._('Change Roles'), 'routeledger.team.roles', context)

    def action_set_password(self):
        self.ensure_one()
        self._check_can_manage()
        return self._open_window(self.env._('Set New Password'), 'routeledger.team.password', {})

    def _open_window(self, title, model, context):
        return {
            'type': 'ir.actions.act_window',
            'name': title,
            'res_model': model,
            'view_mode': 'form',
            'target': 'new',
            'context': dict(context, default_member_id=self.id),
        }

    def action_disable(self):
        self._check_can_manage()
        self.user_id.sudo().write({'active': False})
        self.invalidate_model()

    def action_enable(self):
        self._check_can_manage()
        self.user_id.sudo().write({'active': True})
        self.invalidate_model()

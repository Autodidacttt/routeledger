"""Small pop-up windows used by the Team screen."""
from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError
from odoo.fields import Command
from odoo.tools import email_normalize
from odoo.tools.sql import escape_like_value

from ..models.team_member import ROLE_GROUPS

PASSWORD_LENGTH = 8


class TeamRolesMixin(models.AbstractModel):
    _name = 'routeledger.team.roles.mixin'
    _description = 'RouteLedger role tick boxes'

    is_fleet_manager = fields.Boolean(string='Fleet Manager')
    is_dispatcher = fields.Boolean(string='Dispatcher')
    is_safety_officer = fields.Boolean(string='Safety Officer')
    is_finance_analyst = fields.Boolean(string='Finance Analyst')

    @api.constrains(*ROLE_GROUPS)
    def _check_one_role(self):
        for wizard in self:
            if not any(wizard[name] for name in ROLE_GROUPS):
                raise ValidationError(self.env._('Choose at least one role.'))

    def _role_commands(self):
        """Add the ticked roles and remove the others. No other Odoo group is touched."""
        self.ensure_one()
        return [
            Command.link(self.env.ref(xmlid).id) if self[name] else Command.unlink(self.env.ref(xmlid).id)
            for name, xmlid in ROLE_GROUPS.items()
        ]


class TeamAdd(models.TransientModel):
    _name = 'routeledger.team.add'
    _description = 'Add Team Member'
    _inherit = ['routeledger.team.roles.mixin']

    name = fields.Char(required=True)
    login = fields.Char(string='Email', required=True)
    password = fields.Char(string='First Password')

    # These checks run when the window is saved, so a refused password is never stored.
    @api.constrains('name', 'login')
    def _check_input(self):
        for wizard in self:
            if not (wizard.name or '').strip():
                raise ValidationError(self.env._("Enter the person's name."))
            login = email_normalize(wizard.login or '')
            if not login:
                raise ValidationError(self.env._('Enter a valid email address, for example asha@company.com.'))
            users = self.env['res.users'].sudo().with_context(active_test=False)
            if users.search_count([('login', '=ilike', escape_like_value(login))]):
                raise ValidationError(self.env._('Someone already logs in with %s.', login))

    @api.constrains('password')
    def _check_password(self):
        for wizard in self:
            _check_password_length(wizard)

    def action_add(self):
        self.ensure_one()
        if not self.env.user.has_group('routeledger.group_fleet_manager'):
            raise AccessError(self.env._('Only a Fleet Manager can manage the team.'))
        self._check_one_role()  # Odoo skips this check when no role field is sent
        _require_password(self)
        login = email_normalize(self.login)
        roles = [self.env.ref(xmlid).id for name, xmlid in ROLE_GROUPS.items() if self[name]]
        # An empty context: nothing sent from outside can add extra rights to the new user.
        self.env['res.users'].sudo().with_context({'no_reset_password': True}).create({
            'name': self.name.strip(),
            'login': login,
            'email': login,
            'password': self.password,
            'group_ids': [Command.set(roles)],
        })
        self.password = False  # do not keep it
        return {'type': 'ir.actions.act_window_close'}


class TeamRoles(models.TransientModel):
    _name = 'routeledger.team.roles'
    _description = 'Change Team Member Roles'
    _inherit = ['routeledger.team.roles.mixin']

    member_id = fields.Many2one('routeledger.team.member', string='Team Member', required=True, readonly=True)

    def action_save(self):
        self.ensure_one()
        self.member_id._check_can_manage()
        self._check_one_role()  # Odoo skips this check when no role field is sent
        self.member_id.user_id.sudo().write({'group_ids': self._role_commands()})
        self.env['routeledger.team.member'].invalidate_model()
        return {'type': 'ir.actions.act_window_close'}


class TeamPassword(models.TransientModel):
    _name = 'routeledger.team.password'
    _description = 'Set Team Member Password'

    member_id = fields.Many2one('routeledger.team.member', string='Team Member', required=True, readonly=True)
    password = fields.Char(string='New Password')

    @api.constrains('password')
    def _check_password(self):
        for wizard in self:
            _check_password_length(wizard)

    def action_save(self):
        self.ensure_one()
        self.member_id._check_can_manage()
        _require_password(self)
        self.member_id.user_id.sudo()._change_password(self.password)
        self.password = False  # do not keep it
        return {'type': 'ir.actions.act_window_close'}


def _check_password_length(wizard):
    # Empty is allowed here only because we empty the field after use.
    if wizard.password and len(wizard.password.strip()) < PASSWORD_LENGTH:
        raise ValidationError(wizard.env._('The password needs at least %s characters.', PASSWORD_LENGTH))


def _require_password(wizard):
    if not wizard.password:
        raise ValidationError(wizard.env._('Enter a password.'))

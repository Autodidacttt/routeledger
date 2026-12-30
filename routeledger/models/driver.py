import re

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

from .mixin import number_key


class Driver(models.Model):
    _name = 'routeledger.driver'
    _description = 'Driver'
    _inherit = ['routeledger.protected', 'mail.thread']
    _order = 'name, id'
    _protected_fields = frozenset({'status', 'license_key'})

    name = fields.Char(required=True, tracking=True)
    phone = fields.Char(required=True, tracking=True)
    license_number = fields.Char(string='Licence Number', required=True, copy=False, tracking=True)
    license_key = fields.Char(compute='_compute_license_key', store=True, string='Licence for Duplicate Check')
    license_category = fields.Selection([
        ('light', 'Light (LMV)'),
        ('heavy', 'Heavy (HMV)'),
    ], string='Licence Category', required=True, tracking=True)
    license_expiry = fields.Date(string='Licence Expiry', required=True, tracking=True)
    license_expired = fields.Boolean(string='Licence Expired', compute='_compute_license_expired')
    duty_status = fields.Selection([
        ('available', 'Available'),
        ('off_duty', 'Off Duty'),
        ('suspended', 'Suspended'),
    ], string='Duty', required=True, default='available', tracking=True,
        help='Set by the Safety Officer. It cannot change while the driver is on a trip.')
    status = fields.Selection([
        ('available', 'Available'),
        ('on_trip', 'On Trip'),
        ('off_duty', 'Off Duty'),
        ('suspended', 'Suspended'),
    ], compute='_compute_status', store=True, index=True, tracking=True)
    trip_ids = fields.One2many('routeledger.trip', 'driver_id', string='Trips')

    _license_key_unique = models.Constraint(
        'UNIQUE(license_key)',
        'This licence number already exists. Open the existing driver instead of adding them again.')

    @api.depends('license_number')
    def _compute_license_key(self):
        for driver in self:
            driver.license_key = number_key(driver.license_number)

    @api.depends('license_expiry')
    @api.depends_context('uid')
    def _compute_license_expired(self):
        # A licence is still valid on its expiry date.
        today = fields.Date.context_today(self)
        for driver in self:
            driver.license_expired = bool(driver.license_expiry and driver.license_expiry < today)

    @api.depends('duty_status', 'trip_ids.state')
    def _compute_status(self):
        for driver in self:
            on_trip = 'dispatched' in driver.trip_ids.mapped('state')
            driver.status = 'on_trip' if on_trip else driver.duty_status

    @api.constrains('name', 'phone', 'license_number')
    def _check_text(self):
        for driver in self:
            if not (driver.name or '').strip():
                raise ValidationError(self.env._("Enter the driver's name."))
            if not number_key(driver.license_number):
                raise ValidationError(self.env._('The licence number needs at least one letter or digit.'))
            digits = re.sub(r'[^0-9]', '', driver.phone or '')
            if not re.fullmatch(r'[0-9+() .-]+', driver.phone or '') or not 7 <= len(digits) <= 15:
                raise ValidationError(self.env._(
                    'Enter a phone number with 7 to 15 digits, for example +91 98765 43210.'))

    def write(self, vals):
        if 'duty_status' in vals:
            for driver in self:
                if driver.status == 'on_trip':
                    raise UserError(self.env._(
                        '%s is On Trip. Change the duty status after the trip ends.', driver.display_name))
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_only_without_history(self):
        for driver in self.sudo():
            if driver.trip_ids:
                raise UserError(self.env._(
                    '%s has trips and cannot be deleted. Set the duty status to Suspended instead.', driver.display_name))

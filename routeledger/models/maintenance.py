from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class Maintenance(models.Model):
    _name = 'routeledger.maintenance'
    _description = 'Maintenance'
    _inherit = ['routeledger.protected', 'mail.thread']
    _rec_name = 'problem'
    _order = 'date desc, id desc'
    _protected_fields = frozenset({'state', 'closed_on'})

    vehicle_id = fields.Many2one(
        'routeledger.vehicle', required=True, index=True, ondelete='restrict', tracking=True)
    problem = fields.Char(required=True, tracking=True)
    date = fields.Date(string='Opened On', required=True, default=fields.Date.context_today, tracking=True)
    currency_id = fields.Many2one(related='vehicle_id.currency_id')
    cost = fields.Monetary(tracking=True, help='Enter the final cost before you close the record.')
    state = fields.Selection([
        ('open', 'Open'),
        ('closed', 'Closed'),
    ], string='Status', default='open', required=True, readonly=True, copy=False, index=True, tracking=True)
    closed_on = fields.Date(readonly=True, copy=False)

    _cost_not_negative = models.Constraint('CHECK(cost >= 0)', 'The repair cost cannot be below 0.')

    @api.constrains('problem')
    def _check_problem(self):
        for record in self:
            if not (record.problem or '').strip():
                raise ValidationError(self.env._('Describe the problem.'))

    @api.constrains('date')
    def _check_date(self):
        for record in self:
            if record.date > fields.Date.context_today(record):
                raise ValidationError(self.env._(
                    'The date cannot be in the future. Open the record when the vehicle enters the workshop.'))

    @api.model_create_multi
    def create(self, vals_list):
        # Hold the vehicles first, so nobody can dispatch them at the same moment.
        vehicles = self.env['routeledger.vehicle'].browse(
            {vals['vehicle_id'] for vals in vals_list if vals.get('vehicle_id')})
        self.check_access('create')
        vehicles._lock_records()
        for vehicle in vehicles:
            if vehicle.status == 'on_trip':
                raise UserError(self.env._(
                    '%s is On Trip. Complete or cancel the trip before opening maintenance.', vehicle.display_name))
        return super().create(vals_list)

    def write(self, vals):
        if 'vehicle_id' in vals:
            raise UserError(self.env._('The vehicle cannot be changed. Delete this record and open a new one.'))
        if {'problem', 'date', 'cost'} & vals.keys() and 'closed' in self.mapped('state'):
            raise UserError(self.env._('A closed maintenance record cannot be changed.'))
        return super().write(vals)

    def action_close(self):
        self.check_access('write')
        self._lock_records()
        if any(record.state != 'open' for record in self):
            raise UserError(self.env._('This maintenance record is already closed.'))
        self._write_protected({'state': 'closed', 'closed_on': fields.Date.context_today(self)})

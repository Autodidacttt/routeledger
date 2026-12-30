from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class Expense(models.Model):
    _name = 'routeledger.expense'
    _description = 'Fuel or Expense'
    _inherit = ['routeledger.protected']
    _order = 'date desc, id desc'
    _protected_fields = frozenset({'from_completion'})

    vehicle_id = fields.Many2one('routeledger.vehicle', required=True, index=True, ondelete='restrict')
    date = fields.Date(required=True, default=fields.Date.context_today)
    category = fields.Selection([
        ('fuel', 'Fuel'),
        ('toll', 'Toll'),
        ('repair', 'Repair'),
        ('misc', 'Miscellaneous'),
    ], required=True)
    currency_id = fields.Many2one(related='vehicle_id.currency_id')
    amount = fields.Monetary(required=True)
    litres = fields.Float(digits=(12, 2))
    trip_id = fields.Many2one('routeledger.trip', index=True, ondelete='restrict')
    from_completion = fields.Boolean(
        string='Made by Completing a Trip', readonly=True, copy=False,
        help='This fuel entry was made when a trip was completed. You can correct its cost and date only.')

    _amount_positive = models.Constraint('CHECK(amount > 0)', 'The amount must be more than 0.')
    _fuel_has_litres = models.Constraint(
        "CHECK(category != 'fuel' OR (litres IS NOT NULL AND litres > 0))",
        'Enter how many litres of fuel were bought.')
    _only_fuel_has_litres = models.Constraint(
        "CHECK(category = 'fuel' OR COALESCE(litres, 0) = 0)", 'Only a fuel entry can have litres.')

    @api.depends('category', 'vehicle_id')
    def _compute_display_name(self):
        labels = dict(self._fields['category']._description_selection(self.env))
        for expense in self:
            expense.display_name = f"{labels.get(expense.category, '')} {expense.vehicle_id.display_name or ''}".strip()

    @api.onchange('category')
    def _onchange_category(self):
        if self.category != 'fuel':
            self.litres = 0

    @api.onchange('vehicle_id')
    def _onchange_vehicle_id(self):
        if self.trip_id.vehicle_id != self.vehicle_id:
            self.trip_id = False

    @api.constrains('date')
    def _check_date(self):
        for expense in self:
            if expense.date > fields.Date.context_today(expense):
                raise ValidationError(self.env._('The date cannot be in the future.'))

    @api.constrains('trip_id', 'vehicle_id')
    def _check_trip(self):
        for expense in self:
            if expense.trip_id and expense.trip_id.vehicle_id != expense.vehicle_id:
                raise ValidationError(self.env._(
                    '%(trip)s did not use %(vehicle)s. Choose a trip of the same vehicle.',
                    trip=expense.trip_id.name, vehicle=expense.vehicle_id.display_name))
            if expense.trip_id.state == 'draft':
                raise ValidationError(self.env._('%s has not started yet, so it has no costs.', expense.trip_id.name))

    def write(self, vals):
        if {'vehicle_id', 'category', 'litres', 'trip_id'} & vals.keys() and any(self.mapped('from_completion')):
            raise UserError(self.env._(
                'This fuel entry was made by completing a trip. Only its cost and date can be corrected.'))
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_not_from_completion(self):
        if any(self.mapped('from_completion')):
            raise UserError(self.env._('This fuel entry was made by completing a trip and cannot be deleted.'))

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare

from .mixin import COST_GROUPS, number_key


class Vehicle(models.Model):
    _name = 'routeledger.vehicle'
    _description = 'Vehicle'
    _inherit = ['routeledger.protected', 'mail.thread']  # mail.thread adds the activity history
    _rec_name = 'registration_number'
    _order = 'registration_number'
    _protected_fields = frozenset({
        'status', 'retired', 'registration_key', 'fuel_cost', 'maintenance_cost', 'other_cost', 'total_cost',
        'distance_km', 'trip_litres', 'km_per_litre'})

    registration_number = fields.Char(required=True, copy=False, tracking=True)
    registration_key = fields.Char(compute='_compute_registration_key', store=True, string='Number for Duplicate Check')
    model_name = fields.Char(string='Model', required=True, tracking=True)
    vehicle_type = fields.Selection([
        ('pickup', 'Pickup'),
        ('van', 'Van'),
        ('truck', 'Truck'),
        ('trailer', 'Trailer'),
    ], string='Type', required=True, tracking=True)
    capacity_kg = fields.Float(string='Load Capacity (kg)', digits=(12, 2), required=True, tracking=True)
    odometer = fields.Float(string='Odometer (km)', digits=(12, 1), tracking=True)
    company_id = fields.Many2one('res.company', required=True, readonly=True, default=lambda self: self.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')
    purchase_cost = fields.Monetary(groups=COST_GROUPS)
    retired = fields.Boolean(readonly=True, copy=False)
    status = fields.Selection([
        ('available', 'Available'),
        ('on_trip', 'On Trip'),
        ('in_shop', 'In Shop'),
        ('retired', 'Retired'),
    ], compute='_compute_status', store=True, index=True, tracking=True)
    trip_ids = fields.One2many('routeledger.trip', 'vehicle_id', string='Trips')
    maintenance_ids = fields.One2many('routeledger.maintenance', 'vehicle_id', string='Maintenance')
    expense_ids = fields.One2many('routeledger.expense', 'vehicle_id', string='Fuel and Expenses')

    # What the vehicle costs. Purchase cost is not part of the running cost.
    fuel_cost = fields.Monetary(compute='_compute_costs', store=True, groups=COST_GROUPS)
    maintenance_cost = fields.Monetary(compute='_compute_costs', store=True, groups=COST_GROUPS)
    other_cost = fields.Monetary(
        string='Other Costs', compute='_compute_costs', store=True, groups=COST_GROUPS,
        help='Toll, roadside repair and miscellaneous costs.')
    total_cost = fields.Monetary(
        string='Total Running Cost', compute='_compute_costs', store=True, groups=COST_GROUPS,
        help='Fuel + maintenance + other costs.')

    # How far it drives on its fuel. Only completed trips count.
    distance_km = fields.Float(string='Distance (km)', digits=(12, 1), compute='_compute_efficiency', store=True)
    trip_litres = fields.Float(string='Trip Fuel (litres)', digits=(12, 2), compute='_compute_efficiency', store=True)
    km_per_litre = fields.Float(
        string='Km per Litre', digits=(12, 2), compute='_compute_efficiency', store=True, aggregator=None)

    _registration_key_unique = models.Constraint(
        'UNIQUE(registration_key)',
        'This registration number already exists. Open the existing vehicle instead of adding it again.')
    _capacity_positive = models.Constraint(
        'CHECK(capacity_kg > 0)', 'Load capacity must be more than 0 kg.')
    _odometer_not_negative = models.Constraint(
        'CHECK(odometer >= 0)', 'The odometer cannot be below 0 km.')
    _purchase_cost_not_negative = models.Constraint(
        'CHECK(purchase_cost >= 0)', 'The purchase cost cannot be below 0.')

    @api.depends('registration_number')
    def _compute_registration_key(self):
        for vehicle in self:
            vehicle.registration_key = number_key(vehicle.registration_number)

    @api.depends('retired', 'trip_ids.state', 'maintenance_ids.state')
    def _compute_status(self):
        # Odoo works this out from the real records, so nobody has to remember to change it back.
        for vehicle in self:
            if vehicle.retired:
                vehicle.status = 'retired'
            elif 'dispatched' in vehicle.trip_ids.mapped('state'):
                vehicle.status = 'on_trip'
            elif 'open' in vehicle.maintenance_ids.mapped('state'):
                vehicle.status = 'in_shop'
            else:
                vehicle.status = 'available'

    @api.depends('expense_ids.amount', 'expense_ids.category', 'maintenance_ids.cost')
    def _compute_costs(self):
        for vehicle in self:
            fuel = vehicle.expense_ids.filtered(lambda expense: expense.category == 'fuel')
            vehicle.fuel_cost = sum(fuel.mapped('amount'))
            vehicle.maintenance_cost = sum(vehicle.maintenance_ids.mapped('cost'))
            vehicle.other_cost = sum((vehicle.expense_ids - fuel).mapped('amount'))
            vehicle.total_cost = vehicle.fuel_cost + vehicle.maintenance_cost + vehicle.other_cost

    @api.depends('trip_ids.state', 'trip_ids.distance_km', 'trip_ids.fuel_litres')
    def _compute_efficiency(self):
        for vehicle in self:
            done = vehicle.trip_ids.filtered(lambda trip: trip.state == 'completed')
            vehicle.distance_km = sum(done.mapped('distance_km'))
            vehicle.trip_litres = sum(done.mapped('fuel_litres'))
            vehicle.km_per_litre = vehicle.distance_km / vehicle.trip_litres if vehicle.trip_litres else 0

    @api.constrains('registration_number', 'model_name')
    def _check_text(self):
        for vehicle in self:
            if not number_key(vehicle.registration_number):
                raise ValidationError(self.env._('The registration number needs at least one letter or digit.'))
            if not (vehicle.model_name or '').strip():
                raise ValidationError(self.env._('Enter the vehicle model.'))

    def write(self, vals):
        if {'odometer', 'capacity_kg'} & vals.keys():
            for vehicle in self:
                if vehicle.status == 'on_trip':
                    raise UserError(self.env._(
                        '%s is On Trip. Its odometer and load capacity cannot change until the trip ends.',
                        vehicle.display_name))
        if 'odometer' in vals:
            for vehicle in self:
                done = vehicle.sudo().trip_ids.filtered(lambda trip: trip.state == 'completed')
                lowest = max(done.mapped('final_odometer'), default=0)
                if float_compare(vals['odometer'] or 0, lowest, precision_digits=1) < 0:
                    raise UserError(self.env._(
                        'The odometer of %(vehicle)s cannot go below %(km)g km, the reading of its last completed trip.',
                        vehicle=vehicle.display_name, km=lowest))
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_only_without_history(self):
        for vehicle in self.sudo():
            if vehicle.trip_ids or vehicle.maintenance_ids or vehicle.expense_ids:
                raise UserError(self.env._(
                    '%s has a history and cannot be deleted. Retire it instead.', vehicle.display_name))

    def action_retire(self):
        self.check_access('write')
        self._lock_records()
        for vehicle in self:
            if vehicle.status == 'on_trip':
                raise UserError(self.env._(
                    '%s is On Trip. Complete or cancel the trip before retiring it.', vehicle.display_name))
            if vehicle.retired:
                raise UserError(self.env._('%s is already retired.', vehicle.display_name))
        self._write_protected({'retired': True})

    def action_reactivate(self):
        self.check_access('write')
        self._lock_records()
        for vehicle in self:
            if not vehicle.retired:
                raise UserError(self.env._('%s is not retired.', vehicle.display_name))
        self._write_protected({'retired': False})

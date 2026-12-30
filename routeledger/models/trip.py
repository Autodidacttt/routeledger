from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare, format_date

# The plan of a trip. It can only change while the trip is a draft.
PLAN_FIELDS = {'source', 'destination', 'vehicle_id', 'driver_id', 'cargo_weight', 'planned_distance'}


class Trip(models.Model):
    _name = 'routeledger.trip'
    _description = 'Trip'
    _inherit = ['routeledger.protected', 'mail.thread']
    _order = 'id desc'
    _protected_fields = frozenset({
        'name', 'state', 'start_odometer', 'final_odometer', 'distance_km', 'fuel_litres',
        'dispatched_at', 'completed_at'})

    name = fields.Char(string='Trip Number', readonly=True, copy=False, default='New')
    source = fields.Char(string='From', required=True, tracking=True)
    destination = fields.Char(string='To', required=True, tracking=True)
    vehicle_id = fields.Many2one(
        'routeledger.vehicle', required=True, index=True, ondelete='restrict', tracking=True)
    driver_id = fields.Many2one(
        'routeledger.driver', required=True, index=True, ondelete='restrict', tracking=True)
    cargo_weight = fields.Float(string='Cargo Weight (kg)', digits=(12, 2), required=True, tracking=True)
    planned_distance = fields.Float(string='Planned Distance (km)', digits=(12, 1), required=True, tracking=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('dispatched', 'Dispatched'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='draft', required=True, readonly=True, copy=False, index=True, tracking=True,
        group_expand=True)
    start_odometer = fields.Float(string='Start Odometer (km)', digits=(12, 1), readonly=True, copy=False)
    final_odometer = fields.Float(string='Final Odometer (km)', digits=(12, 1), readonly=True, copy=False)
    distance_km = fields.Float(string='Distance Driven (km)', digits=(12, 1), compute='_compute_distance_km', store=True)
    fuel_litres = fields.Float(string='Fuel Used (litres)', digits=(12, 2), readonly=True, copy=False)
    dispatched_at = fields.Datetime(string='Dispatched On', readonly=True, copy=False)
    completed_at = fields.Datetime(string='Completed On', readonly=True, copy=False)
    dispatch_warning = fields.Text(compute='_compute_dispatch_warning', compute_sudo=True)

    # The database itself refuses double-booking, even if two people click at the same moment.
    _one_dispatched_trip_per_vehicle = models.UniqueIndex(
        "(vehicle_id) WHERE state = 'dispatched'", 'This vehicle is already on another trip.')
    _one_dispatched_trip_per_driver = models.UniqueIndex(
        "(driver_id) WHERE state = 'dispatched'", 'This driver is already on another trip.')
    _cargo_positive = models.Constraint(
        'CHECK(cargo_weight > 0)', 'Cargo weight must be more than 0 kg.')
    _planned_distance_positive = models.Constraint(
        'CHECK(planned_distance > 0)', 'Planned distance must be more than 0 km.')
    _final_odometer_not_lower = models.Constraint(
        "CHECK(state != 'completed' OR final_odometer >= start_odometer)",
        'The final odometer cannot be lower than the starting one.')
    _fuel_positive = models.Constraint(
        "CHECK(state != 'completed' OR fuel_litres > 0)", 'Fuel used must be more than 0 litres.')

    @api.depends('state', 'start_odometer', 'final_odometer')
    def _compute_distance_km(self):
        for trip in self:
            completed = trip.state == 'completed'
            trip.distance_km = trip.final_odometer - trip.start_odometer if completed else 0

    @api.depends('state', 'cargo_weight', 'vehicle_id.status', 'vehicle_id.capacity_kg',
                 'driver_id.status', 'driver_id.license_expiry')
    def _compute_dispatch_warning(self):
        for trip in self:
            trip.dispatch_warning = '\n'.join(trip._dispatch_problems()) if trip.state == 'draft' else False

    @api.constrains('source', 'destination')
    def _check_places(self):
        for trip in self:
            if not (trip.source or '').strip() or not (trip.destination or '').strip():
                raise ValidationError(self.env._('Enter where the trip starts and where it ends.'))

    @api.constrains('cargo_weight', 'vehicle_id')
    def _check_cargo(self):
        for trip in self:
            problem = trip._cargo_problem()
            if problem:
                raise ValidationError(problem)

    # The dispatch checks. The form shows them early as a warning, and Dispatch enforces them.

    def _cargo_problem(self):
        vehicle = self.vehicle_id
        if vehicle and float_compare(self.cargo_weight, vehicle.capacity_kg, precision_digits=2) > 0:
            return self.env._(
                'The cargo is %(cargo)g kg, but %(vehicle)s can carry only %(capacity)g kg. '
                'Reduce the cargo or choose a bigger vehicle.',
                cargo=self.cargo_weight, vehicle=vehicle.display_name, capacity=vehicle.capacity_kg)
        return ''

    def _dispatch_problems(self):
        """Return every reason why this trip cannot be dispatched now, as a list of texts."""
        self.ensure_one()
        _ = self.env._
        vehicle, driver = self.vehicle_id, self.driver_id
        problems = []
        if vehicle.status == 'on_trip':
            problems.append(_('%s is On Trip. Choose another vehicle or complete its current trip.', vehicle.display_name))
        elif vehicle.status == 'in_shop':
            problems.append(_('%s is In Shop. Choose another vehicle or close its repair first.', vehicle.display_name))
        elif vehicle.status == 'retired':
            problems.append(_('%s is Retired. Choose another vehicle.', vehicle.display_name))
        if driver.status == 'on_trip':
            problems.append(_('%s is On Trip. Choose another driver or complete their current trip.', driver.display_name))
        elif driver.status == 'off_duty':
            problems.append(_('%s is Off Duty. Choose another driver.', driver.display_name))
        elif driver.status == 'suspended':
            problems.append(_('%s is Suspended. Choose another driver.', driver.display_name))
        if driver.license_expired:
            problems.append(_(
                "%(driver)s's licence expired on %(date)s. Choose another driver, or ask the Safety Officer to update it.",
                driver=driver.display_name, date=format_date(self.env, driver.license_expiry)))
        cargo = self._cargo_problem()
        if cargo:
            problems.append(cargo)
        return problems

    # Creating, changing and deleting

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._refuse_protected(vals)
        next_number = self.env['ir.sequence'].next_by_code
        numbered = [dict(vals, name=next_number('routeledger.trip')) for vals in vals_list]
        return self._without_protected_defaults()._create_protected(numbered)

    def write(self, vals):
        if PLAN_FIELDS & vals.keys() and any(trip.state != 'draft' for trip in self):
            raise UserError(self.env._('Only a draft trip can be changed. Cancel this trip and plan a new one.'))
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_only_drafts(self):
        if any(trip.state != 'draft' for trip in self):
            raise UserError(self.env._('Only a draft trip can be deleted. The history of other trips must stay.'))

    # Buttons

    def _lock_all(self):
        """Hold the trip, its vehicle and its driver, so two people cannot act at the same moment."""
        self._lock_records()
        self.vehicle_id.sudo()._lock_records()
        self.driver_id.sudo()._lock_records()

    def action_dispatch(self):
        self.check_access('write')
        for trip in self:
            trip._lock_all()
            if trip.state != 'draft':
                raise UserError(self.env._('Only a draft trip can be dispatched. %s is not a draft.', trip.name))
            problems = trip.sudo()._dispatch_problems()
            if problems:
                raise UserError('\n'.join(problems))
            trip._write_protected({
                'state': 'dispatched',
                'dispatched_at': fields.Datetime.now(),
                'start_odometer': trip.vehicle_id.odometer,
            })
            trip.flush_recordset()  # the database checks for double-booking right now

    def action_cancel(self):
        self.check_access('write')
        for trip in self:
            trip._lock_all()
            if trip.state not in ('draft', 'dispatched'):
                raise UserError(self.env._('Only a draft or dispatched trip can be cancelled.'))
            trip._write_protected({'state': 'cancelled'})

    def _complete(self, final_odometer, fuel_litres, fuel_cost):
        """Finish a dispatched trip. Called by the Complete Trip window."""
        self.ensure_one()
        self.check_access('write')
        self._lock_all()
        if self.state != 'dispatched':
            raise UserError(self.env._('Only a dispatched trip can be completed.'))
        if float_compare(final_odometer, self.start_odometer, precision_digits=1) < 0:
            raise UserError(self.env._(
                'The final odometer cannot be lower than the starting one, which was %g km.', self.start_odometer))
        if float_compare(fuel_litres, 0, precision_digits=2) <= 0:
            raise UserError(self.env._('Fuel used must be more than 0 litres.'))
        if self.vehicle_id.currency_id.compare_amounts(fuel_cost, 0) <= 0:
            raise UserError(self.env._('Fuel cost must be more than 0.'))
        self._write_protected({
            'state': 'completed',
            'completed_at': fields.Datetime.now(),
            'final_odometer': final_odometer,
            'fuel_litres': fuel_litres,
        })
        self.vehicle_id.sudo()._write_protected({'odometer': final_odometer})
        # The Dispatcher cannot open expenses, so the server adds this one entry for them.
        self.env['routeledger.expense'].sudo()._create_protected([{
            'vehicle_id': self.vehicle_id.id,
            'trip_id': self.id,
            'date': fields.Date.context_today(self),
            'category': 'fuel',
            'litres': fuel_litres,
            'amount': fuel_cost,
            'from_completion': True,
        }])

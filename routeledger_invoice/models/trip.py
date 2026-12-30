from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError
from odoo.fields import Command

from odoo.addons.routeledger.models.trip import Trip as BaseTrip

FINANCE = 'routeledger.group_finance_analyst'

# These belong to the plan of a trip, so they can only change while it is a draft.
CUSTOMER_FIELDS = {'customer_id', 'trip_price'}


class Trip(models.Model):
    # _inherit without _name: we add to the existing trip model and its table. No new table is made.
    _inherit = 'routeledger.trip'
    # Keep the old protected fields and add ours. create() and write() in routeledger refuse them all.
    _protected_fields = BaseTrip._protected_fields | {'invoice_id'}

    customer_id = fields.Many2one('res.partner', index='btree_not_null', ondelete='restrict', tracking=True)
    currency_id = fields.Many2one(related='vehicle_id.currency_id')
    trip_price = fields.Monetary(
        tracking=True, help='The price before tax. Finance adds tax on the draft invoice if it is needed.')
    # Only Finance may open invoices, so only Finance sees these three.
    invoice_id = fields.Many2one(
        'account.move', readonly=True, copy=False, index='btree_not_null', ondelete='set null', groups=FINANCE)
    invoice_state = fields.Selection(related='invoice_id.state', string='Invoice Status', groups=FINANCE)
    can_create_invoice = fields.Boolean(compute='_compute_can_create_invoice', groups=FINANCE)

    _trip_price_not_negative = models.Constraint(
        'CHECK(trip_price >= 0)', 'The trip price cannot be lower than 0.')

    @api.depends('state', 'customer_id', 'trip_price', 'invoice_id.state')
    def _compute_can_create_invoice(self):
        for trip in self:
            trip.can_create_invoice = not trip._invoice_problem()

    def write(self, vals):
        if CUSTOMER_FIELDS & vals.keys() and any(trip.state != 'draft' for trip in self):
            raise UserError(self.env._('The customer and price can only be changed while the trip is a draft.'))
        return super().write(vals)

    def _invoice_problem(self):
        """Return why this trip cannot be invoiced now, or an empty text if it can."""
        self.ensure_one()
        _ = self.env._
        if self.state != 'completed':
            return _('%s is not completed. Complete the trip first, then create the invoice.', self.name)
        if not self.customer_id:
            return _('%s has no customer, and a completed trip cannot be changed. '
                     'Create this invoice by hand in the Invoicing app.', self.name)
        if self.currency_id.compare_amounts(self.trip_price, 0) <= 0:
            return _('%s has no price, and a completed trip cannot be changed. '
                     'Create this invoice by hand in the Invoicing app.', self.name)
        if self.invoice_id and self.invoice_id.state != 'cancel':
            return _('%s already has an invoice. Open it with the Invoice button. '
                     'To make a new one, cancel the old invoice first.', self.name)
        return ''

    # Buttons

    def action_create_invoice(self):
        """Make one draft customer invoice for this trip and open it."""
        self.ensure_one()
        if not self.env.user.has_group(FINANCE):
            raise AccessError(self.env._('Only a Finance Analyst can create an invoice for a trip.'))
        self._lock_records()  # two clicks at the same moment: only one gets past this line
        problem = self._invoice_problem()
        if problem:
            raise UserError(problem)
        # Made with the user's own Invoicing rights, in the company that owns the vehicle.
        invoice = self.env['account.move'].with_company(self.vehicle_id.company_id).create({
            'move_type': 'out_invoice',
            'partner_id': self.customer_id.id,
            'currency_id': self.currency_id.id,
            'invoice_origin': self.name,
            'invoice_line_ids': [Command.create({
                'name': self.env._('Transport: %(start)s to %(end)s (%(trip)s)',
                                   start=self.source, end=self.destination, trip=self.name),
                'quantity': 1,
                'price_unit': self.trip_price,
            })],
        })
        # Finance can only read trips, so sudo() is used for this one value.
        self.sudo()._write_protected({'invoice_id': invoice.id})
        return self.action_open_invoice()

    def action_open_invoice(self):
        self.ensure_one()
        if not self.invoice_id:
            raise UserError(self.env._('%s has no invoice yet.', self.name))
        return {
            'type': 'ir.actions.act_window',
            'name': self.env._('Invoice'),
            'res_model': 'account.move',
            'res_id': self.invoice_id.id,
            'view_mode': 'form',
        }

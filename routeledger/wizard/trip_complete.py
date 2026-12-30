from odoo import fields, models


class TripComplete(models.TransientModel):
    _name = 'routeledger.trip.complete'
    _description = 'Complete Trip'

    trip_id = fields.Many2one('routeledger.trip', required=True, readonly=True, ondelete='cascade')
    vehicle_id = fields.Many2one(related='trip_id.vehicle_id')
    start_odometer = fields.Float(related='trip_id.start_odometer')
    final_odometer = fields.Float(string='Final Odometer (km)', digits=(12, 1), required=True)
    fuel_litres = fields.Float(string='Fuel Used (litres)', digits=(12, 2), required=True)
    currency_id = fields.Many2one(related='trip_id.vehicle_id.currency_id')
    fuel_cost = fields.Monetary(required=True)

    def action_complete(self):
        self.ensure_one()
        self.trip_id._complete(self.final_odometer, self.fuel_litres, self.fuel_cost)
        return {'type': 'ir.actions.act_window_close'}

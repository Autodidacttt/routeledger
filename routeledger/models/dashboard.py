from odoo import api, models
from odoo.exceptions import AccessError


class Dashboard(models.AbstractModel):
    """Numbers for the dashboard. It has no table: every number is counted when the page opens."""
    _name = 'routeledger.dashboard'
    _description = 'RouteLedger Dashboard'

    @api.model
    def get_data(self):
        """Return only the parts that this user's roles may read."""
        vehicles = self.env['routeledger.vehicle']
        data = {'sections': [], 'utilisation': False, 'costs': False}
        _ = self.env._

        if vehicles.has_access('read'):
            data['sections'].append(self._section(_('Vehicles'), 'routeledger.vehicle', [
                (_('Available'), 'success', [('status', '=', 'available')]),
                (_('On Trip'), 'info', [('status', '=', 'on_trip')]),
                (_('In Shop'), 'warning', [('status', '=', 'in_shop')]),
            ]))
            data['utilisation'] = self._utilisation()
        if self.env['routeledger.trip'].has_access('read'):
            data['sections'].append(self._section(_('Trips'), 'routeledger.trip', [
                (_('Draft'), 'warning', [('state', '=', 'draft')]),
                (_('Dispatched'), 'info', [('state', '=', 'dispatched')]),
            ]))
        if self.env['routeledger.driver'].has_access('read'):
            data['sections'].append(self._section(_('Drivers'), 'routeledger.driver', [
                (_('On Duty'), 'success', [('status', 'in', ['available', 'on_trip'])]),
                (_('Off Duty'), 'secondary', [('status', '=', 'off_duty')]),
                (_('Suspended'), 'danger', [('status', '=', 'suspended')]),
            ]))
        if self.env['routeledger.expense'].has_access('read'):
            data['costs'] = self._costs()

        if not data['sections']:
            raise AccessError(_('You have no RouteLedger role. Ask the Fleet Manager to give you one.'))
        return data

    def _section(self, title, model, cards):
        """Each card carries the filter it was counted with, so its list always matches the number."""
        return {
            'title': title,
            'cards': [{
                'label': label,
                'color': color,
                'value': self.env[model].search_count(domain),
                'action': {'name': f'{title}: {label}', 'res_model': model, 'domain': domain},
            } for label, color, domain in cards],
        }

    def _utilisation(self):
        """Vehicles on trip ÷ vehicles not retired × 100."""
        vehicles = self.env['routeledger.vehicle']
        domain = [('status', '!=', 'retired')]
        fleet = vehicles.search_count(domain)
        on_trip = vehicles.search_count([('status', '=', 'on_trip')])
        return {
            'percent': round(on_trip / fleet * 100, 1) if fleet else 0,
            'on_trip': on_trip,
            'fleet': fleet,
            'action': {
                'name': self.env._('Vehicles: Not Retired'), 'res_model': 'routeledger.vehicle', 'domain': domain},
        }

    def _costs(self):
        vehicles = self.env['routeledger.vehicle']
        totals = vehicles._read_group([], aggregates=['total_cost:sum'])
        top = vehicles.search([('total_cost', '>', 0)], order='total_cost desc, registration_number', limit=5)
        return {
            'currency_id': self.env.company.currency_id.id,
            'total': totals[0][0] or 0,
            'vehicles': [{
                'id': vehicle.id,
                'name': vehicle.display_name,
                'total_cost': vehicle.total_cost,
                # Blank when the vehicle has no completed trip.
                'km_per_litre': vehicle.km_per_litre if vehicle.trip_litres else False,
            } for vehicle in top],
        }

"""Code shared by our models."""
from odoo import api, models
from odoo.exceptions import LockError, UserError

# Only people with these roles can see money.
COST_GROUPS = 'routeledger.group_fleet_manager,routeledger.group_finance_analyst'


def number_key(text):
    """Keep only letters and digits, in capitals: 'gj-01 ab 1234' becomes 'GJ01AB1234'.

    We show the number as typed, and use this key to find duplicates.
    """
    return ''.join(char for char in (text or '') if char.isalnum()).upper()


class ProtectedMixin(models.AbstractModel):
    """Stops people from typing values that only our buttons and rules may set."""
    _name = 'routeledger.protected'
    _description = 'RouteLedger protected fields'

    # Each model lists its own protected fields.
    _protected_fields = frozenset()

    def _refuse_protected(self, vals):
        names = sorted(self._protected_fields & vals.keys())
        if names:
            labels = ', '.join(self._fields[name].string for name in names)
            raise UserError(self.env._(
                'This is set automatically and cannot be changed by hand: %s. Use the buttons on the form.', labels))

    def _without_protected_defaults(self):
        """Drop "default_status" and similar, so the context cannot get around the check."""
        blocked = {f'default_{name}' for name in self._protected_fields}
        return self.with_context({key: value for key, value in self.env.context.items() if key not in blocked})

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._refuse_protected(vals)
        return super(ProtectedMixin, self._without_protected_defaults()).create(vals_list)

    def write(self, vals):
        self._refuse_protected(vals)
        return super().write(vals)

    # These two skip the check. Their names start with _, so they cannot be called from outside.

    def _create_protected(self, vals_list):
        return super().create(vals_list)

    def _write_protected(self, vals):
        return super().write(vals)

    def _lock_records(self):
        """Hold these records until we finish, then read their newest values."""
        try:
            self.lock_for_update()
        except LockError:
            names = ', '.join(self.mapped('display_name'))
            raise UserError(self.env._(
                'Someone else is changing %s right now. Wait a moment and try again.', names)) from None
        self.invalidate_recordset()

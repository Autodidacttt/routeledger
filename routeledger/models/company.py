import logging

from odoo import models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class ResCompany(models.Model):
    _inherit = 'res.company'

    def _routeledger_demo_currency(self):
        """Used only by the demo data: show amounts in Indian rupees.

        Odoo refuses a new currency when the company already has accounting
        entries. Then we keep the company's currency and load the rest.
        """
        rupee = self.env.ref('base.INR')
        try:
            with self.env.cr.savepoint():
                rupee.active = True
                self.write({'currency_id': rupee.id})
        except UserError as error:
            _logger.info("Demo data keeps the company currency: %s", error)

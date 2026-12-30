from unittest.mock import patch

from odoo.exceptions import UserError
from odoo.tests import TransactionCase


class TestDemoCurrency(TransactionCase):

    def test_new_company_gets_rupees(self):
        company = self.env['res.company'].create({'name': 'New Transport', 'currency_id': self.env.ref('base.USD').id})
        company._routeledger_demo_currency()
        self.assertEqual(company.currency_id.name, 'INR')

    def test_refused_currency_does_not_stop_the_demo_data(self):
        """A company with accounting entries keeps its currency, without an error."""
        company = self.env['res.company'].create({'name': 'Old Transport', 'currency_id': self.env.ref('base.USD').id})
        with patch.object(self.registry['res.company'], 'write', side_effect=UserError('journal items exist')):
            company._routeledger_demo_currency()
        self.assertEqual(company.currency_id.name, 'USD')

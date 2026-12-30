from odoo.exceptions import AccessError, UserError
from odoo.tests import Form, tagged

from odoo.addons.routeledger.tests.common import RouteLedgerCase
from odoo.addons.routeledger_invoice import uninstall_hook


@tagged('post_install', '-at_install')
class TestTripInvoice(RouteLedgerCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # An invoice needs a sales journal. A database without a chart of accounts has none.
        if not cls.env['account.journal'].search_count(
                [('type', '=', 'sale'), ('company_id', '=', cls.env.company.id)]):
            cls.env['account.chart.template'].try_loading('generic_coa', company=cls.env.company, install_demo=False)
        cls.customer = cls.env['res.partner'].create({'name': 'Test Customer'})
        cls.other_customer = cls.env['res.partner'].create({'name': 'Other Customer'})

    def setUp(self):
        super().setUp()
        self.van = self._vehicle()
        self.driver = self._driver()

    def _planned(self, **extra):
        return self._trip(self.van, self.driver, **{
            'customer_id': self.customer.id, 'trip_price': 8000, **extra})

    def _completed(self, **extra):
        """A completed trip, seen by the Finance Analyst."""
        trip = self._planned(**extra)
        trip.action_dispatch()
        self._complete(trip, final=self.van.odometer + 260)
        return trip.with_user(self.finance)

    def _refused(self, trip, text):
        self.assertFalse(trip.with_user(self.finance).can_create_invoice)
        before = self.env['account.move'].search_count([])
        with self.assertRaisesRegex(UserError, text):
            trip.with_user(self.finance).action_create_invoice()
        self.assertEqual(self.env['account.move'].search_count([]), before)

    # The full flow

    def test_full_flow(self):
        trip = self._completed()
        self.assertTrue(trip.can_create_invoice)
        action = trip.action_create_invoice()
        invoice = trip.invoice_id
        self.assertEqual((action['res_model'], action['res_id']), ('account.move', invoice.id))
        self.assertEqual((invoice.move_type, invoice.state), ('out_invoice', 'draft'))
        self.assertEqual(invoice.partner_id, self.customer)
        self.assertEqual(invoice.invoice_origin, trip.name)
        self.assertEqual(invoice.currency_id, self.van.currency_id)
        self.assertEqual(invoice.create_uid, self.finance)
        self.assertEqual(len(invoice.invoice_line_ids), 1)
        self.assertEqual(invoice.invoice_line_ids.name, f'Transport: Ahmedabad to Surat ({trip.name})')
        self.assertEqual((invoice.invoice_line_ids.quantity, invoice.invoice_line_ids.price_unit), (1, 8000))
        self.assertEqual(invoice.amount_untaxed, 8000)
        self.assertFalse(trip.can_create_invoice)
        self.assertEqual(trip.action_open_invoice()['res_id'], invoice.id)
        invoice.action_post()  # Finance can finish the work in Odoo
        self.assertEqual(trip.invoice_state, 'posted')
        self._refused(trip, 'already has an invoice')

    # Each refused case

    def test_trip_must_be_completed(self):
        trip = self._planned()
        self._refused(trip, 'is not completed')
        trip.action_dispatch()
        self._refused(trip, 'is not completed')
        trip.action_cancel()
        self._refused(trip, 'is not completed')

    def test_customer_and_price_are_needed(self):
        self._refused(self._completed(customer_id=False), 'has no customer')
        self._refused(self._completed(trip_price=0), 'has no price')

    def test_negative_price_is_refused(self):
        self._assert_database_refuses(lambda: self._planned(trip_price=-1))

    def test_open_without_an_invoice(self):
        with self.assertRaisesRegex(UserError, 'no invoice yet'):
            self._completed().action_open_invoice()

    # One active invoice for a trip

    def test_second_click_is_refused(self):
        trip = self._completed()
        trip.action_create_invoice()
        first = trip.invoice_id
        self._refused(trip, 'already has an invoice')
        self.assertEqual(trip.invoice_id, first)

    def test_new_invoice_after_cancel(self):
        trip = self._completed()
        trip.action_create_invoice()
        first = trip.invoice_id
        first.button_cancel()
        self.assertTrue(trip.can_create_invoice)
        trip.action_create_invoice()
        self.assertNotEqual(trip.invoice_id, first)
        self.assertEqual((first.state, trip.invoice_state), ('cancel', 'draft'))

    def test_new_invoice_after_delete(self):
        trip = self._completed()
        trip.action_create_invoice()
        trip.invoice_id.unlink()
        self.assertFalse(trip.invoice_id)
        self.assertEqual(trip.state, 'completed')
        trip.action_create_invoice()
        self.assertEqual(trip.invoice_state, 'draft')

    # Roles

    def test_only_finance_can_create_an_invoice(self):
        trip = self._completed()
        for user in self.manager + self.dispatcher + self.safety + self.employee:
            with self.subTest(user=user.login):
                with self.assertRaises(AccessError):
                    trip.with_user(user).action_create_invoice()
                with self.assertRaises(AccessError):
                    trip.with_user(user).action_open_invoice()
                with self.assertRaises(AccessError):
                    trip.with_user(user).read(['invoice_id'])
        self.assertFalse(trip.invoice_id)

    def test_finance_gets_only_the_invoicing_right(self):
        self.assertTrue(self.finance.has_group('account.group_account_invoice'))
        for group in ('account.group_account_manager', 'account.group_account_user', 'base.group_system'):
            self.assertFalse(self.finance.has_group(group))
        for user in self.manager + self.dispatcher + self.safety:
            self.assertFalse(user.has_group('account.group_account_invoice'))

    def test_fleet_manager_can_still_manage_finance_people(self):
        """The extra Odoo right must not make the Team screen treat them as an administrator."""
        member = self.env['routeledger.team.member'].with_user(self.manager).browse(self.finance.id)
        self.assertTrue(member.can_manage)

    def test_uninstall_takes_the_right_back(self):
        uninstall_hook(self.env)
        self.assertFalse(self.finance.has_group('account.group_account_invoice'))
        self.assertTrue(self.finance.has_group('routeledger.group_finance_analyst'))
        self.assertTrue(self.finance._is_internal())

    # invoice_id cannot be typed

    def test_invoice_cannot_be_set_by_hand(self):
        invoice = self.env['account.move'].create({'move_type': 'out_invoice', 'partner_id': self.customer.id})
        trip = self._planned()
        for user in self.dispatcher + self.finance + self.env.ref('base.user_admin'):
            with self.subTest(user=user.login), self.assertRaises((UserError, AccessError)):
                trip.with_user(user).write({'invoice_id': invoice.id})
        with self.assertRaisesRegex(UserError, 'set automatically'):
            trip.sudo().write({'invoice_id': invoice.id})
        with self.assertRaisesRegex(UserError, 'set automatically'):
            self._planned(invoice_id=invoice.id)
        sneaky = trip.with_context(default_invoice_id=invoice.id).create({
            'source': 'A', 'destination': 'B', 'vehicle_id': self.van.id, 'driver_id': self.driver.id,
            'cargo_weight': 1, 'planned_distance': 1})
        self.assertFalse(sneaky.sudo().invoice_id)

    def test_old_protected_fields_are_still_protected(self):
        with self.assertRaises(UserError):
            self._planned().write({'state': 'completed'})

    def test_copy_does_not_take_the_invoice(self):
        trip = self._completed()
        trip.action_create_invoice()
        copy = trip.with_user(self.dispatcher).copy()
        self.assertFalse(copy.sudo().invoice_id)
        self.assertEqual((copy.state, copy.customer_id, copy.trip_price), ('draft', self.customer, 8000))

    # Customer and price are part of the plan

    def test_customer_and_price_are_locked_after_dispatch(self):
        trip = self._planned()
        trip.write({'customer_id': self.other_customer.id, 'trip_price': 9000})  # a draft can change
        trip.action_dispatch()
        for vals in ({'customer_id': self.customer.id}, {'trip_price': 1}):
            with self.subTest(vals=vals), self.assertRaisesRegex(UserError, 'while the trip is a draft'):
                trip.write(vals)
        self._complete(trip)
        with self.assertRaises(UserError):
            trip.write({'trip_price': 1})
        self.assertEqual((trip.customer_id, trip.trip_price), (self.other_customer, 9000))

    def test_finance_cannot_change_customer_or_price(self):
        for vals in ({'customer_id': self.customer.id}, {'trip_price': 1}):
            with self.assertRaises(AccessError):
                self._planned().with_user(self.finance).write(vals)

    def test_customer_of_a_trip_cannot_be_deleted(self):
        self._planned()
        self._assert_database_refuses(self.customer.unlink)

    # The form for each role

    def test_form_for_each_role(self):
        trip = self._completed()
        arch = {user: self.env['routeledger.trip'].with_user(user).get_view(view_type='form')['arch']
                for user in self.dispatcher + self.manager + self.finance}
        for user, view in arch.items():
            with self.subTest(user=user.login):
                self.assertIn('Customer and Price', view)
                self.assertEqual('action_create_invoice' in view, user == self.finance)
                self.assertEqual('action_open_invoice' in view, user == self.finance)
        self.assertTrue(Form(trip).can_create_invoice)
        with Form(self._planned()) as form:
            form.customer_id = self.other_customer
            form.trip_price = 500

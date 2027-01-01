import re

from lxml import html

from odoo.tests import HttpCase, tagged

from odoo.addons.routeledger_website import post_init_hook, uninstall_hook

PAGES = {
    '/transport': 'page_home',
    '/transport/services': 'page_services',
    '/transport/about': 'page_about',
    '/transport/contact': 'page_contact',
}
DETAIL_PAGES = ['/transport', '/transport/about', '/transport/contact']


@tagged('post_install', '-at_install')
class TestTransportWebsite(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.website = cls.env['website'].search([], limit=1)
        cls.website.homepage_url = False
        cls.company = cls.website.company_id
        cls.company.write({
            'name': 'Test Transport Co', 'street': '12 Test Road', 'street2': False, 'city': 'Testville', 'zip': '99001',
            'phone': '+91 (79) 5555-0101', 'email': 'hello@transport.example'})

    def _open(self, url):
        """Open a page as a visitor who is not logged in."""
        response = self.url_open(url)
        self.assertEqual(response.status_code, 200, url)
        return html.fromstring(response.text)

    def _wrap(self, url):
        return self._open(url).get_element_by_id('wrap')

    def _page(self, name):
        return self.env.ref(f'routeledger_website.{name}')

    # The pages

    def test_visitor_can_open_every_page(self):
        titles, descriptions = set(), set()
        for url in PAGES:
            with self.subTest(url=url):
                page = self._open(url)
                self.assertEqual(len(page.xpath('//h1')), 1)
                titles.add(page.findtext('.//title'))
                descriptions.add(page.xpath('//meta[@name="description"]/@content')[0])
        self.assertEqual((len(titles), len(descriptions)), (4, 4))  # each page has its own

    def test_links_and_pictures_work(self):
        links = set()
        for url in PAGES:
            wrap = self._wrap(url)
            for picture in wrap.xpath('.//img'):
                self.assertTrue(picture.get('alt'), url)
                self.assertTrue(picture.get('src').startswith('/'), 'No pictures from other websites')
                links.add(picture.get('src'))
            links |= {link for link in wrap.xpath('.//a/@href') if link.startswith('/')}
            self.assertFalse([link for link in wrap.xpath('.//a/@href') if link.startswith('http')])
        for link in links:
            with self.subTest(link=link):
                self.assertEqual(self.url_open(link).status_code, 200)

    def test_menu_links(self):
        menus = self.website.menu_id.child_id.filtered(lambda menu: menu.url in PAGES)
        self.assertEqual(set(menus.mapped('url')), set(PAGES))
        self.assertEqual(set(menus.mapped('name')), {'Transport', 'Services', 'About', 'Get in Touch'})

    # Company details

    def test_details_come_from_the_company(self):
        for url in DETAIL_PAGES:
            with self.subTest(url=url):
                wrap = self._wrap(url)
                text = wrap.text_content()
                for value in ('Test Transport Co', '12 Test Road', 'Testville', '+91 (79) 5555-0101', 'hello@transport.example'):
                    self.assertIn(value, text)
                self.assertTrue(wrap.xpath('.//a[@href="tel:+917955550101"]'))
                self.assertTrue(wrap.xpath('.//a[@href="mailto:hello@transport.example"]'))
        self.company.write({'name': 'New Name Ltd', 'phone': '12345678', 'email': 'new@transport.example', 'city': 'Newtown'})
        for url in DETAIL_PAGES:
            with self.subTest(url=url):
                text = self._wrap(url).text_content()
                for value in ('New Name Ltd', '12345678', 'new@transport.example', 'Newtown'):
                    self.assertIn(value, text)
                self.assertNotIn('Test Transport Co', text)

    def test_empty_details_are_hidden(self):
        for field, name in (('phone', 'phone'), ('email', 'email'), ('street', 'address')):
            self.company.write({field: False, **({'city': False, 'zip': False} if field == 'street' else {})})
            for url in PAGES:
                with self.subTest(url=url, field=field):
                    self.assertFalse(self._wrap(url).find_class(f'rl_company_{name}'))
        wrap = self._wrap('/transport/contact')
        self.assertEqual(len(wrap.find_class('card')), 1)  # only the name is left
        self.assertFalse(wrap.xpath('.//a[starts-with(@href, "tel:") or starts-with(@href, "mailto:")]'))
        self.assertFalse(wrap.find_class('rl_reminder'))  # the note is not for visitors
        self.authenticate('admin', 'admin')
        self.assertTrue(self._wrap('/transport/contact').find_class('rl_reminder'))

    def test_logo_is_hidden_until_there_is_a_real_one(self):
        self.company.logo = self.company._get_logo()
        self.assertFalse(self._wrap('/transport/contact').find_class('rl_logo'))
        self.company.logo = self.website.favicon
        logo = self._wrap('/transport/contact').find_class('rl_logo')[0]
        self.assertTrue(self.url_open(logo.get('src')).headers['Content-Type'].startswith('image/'))

    def test_no_private_data(self):
        """If RouteLedger is installed too, nothing from it may appear."""
        text = ' '.join(self._wrap(url).text_content() for url in PAGES)
        for model, names in {
            'routeledger.vehicle': ['registration_number'],
            'routeledger.driver': ['name', 'phone', 'license_number'],
            'routeledger.trip': ['name'],
        }.items():
            if model in self.env:
                for record in self.env[model].search([]):
                    for name in names:
                        self.assertNotIn(record[name], text)
        for user in self.env['res.users'].search([('share', '=', False)]):
            self.assertNotIn(user.login, re.findall(r'[\w.@+-]+', text))

    # Home page

    def test_install_makes_our_page_the_home_page(self):
        other = self.env['website'].create({'name': 'Other'})
        post_init_hook(self.env)
        self.assertEqual(self.website.homepage_url, '/transport')
        self.assertEqual(self._open('/').findtext('.//title'), self._open('/transport').findtext('.//title'))
        self.assertFalse(other.homepage_url)  # only the first website changes
        uninstall_hook(self.env)
        self.assertFalse(self.website.homepage_url)

    def test_install_keeps_a_home_page_somebody_chose(self):
        self.website.homepage_url = '/contactus'
        post_init_hook(self.env)
        self.assertEqual(self.website.homepage_url, '/contactus')
        uninstall_hook(self.env)
        self.assertEqual(self.website.homepage_url, '/contactus')

    def test_switch_the_home_page_and_back(self):
        def headline(url):
            return self._open(url).findtext('.//title')

        def is_ours():
            return headline('/') == headline('/transport')
        self.assertFalse(is_ours())
        self.website.homepage_url = '/transport'
        self.assertTrue(is_ours())
        self.website.homepage_url = False
        self.assertFalse(is_ours())

    def test_uninstall_resets_only_our_home_page(self):
        other = self.env['website'].create({'name': 'Other', 'homepage_url': '/contactus'})
        for url in PAGES:
            self.website.homepage_url = url
            uninstall_hook(self.env)
            self.assertFalse(self.website.homepage_url)
        self.assertEqual(other.homepage_url, '/contactus')

    def test_uninstall_finds_an_edited_page_with_a_new_address(self):
        self._page('page_home').with_context(website_id=self.website.id).arch = self._page('page_home').arch.replace(
            'What we do', 'What we do best')
        copy = self.env['website.page'].search([('key', '=', 'routeledger_website.home'), ('website_id', '=', self.website.id)])
        self.assertEqual(len(copy), 1)
        copy.with_context(website_id=self.website.id).url = '/my-transport'
        self.website.homepage_url = '/my-transport'
        uninstall_hook(self.env)
        self.assertFalse(self.website.homepage_url)

    # Editing

    def test_steps_block_has_the_parts_the_editor_needs(self):
        """Without these drawings, typing in the website editor shows an error."""
        steps = self._wrap('/transport').find_class('s_process_steps')[0]
        self.assertEqual(len(steps.find_class('s_process_step')), 3)
        self.assertEqual(len(steps.xpath('.//*[contains(@class, "s_process_step_connector")]/*[local-name()="path"]')), 3)
        self.assertEqual(len(steps.find_class('s_process_steps_arrow_head')), 1)

    def test_edit_is_a_copy(self):
        """The website editor saves a copy, so an upgrade of our file cannot overwrite it."""
        view = self.env.ref('routeledger_website.home')
        view.with_context(website_id=self.website.id).arch = view.arch.replace('What we do', 'What I changed')
        self.assertIn('What I changed', self._wrap('/transport').text_content())
        self.assertNotIn('What I changed', view.with_context(website_id=False).arch)

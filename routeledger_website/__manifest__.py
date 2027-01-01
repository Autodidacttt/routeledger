{
    'name': 'RouteLedger Website',
    'version': '20.0.1.0.0',
    'category': 'Website',
    'summary': 'Public pages for a transport and cargo company',
    'author': 'RouteLedger',
    'license': 'LGPL-3',
    'depends': ['website'],
    'data': [
        'views/company_templates.xml',
        'views/home_page.xml',
        'views/services_page.xml',
        'views/about_page.xml',
        'views/contact_page.xml',
        'data/pages.xml',
        'data/menus.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'routeledger_website/static/src/scss/transport.scss',
        ],
    },
    'post_init_hook': 'post_init_hook',
    'uninstall_hook': 'uninstall_hook',
    'application': False,
    'auto_install': False,
    'installable': True,
}

{
    'name': 'RouteLedger Invoicing',
    'version': '20.0.1.0.0',
    'category': 'Supply Chain',
    'summary': 'Create a customer invoice from a completed trip',
    'author': 'RouteLedger',
    'license': 'LGPL-3',
    'depends': ['routeledger', 'account'],
    'data': [
        'security/groups.xml',
        'views/trip_views.xml',
    ],
    'uninstall_hook': 'uninstall_hook',
    'application': False,
    'auto_install': False,
    'installable': True,
}

{
    'name': 'RouteLedger',
    'version': '20.0.1.0.0',
    'category': 'Supply Chain',
    'summary': 'Vehicles, drivers, trips and running costs in one place',
    'author': 'RouteLedger',
    'license': 'LGPL-3',
    'depends': ['base', 'web', 'mail'],
    'data': [
        'security/routeledger_groups.xml',
        'security/ir.access.csv',
        'data/sequence.xml',
        'views/vehicle_views.xml',
        'views/driver_views.xml',
        'views/trip_views.xml',
        'views/maintenance_views.xml',
        'views/expense_views.xml',
        'views/team_views.xml',
        'views/dashboard_views.xml',
        'views/report_views.xml',
        'views/menus.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'routeledger/static/src/**/*',
        ],
    },
    'demo': [
        'demo/demo.xml',
    ],
    'application': True,
    'installable': True,
}

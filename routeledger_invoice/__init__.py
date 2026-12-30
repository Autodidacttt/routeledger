from . import models


def uninstall_hook(env):
    """Take back the Invoicing right that security/groups.xml gave to the Finance Analyst.

    Odoo removes our fields and views by itself, but not a change we made
    to a role that belongs to another module.
    """
    finance = env.ref('routeledger.group_finance_analyst', raise_if_not_found=False)
    invoicing = env.ref('account.group_account_invoice', raise_if_not_found=False)
    if finance and invoicing:
        finance.implied_ids -= invoicing

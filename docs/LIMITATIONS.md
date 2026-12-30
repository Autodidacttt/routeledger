# Known limitations

## Not built yet

The extras from the problem statement: ready-made search filters, charts, a CSV export button, licence expiry reminders, revenue and return on investment, PDF export and dark mode. Odoo's own search box and list export still work.

## Invoicing module (routeledger_invoice)

- **A trip completed without a customer or price cannot use Create Invoice**, because the plan is locked. This includes trips completed before the module was installed. Make those invoices by hand in Invoicing.
- **Tax is not added by itself**, unless the income account has a tax. Finance adds it on the draft.
- **A cancelled invoice can be set back to draft in Odoo**, even after a new one was made. The trip shows only the newest invoice.
- **A credit note does not free the trip.** Only a cancelled or deleted invoice allows a new one.
- **The Finance Analyst gets Odoo's whole Invoicing right.** They can also see and change other invoices, vendor bills and payments. Odoo has no smaller right that can create invoices.
- **RouteLedger roles cannot create contacts.** The administrator adds customers, or gives someone Odoo's contact right.
- **Uninstalling deletes the customer, price and invoice link of every trip.** The invoices stay.

## Public website (routeledger_website)

- **The header belongs to the whole website.** Its logo, phone number and Contact Us button are not from this module. A new Odoo website shows an example phone number there. Change it in the website editor.
- **No contact form.** Visitors call or send an email. A form needs an outgoing mail server.
- **Uninstalling removes the four pages, with the changes made in the editor.**
- **Colours come from the website theme.** With Linea, white text on the grey buttons has a contrast of 3.7, a little under the recommended 4.5.
- **English only.** The texts can be translated in the website editor.

## How it works today

- **One company and one currency.** Several companies in one database are not supported.
- **A new database starts in US dollars.** Set the company currency before you begin. The demo data sets INR, unless the company already has accounting entries. Odoo does not allow the change then, so amounts show in the old currency.
- **The dashboard does not refresh by itself.** Open it again to see new numbers.
- **Licence category and vehicle type are not compared.** A driver with a Light licence can be given a truck. The problem statement does not ask for this check.
- **An expired licence does not stop a trip that has already started.** The check happens at dispatch.
- **A completed or cancelled trip cannot be changed.** If a wrong odometer was entered, only the cost and date of the fuel entry can be corrected.
- **A closed maintenance record cannot be changed or opened again.** Open a new one.
- **Costs of an open repair already count in the totals.**
- **The Fleet Manager cannot reset an administrator's password** or change anyone who has other Odoo rights. The Odoo administrator does that.
- **Odoo's login page may offer "Don't have an account?".** People who sign up there get no RouteLedger role and see nothing. An administrator can turn this off in the Odoo settings, under customer accounts.
- **Tested on Odoo 20.0 on Windows with Chromium.** Other browsers and real phones were not tested. Phone checks used a phone-sized window.
- **"Odoo Session Expired" can appear on Windows.** In fast automatic tests it appeared about 2 times in 90 page loads, on Odoo's own screens too. It is not caused by this module. Reload the page. Anything not saved must be typed again.

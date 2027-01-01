# RouteLedger: instructions and handoff for coding agents

Read this file and `docs/` before changing anything. Update this file after every task.

## 1. Project and goal

RouteLedger is a custom Odoo 20 module for a transport company, built as practice for an Odoo hackathon. It must look and behave like a product a real company would use, and the owner must understand the code.

- Repository: https://github.com/Autodidacttt/routeledger, single branch `main`
- The owner works alone on this project and is a beginner in Python and Odoo.

## 2. Problem summary

The company tracks its fleet in Excel files and on paper. Vehicles get booked twice, drivers with expired licences are sent out, workshop vehicles look free, and nobody knows what a vehicle costs to run. One app must manage vehicles, drivers, trips, maintenance and costs, and enforce the rules itself.

Roles: Fleet Manager, Dispatcher, Safety Officer, Finance Analyst.

## 3. Approved design

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): models, access, screens and build plan
- [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md): features, rules and their status

## 4. Decisions confirmed by the owner on 29 December 2026

| # | Question | Decision |
|---|---|---|
| 1 | Own models or Odoo's Fleet app? | Our own models |
| 2 | How does the Fleet Manager manage users? | A Team screen that gives only the four RouteLedger roles |
| 3 | Can a driver be suspended during a trip? | No, only after the trip ends |
| 4 | Who sees costs? | Fleet Manager and Finance Analyst only |
| 5 | Vehicle types | Pickup, Van, Truck, Trailer |
| 6 | Licence categories | Light (LMV), Heavy (HMV) |
| 7 | Is a licence valid on its expiry date? | Yes |
| 8 | Can cargo equal the capacity? | Yes |
| 9 | Can two draft trips use the same vehicle? | Yes. The check happens at dispatch |
| 10 | Can a vehicle on a trip enter maintenance? | No |
| 11 | One of two open repairs is closed | The vehicle stays In Shop |
| 12 | Who counts as a driver on duty? | Available and On Trip drivers |
| 13 | How is fuel recorded at completion? | Litres and cost create one fuel entry |
| 14 | How is km per litre calculated? | Distance of completed trips ÷ their litres |

The Dispatcher types the fuel cost when completing a trip, but cannot read cost records or totals.

## 5. Working rules

1. Ask before adding, changing, downloading or deleting anything outside an approved task.
2. **Build Stages 1 to 5 without stopping for approval** (owner, 29 December 2026). Test every task yourself before the next one. After Stage 5, stop. Do not start Stage 6 (extras).
3. Finish every core feature before any extra.
4. Never say something works without testing it.
5. Never print or commit passwords. `odoo.conf` contains passwords: do not show or copy it.
6. Work only inside this repository. Use only databases whose names start with `routeledger_`. Never touch `odoo_practice`, `odoo.conf`, Odoo's own files or other modules. `routeledger_test` holds a vehicle the owner added by hand: never delete that database.
7. Do not open or copy `mock_project_solution`. This project must be original.
8. **The owner commits and pushes. Agents never do** (owner, 30 December 2026). This replaces all earlier rules about commits and pushes, here and in `docs/`. The repository is public: tell the owner if a change holds a password or private file.
9. No force-push and no deleted history.
10. If something small is unclear, choose the simplest safe option and write it in section 14.
11. Use very simple English and short reports: done, tested, next. Explain which file changed and why.

## 6. Setup and commands

- Odoo 20.0 on Windows, PostgreSQL 18. The Odoo service uses port 8069, so tests use 8070.
- Test database: `routeledger_test`.

PowerShell, with your own paths in place of `<...>`:

```powershell
& "<python.exe>" "<odoo-bin>" -c "<odoo.conf>" --addons-path="<odoo addons>,<this repository>" -d routeledger_test -i routeledger --test-enable --test-tags /routeledger --stop-after-init --http-port 8070 --logfile="<log file>"
```

- Upgrade: use `-u routeledger` in place of `-i routeledger`.
- A good run says `0 failed, 0 error(s)`. Also search the log for `ERROR`, `WARNING` and `not added`.

## 7. Odoo 20 rules

Check the Odoo 20 documentation or installed source, never older examples.

- Access: `security/ir.access.csv`, not `ir.model.access.csv` or record rules.
- Constraints: `models.Constraint` and `models.UniqueIndex`, not `_sql_constraints`.
- Views: `<list>`, not `<tree>`; the kanban template is `card`.
- OWL 3: `proxy` and `useProps`, and `this.` in templates.
- Groups: `res.groups.privilege` with `privilege_id`.
- Stored calculated fields can still be written from outside, so `create()` and `write()` must refuse `status` and `state`. Do not use a context key to bypass this; use a private method.

## 8. Completed tasks

Everything up to "Final check" is in commit `adc70c7`. The owner commits the rest. See rule 8.

| Task | Work | Tested |
|---|---|---|
| 1.1 to 1.6 | Repository, roles, vehicles, drivers, Team screen, role tests | Yes |
| 2.1 to 2.5 | Trips, dispatch checks, complete, cancel, warning on the form | Yes, and a race test: 4 people dispatch one van at the same moment, 12 rounds, always exactly one wins |
| 3.1 to 3.3 | Maintenance, fuel and expenses, cost and km per litre | Yes |
| 4.1 to 4.3 | Clickable dashboard for each role, cost report | Yes, every dashboard number equals its list |
| 5.1 to 5.3 | Polish, demo data, README, demo script, judge questions, limitations | Yes, all screens for each role at desktop and phone width |
| Final check | New databases: `routeledger_demo` (with demo data) and `routeledger_empty` (without). The 7-step workflow in a browser | Yes |
| Link module | `routeledger_invoice`: customer invoice from a completed trip. `routeledger` was not changed | Yes: 19 own tests, 81 old tests with it, without `account`, and after uninstall. Race test: 8 rounds of 4 clicks, always one invoice. Browser check as Dispatcher and Finance |
| Home page on install | `routeledger_website`: `post_init_hook` makes `/transport` the home page, as the owner asked on 1 January 2027 | Yes: 14 tests in two new databases. Real install, upgrade and uninstall, opening `/` as a visitor each time |
| Public website | `routeledger_website`: four public pages. The other two modules were not changed | Yes: 12 tests on the default theme and on Linea with two websites. By clicking: edit, hide links, switch the home page and back. Upgrade keeps edits. Uninstall while our page is the home page |

## 9. Current state and known bugs

The core app, `routeledger_invoice` and `routeledger_website` are complete. No known bugs.

Seen on the owner's Windows computer: Odoo sometimes shows "Odoo Session Expired" when pages load very fast (2 of 88 loads on RouteLedger screens, 2 of 87 on Odoo's own screens). It is not caused by this module. Reloading the page fixes it.

The owner copies `routeledger` into their workspace folder and installs it in `odoo_practice` themselves. Do not touch that database. One exception, asked for by the owner on 30 December 2026: the home page of website 1 there was switched to `/transport`. Nothing else was changed. To go back, turn off **Is Homepage** in the page's Properties.

Keep `routeledger_invoice_report` and `routeledger_invoice_removed`: the owner runs the queries of `docs/DATABASE_CHANGES.md` there. `routeledger_alone`, `routeledger_invoice_test` and `routeledger_invoice_ui` are scratch, and so are `routeledger_website_test`, `routeledger_website_linea`, `routeledger_guide` and the four `routeledger_home_...` databases.

`routeledger_ui`, `routeledger_fresh` and `routeledger_shared` are scratch databases. `routeledger_empty` now holds the records of the workflow test, with `@flow.example` users.

## 10. Remaining tasks, in order

None in the core. Stage 6 (extras) needs the owner's approval first.

## 11. Git state

The project is on GitHub, on branch `main`. First commit: `adc70c7`, 30 December 2026. No tags. See rule 8. On 30 December 2026 the owner asked an agent to push `routeledger_invoice` and `routeledger_website` once. Rule 8 still applies to later work. On 1 January 2027 the owner also asked an agent to push the home page change.

## 12. Instructions for Astra

1. Read this file and `docs/`.
2. Do not commit or push. The owner does it. See rule 8.
3. Run the install and upgrade commands above.
4. The core is finished. Do not start an extra without the owner's approval.

## 13. Next action

The owner has installed `routeledger_invoice` and `routeledger_website` on port 8069 and tests them by hand. Fix what they report, then wait for their decision.

## 14. Small choices made while building

- Duplicate check: only letters and digits are compared, in capitals. The number is shown as typed. The hidden key fields are `registration_key` and `license_key`.
- `models/mixin.py` holds the shared protection: a list of protected fields per model, and private methods to write them.
- Each role has its own `res.groups.privilege`. With one shared privilege, Odoo's user form lets a person have only one role.
- A trip's plan is locked after dispatch, not only its vehicle and driver.
- The odometer and load capacity of a vehicle are locked during a trip.
- Every maintenance record counts in the cost, open or closed. A closed record cannot be changed or reopened.
- Dates of maintenance and expenses cannot be in the future.
- Maintenance can be opened for a retired vehicle. It stays Retired.
- An expense cannot be linked to a draft trip.
- The final odometer may equal the start, because the rule says only "not lower".
- Team: the Fleet Manager cannot change their own roles, or anyone who also has other Odoo rights.
- Phone numbers need 7 to 15 digits.
- The currency always comes from the company.
- The RouteLedger menu comes first, so the app opens on its dashboard after login.
- The cost report is a second list of the vehicles, not a new model.
- The Dispatch button is hidden while the form shows a warning. The server checks again in any case.
- Demo data sets the currency to INR (`models/company.py`), but keeps the old currency if Odoo refuses because accounting entries exist. Tested in `routeledger_shared` with accounting, estate, estate_account and gearguard. It also leaves out van GJ-01-AB-1234 and driver Asha, so the workflow can be shown live.
- `routeledger_invoice`: a customer used on a trip cannot be deleted (`ondelete='restrict'`), so the locked plan stays complete.
- `routeledger_invoice`: `invoice_id` is visible only to the Finance Analyst, because the other roles cannot open invoices.
- `routeledger_invoice`: no tax is added by our code. Finance decides on the draft.
- `routeledger_invoice`: the uninstall hook removes the Invoicing right from the role. Odoo would leave it there.
- Icons on Odoo 20 buttons use new names such as `edit_square`. Old `fa-...` names can show a broken symbol.
- In Git Bash, set `MSYS_NO_PATHCONV=1`, or `--test-tags /routeledger` becomes a file path and no test runs.
- `routeledger_website`: the menu names are Transport, Services, About and Get in Touch, so they are not mixed up with an older Home and Contact us.
- `routeledger_website`: installing sets the home page only on the first website, and only if its home page setting is empty. An old home page that is only edited at `/` leaves that setting empty, so it is replaced as the home page, but not deleted. An upgrade never sets it again.
- `routeledger_website`: company details use `t-out`, not `t-field`, so nobody can empty the company's phone number by editing a page.
- `routeledger_website`: Odoo's `s_process_steps` block needs its connector drawings, or typing in the editor shows an error. Always test a page by typing in the editor.
- Odoo 20 holds only a part of the icon font. A missing icon shows as an empty square. Look at every new icon in a browser.
- In Git Bash, `MSYS_NO_PATHCONV=1` also breaks `curl -o /dev/null`. Write to a real file.

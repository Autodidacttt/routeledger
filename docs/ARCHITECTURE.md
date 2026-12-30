# RouteLedger architecture

Status: **confirmed by the owner on 29 December 2026**, including all 14 open decisions (listed in `AGENTS.md`).

## 1. The problem

A transport company tracks its fleet in Excel files and on paper. The same vehicle is booked twice, drivers with expired licences are sent out, and nobody can quickly say what a vehicle costs to run.

RouteLedger puts vehicles, drivers, trips, repairs and costs in one Odoo 20 app, and the server refuses anything that breaks a rule.

## 2. Main design decisions

| # | Decision | Why |
|---|---|---|
| D1 | One module, `routeledger` | The parts depend on each other. One module is simpler to install, test and explain. The code is still split into one file per model |
| D2 | Our own vehicle and trip models, not Odoo's Fleet app | The statement needs its own four statuses and strict rules. Fleet has different stages and many unused fields |
| D3 | Vehicle and driver **status is calculated**, not typed | See section 5. It cannot become wrong or be forgotten |
| D4 | One model for all costs (`routeledger.expense`) | Fuel, toll, repair and other costs share the same fields, so totals are simple |
| D5 | The database also blocks double-booking | Even if two people click Dispatch at the same moment, only one succeeds |
| D6 | The Fleet Manager gets a safe **Team** screen | Odoo's own user-management right lets a person make themselves full administrator. I tested this on Odoo 20 |
| D7 | The dashboard is a small OWL 3 screen; everything else uses standard Odoo views | Standard views already work on phones and support search and export |
| D8 | Dependencies: `base`, `web` and `mail` only | `mail` gives the activity history (chatter). No outside libraries |
| D9 | Invoicing is a second module, `routeledger_invoice` | `routeledger` must install and work without Odoo's Invoicing. See section 13 |
| D10 | The public website is a third module, `routeledger_website`, that depends only on `website` | It cannot read vehicles, drivers, trips or costs. See section 14 |

## 3. Repository and module structure

```
repository/
├── README.md
├── AGENTS.md                 handoff file for Astra
├── CHANGELOG.md              versions, tags, rollback steps
├── docs/                     this file, REQUIREMENTS.md, sketches
├── routeledger_website/      public website pages (section 14)
├── routeledger_invoice/      link module: trip to customer invoice (section 13)
└── routeledger/              the Odoo module
    ├── __init__.py
    ├── __manifest__.py
    ├── models/               vehicle, driver, trip, maintenance, expense, dashboard
    ├── wizard/               complete trip, add team member, set role or password
    ├── security/             groups XML, ir.access.csv
    ├── data/                 trip number sequence
    ├── views/                one file per model, plus menus
    ├── static/src/dashboard/ OWL 3 component: js, xml, scss
    ├── demo/                 users, vehicles, drivers, trips, costs
    └── tests/                one file per area
```

## 4. Models

### Relationships

```mermaid
erDiagram
    VEHICLE ||--o{ TRIP : "used in"
    DRIVER ||--o{ TRIP : drives
    VEHICLE ||--o{ MAINTENANCE : has
    VEHICLE ||--o{ EXPENSE : costs
    TRIP |o--o{ EXPENSE : "may have"
```

### `routeledger.vehicle`

| Field | Type | Rule |
|---|---|---|
| `registration_number` | Char | Required, shown as typed. Must contain a letter or digit |
| `registration_key` | Char, calculated and stored | Unique. Only letters and digits, in capitals, so `gj01ab1234` equals `GJ-01-AB-1234` |
| `model_name` | Char | Required |
| `vehicle_type` | Selection | Pickup, Van, Truck, Trailer |
| `capacity_kg` | Float | Above 0 |
| `odometer` | Float | 0 or more; locked while On Trip; never below the last completed trip |
| `purchase_cost`, `currency_id` | Monetary | 0 or more; seen by Fleet Manager and Finance only |
| `retired` | Boolean | Changed only by the Retire and Reactivate buttons |
| `status` | Selection, calculated and stored | Available, On Trip, In Shop, Retired |
| `fuel_cost`, `maintenance_cost`, `other_cost`, `total_cost` | Monetary, calculated and stored | Fleet Manager and Finance only |
| `distance_km`, `trip_litres`, `km_per_litre` | Float, calculated and stored | Completed trips only |

### `routeledger.driver`

| Field | Type | Rule |
|---|---|---|
| `name`, `phone` | Char | Required |
| `license_number` | Char | Required, shown as typed |
| `license_key` | Char, calculated and stored | Unique, made like `registration_key` |
| `license_category` | Selection | Light (LMV), Heavy (HMV) |
| `license_expiry` | Date | Required |
| `duty_status` | Selection | Available, Off Duty, Suspended; set by the Safety Officer; locked while On Trip |
| `status` | Selection, calculated and stored | Available, On Trip, Off Duty, Suspended |

### `routeledger.trip`

| Field | Type | Rule |
|---|---|---|
| `name` | Char | Automatic number, such as TRIP/00001 |
| `source`, `destination` | Char | Required |
| `vehicle_id`, `driver_id` | Many2one | Required; locked after dispatch |
| `cargo_weight`, `planned_distance` | Float | Above 0 |
| `state` | Selection | Draft, Dispatched, Completed, Cancelled; changed only by buttons |
| `start_odometer` | Float | Copied from the vehicle at dispatch |
| `final_odometer` | Float | Not lower than the start |
| `distance_km` | Float, calculated and stored | Final minus start |
| `fuel_litres` | Float | Above 0; entered at completion |
| `dispatched_at`, `completed_at` | Datetime | Set by the buttons |
| `dispatch_warning` | Char, calculated | Tells the user before they click why the trip is not ready |

### `routeledger.maintenance`

| Field | Type | Rule |
|---|---|---|
| `vehicle_id`, `problem`, `date` | Many2one, Char, Date | Required |
| `cost` | Monetary | 0 or more; must be correct before closing |
| `state` | Selection | Open, Closed; closed by a button |
| `closed_on` | Date | Set when closed |

### `routeledger.expense`

| Field | Type | Rule |
|---|---|---|
| `vehicle_id`, `date` | Many2one, Date | Required |
| `category` | Selection | Fuel, Toll, Repair, Miscellaneous |
| `amount` | Monetary | Above 0 |
| `litres` | Float | Required above 0 for fuel; empty for others |
| `trip_id` | Many2one | Optional; must belong to the same vehicle |
| `from_completion` | Boolean | Marks the fuel entry made by completing a trip. It cannot be deleted and its litres are locked |

## 5. How status works

**Trip**

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Dispatched: Dispatch
    Draft --> Cancelled: Cancel
    Dispatched --> Completed: Complete
    Dispatched --> Cancelled: Cancel
    Completed --> [*]
    Cancelled --> [*]
```

**Vehicle status is worked out in this order:**

1. Retired, if `retired` is ticked
2. On Trip, if it has a dispatched trip
3. In Shop, if it has at least one open maintenance record
4. Available, in every other case

**Driver status:** On Trip if there is a dispatched trip; otherwise the duty status.

In simple words: Odoo looks at the real records and works out the answer. Nobody has to remember to change the status back. This is also why a vehicle with two open repairs stays In Shop when only one is closed.

A user or an outside program cannot write `status` or a trip's `state` directly; the server refuses it.

## 6. How each rule is enforced

| Rule | On the server | In the database |
|---|---|---|
| R1 Unique numbers | A key with only letters and digits is calculated | Unique constraint on the key |
| R2 Only Available | Checked in `action_dispatch` | Partial unique index: one dispatched trip per vehicle and per driver |
| R3 Expired licence | Checked in `action_dispatch`; valid through the expiry date | |
| R4 Cargo | Checked when saving a trip and again at dispatch | |
| R5, R6 Status | Calculated (section 5) | |
| R7 Odometer | Checked at completion | Check constraint: final is not below start |
| R8 Maintenance | Calculated; a vehicle on a trip cannot enter maintenance | |

**Two people at the same moment:** Dispatch, opening maintenance and Retire first lock the vehicle row (dispatch also locks the driver), then check again. The second person gets a clear message.

**Error messages say what to do.** Example: "GJ-01-AB-1234 is On Trip. Choose another vehicle or complete its current trip."

## 7. Access by role

C = create, R = read, U = update, D = delete.

| Data | Fleet Manager | Dispatcher | Safety Officer | Finance Analyst |
|---|---|---|---|---|
| Vehicles | CRUD | R, without cost fields | none | R |
| Drivers | R | R | CRUD | none |
| Trips | R | CRU, D drafts only | none | R |
| Maintenance | CRUD | none | none | R |
| Expenses | R | none | none | CRUD |
| Dashboard | all | vehicles, trips, drivers | drivers | vehicles, trips, costs |
| Cost report | R | none | none | R |
| Team | manage | none | none | none |

- Vehicles, drivers and trips with history cannot be deleted. Retire the vehicle or suspend the driver instead.
- Each role is an Odoo group, and permissions are in `security/ir.access.csv`.
- Cost fields also carry a `groups` limit, so a Dispatcher cannot read them even through the API.
- A person can have more than one role. Odoo's administrator gets all four.
- When a trip is completed, the server creates the fuel entry for the Dispatcher, who has no direct access to expenses.
- The Team screen can only create staff and give the four RouteLedger roles. It cannot change an administrator.

## 8. Screens

| Menu | Screens |
|---|---|
| Dashboard | Number cards, utilisation, cost per vehicle |
| Trips | List, cards by status, form |
| Fleet | Vehicles (list, cards, form), Maintenance (list, form) |
| Drivers | List, cards, form |
| Costs | Fuel and expenses (list, form) |
| Reports | Cost and km per litre per vehicle |
| Team | Staff and their roles |

Login uses Odoo's own login page. Each user sees only the menus for their role.

**Dashboard**

Number cards for vehicles, trips and drivers, then fleet utilisation, then running cost.

**Trip form, seen by a Dispatcher**

Buttons and status at the top, a warning if the trip is not ready, then the route, vehicle, driver and cargo.

**Vehicle list**

One row per vehicle with a coloured status badge. On a phone, one card per vehicle.

The original sketch images were not supplied with the project. The finished screens follow Odoo's own style.

## 9. Calculations

- Fleet utilisation = vehicles On Trip ÷ vehicles not Retired × 100. It shows 0% when there are no vehicles.
- Operating cost = fuel + maintenance + other expenses. Purchase cost is not included.
- km per litre = odometer distance of completed trips ÷ litres entered at completion. It is blank when there is no completed trip.

## 10. Build plan

Each task ends with its test, a commit and a push. I pause for approval after every stage.

### Stage 1: vehicles, drivers and roles

| Task | Work | Test |
|---|---|---|
| 1.1 | Repository, empty module, AGENTS.md, README, CHANGELOG | Installs in an empty database |
| 1.2 | Four roles and the first access file | Each role has only its own menus |
| 1.3 | Vehicle model and screens | Duplicate number in different letter case, zero capacity, direct status change are refused |
| 1.4 | Driver model and screens | Duplicate licence and missing expiry are refused |
| 1.5 | Team screen | Manager adds a dispatcher; cannot create or change an administrator |
| 1.6 | Role tests | Every forbidden action raises an access error |

### Stage 2: trips, checks and automatic status

| Task | Work | Test |
|---|---|---|
| 2.1 | Trip model, number and screens | Invalid cargo and distance are refused |
| 2.2 | Dispatch with all checks and locks | One test per rule R2 to R5, plus double-booking directly in the database |
| 2.3 | Complete trip window | Lower odometer and zero litres are refused; both become Available |
| 2.4 | Cancel | From Draft and Dispatched; a completed trip cannot be cancelled |
| 2.5 | Warning on the trip form | Shows the correct reason for each problem |

### Stage 3: maintenance and costs

| Task | Work | Test |
|---|---|---|
| 3.1 | Maintenance | Two open repairs; on-trip vehicle refused; retired stays Retired |
| 3.2 | Expenses and the automatic fuel entry | Fuel without litres, wrong trip and deleting the automatic entry are refused |
| 3.3 | Cost and km per litre on the vehicle | Totals compared with hand-calculated numbers |

### Stage 4: dashboard and report

| Task | Work | Test |
|---|---|---|
| 4.1 | Dashboard numbers on the server | Correct for each role; no numbers a role may not see |
| 4.2 | OWL 3 dashboard screen | Each card opens a list with the same count |
| 4.3 | Cost report | Acceptance workflow A1 from start to end |

### Stage 5: polish

| Task | Work | Test |
|---|---|---|
| 5.1 | Badges, empty screens, card views, phone widths | Screens checked for each role at desktop and phone width |
| 5.2 | Demo data with one user per role | Installs with and without demo data |
| 5.3 | README, demo script, judge questions, limitations | Followed step by step on a new database |

### Stage 6: extras

In this order, each with your approval: search and filters, charts, CSV export, licence reminders, revenue and return on investment, PDF, dark mode.

## 11. Assumptions and risks

| Item | Plan |
|---|---|
| A draft can use a vehicle that is busy now | Allowed for planning. The check happens at dispatch |
| Repair costs could be entered twice | Workshop repairs go in Maintenance. The Repair expense is for small roadside repairs. The screen says so |
| Fuel could be entered twice | Completion makes the fuel entry. Finance may correct its cost, and adds only fuel bought outside it |
| Licence category and vehicle type are not compared | The statement does not ask for it |
| One company and one currency | Multi-company is a known limitation |
| The Odoo 20 docs still show the older OWL style in places | I follow the Odoo 20 source, where `useProps` and `proxy` replace the older `useState` pattern |

## 12. Checked against Odoo 20

Official docs: security (`ir.access`), client actions, ORM changelog, server framework 101.
Source 20.0: `models.Constraint`, `models.UniqueIndex`, `lock_for_update`, `res.groups.privilege`, OWL 3 imports, and access tests with `new_test_user`.
Tested on Odoo 20: a user with the Access Rights group can give themselves the Settings group and reset the administrator's password.

## 13. Link module: routeledger_invoice

It connects our trips with Odoo's built-in Invoicing. It depends on `routeledger` and `account`. Neither of them knows about it, so it can be removed.

| Part | How |
|---|---|
| Fields | `_inherit = 'routeledger.trip'` adds `customer_id`, `trip_price` and `invoice_id` to the same table |
| Locks | `write()` refuses customer and price after dispatch, then calls `super()`. `invoice_id` joins the protected fields of `routeledger` |
| Form | View inheritance adds the group and the two buttons. The original form is not copied |
| Rights | The Finance Analyst role also gets `account.group_account_invoice`. An uninstall hook takes it back |

**Create Invoice, step by step**

1. Check that the user is a Finance Analyst.
2. Lock the trip row. If two people click at the same moment, only one continues.
3. Check: completed, has a customer, price above 0, no active invoice.
4. Create the draft invoice with the user's own Invoicing rights.
5. Save `invoice_id` on the trip. Only this step uses `sudo()`, because Finance can only read trips.
6. Open the invoice.

`_invoice_problem()` holds the checks of step 3 in one place. The button uses it to hide, and the server uses it to refuse.

| Data | Fleet Manager | Dispatcher | Safety Officer | Finance Analyst |
|---|---|---|---|---|
| Customer and price of a trip | R | RU, drafts only | none | R |
| Invoice of a trip | none | none | none | create and open |

Database details: [DATABASE_CHANGES.md](DATABASE_CHANGES.md).

## 14. Public website: routeledger_website

| Part | How |
|---|---|
| Pages | Four `website.page` records, each with its own template. They belong to no single website, so every website in the database gets them |
| Text | Normal blocks inside `oe_structure`, so the website editor can change them. The editor saves a copy, and an upgrade changes only the original |
| Company details | Two shared templates, `company_details` and `page_footer`, read `res_company`, the company of the website. They cannot be changed in the editor, only in Settings |
| Footer | Odoo's standard footer holds example text and an example phone number. It is hidden on our four pages only, and they show their own |
| Menu links | Added after the existing links. Page and menu records are `noupdate`, so an upgrade does not change them |
| Pictures | Three SVG drawings made for this project |
| Uninstall | A hook sets the home page back to the default if it is one of our pages |

The module has no models, no access rules and no controllers. It never reads RouteLedger data.

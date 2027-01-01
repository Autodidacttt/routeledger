# RouteLedger requirements checklist

Source: the RouteLedger problem statement (29 December 2026) and the requirements brief, sections 13 to 15.
A box is ticked only after the test named beside it has passed.

Last updated: Stages 1 to 5 are built. All 81 tests pass, and A1 also passed in a real browser with the correct user for each step.

## Core features

| ID | Requirement | Task | Built | Tested |
|---|---|---|---|---|
| F1 | Email and password login; each role sees and does only what it is allowed to | 1.2, 1.6 | [x] | [x] |
| F2 | Vehicles: registration number, model, type, load capacity, odometer, purchase cost, status | 1.3 | [x] | [x] |
| F3 | Drivers: name, phone, licence number, licence category, expiry date, status | 1.4 | [x] | [x] |
| F4 | Trips: source, destination, vehicle, driver, cargo weight, planned distance | 2.1 | [x] | [x] |
| F5 | Trip status: Draft, Dispatched, Completed, Cancelled | 2.2, 2.3, 2.4 | [x] | [x] |
| F6 | Completion records the final odometer and the fuel used | 2.3 | [x] | [x] |
| F7 | Invalid trips are refused with a clear message | 2.2 | [x] | [x] |
| F8 | Vehicle and driver status change with the trip | 2.2, 2.3, 2.4 | [x] | [x] |
| F9 | Maintenance: vehicle, problem, date, cost | 3.1 | [x] | [x] |
| F10 | Fuel entries (litres, cost, date) and toll, repair and miscellaneous costs, optionally linked to a trip | 3.2 | [x] | [x] |
| F11 | Dashboard: vehicles available, on trip, in workshop; draft and dispatched trips; drivers on duty; fleet utilisation | 4.1, 4.2 | [x] | [x] |
| F12 | Report: total cost and km per litre per vehicle | 3.3, 4.3 | [x] | [x] |
| F13 | The Fleet Manager manages users | 1.5 | [x] | [x] |

## Business rules

| ID | Rule | Task | Built | Tested |
|---|---|---|---|---|
| R1 | Registration numbers and licence numbers are unique | 1.3, 1.4 | [x] | [x] |
| R2 | Only Available vehicles and drivers can be dispatched | 2.2 | [x] | [x] |
| R3 | A driver with an expired licence cannot be dispatched | 2.2 | [x] | [x] |
| R4 | Cargo weight cannot exceed the vehicle's load capacity | 2.2 | [x] | [x] |
| R5 | Dispatch sets the vehicle and driver to On Trip | 2.2 | [x] | [x] |
| R6 | Completing, or cancelling a dispatched trip, sets both back to Available | 2.3, 2.4 | [x] | [x] |
| R7 | The final odometer cannot be lower than the starting one | 2.3 | [x] | [x] |
| R8 | Opening maintenance sets In Shop; closing it sets Available, unless retired | 3.1 | [x] | [x] |

## Quality

| ID | Requirement | Task | Built | Tested |
|---|---|---|---|---|
| Q1 | Status cannot be changed directly, only by the correct action | 1.3, 2.2 | [x] | [x] |
| Q2 | Two people cannot book the same vehicle or driver at the same moment | 2.2 | [x] | [x] |
| Q3 | All input is validated on the server | every stage | [x] | [x] |
| Q4 | Every dashboard number opens the matching records | 4.2 | [x] | [x] |
| Q5 | Coloured status badges, valid buttons only, helpful empty screens | 5.1 | [x] | [x] |
| Q6 | Screens work for each role on desktop and phone widths | every stage | [x] | [x] |
| Q7 | Clean install and upgrade in an empty database | every stage | [x] | [x] |
| Q8 | Demo data with one user per role | 5.2 | [x] | [x] |

## Acceptance workflow (test A1)

1. [x] The Fleet Manager adds van GJ-01-AB-1234 with a 500 kg capacity.
2. [x] The Safety Officer adds driver Asha with a valid licence.
3. [x] The Dispatcher creates a trip with 450 kg of cargo. It is Draft.
4. [x] The Dispatcher dispatches it. The van and driver become On Trip.
5. [x] Dispatching a second trip with the same van is refused.
6. [x] The Dispatcher completes the trip with odometer and fuel. Both become Available.
7. [x] The Finance Analyst adds a toll, and the reports update.

## Link module: routeledger_invoice

Requested by the owner on 30 December 2026. 19 tests of its own.

| ID | Requirement | Built | Tested |
|---|---|---|---|
| L1 | `routeledger` still installs and works without `account` | [x] | [x] |
| L2 | The Dispatcher fills in customer and price on a draft. Both are locked after dispatch | [x] | [x] |
| L3 | Only the Finance Analyst can create an invoice, checked on the server | [x] | [x] |
| L4 | Refused when the trip is not completed, has no customer, has no price or has an active invoice | [x] | [x] |
| L5 | Two clicks at the same moment make one invoice (8 rounds of 4 clicks) | [x] | [x] |
| L6 | A new invoice is possible after the old one is cancelled or deleted | [x] | [x] |
| L7 | `invoice_id` cannot be written by hand or from outside | [x] | [x] |
| L8 | Screens checked in a browser as Dispatcher and as Finance Analyst | [x] | [x] |
| L9 | Uninstall removes the columns and the extra right, and keeps trips and invoices | [x] | [x] |

## Public website: routeledger_website

Requested by the owner on 30 December 2026. 14 tests of its own.

| ID | Requirement | Built | Tested |
|---|---|---|---|
| W1 | Four public pages open without login, each with its own title and description | [x] | [x] |
| W2 | Company details come from Settings, change everywhere at once, and hide when empty | [x] | [x] |
| W3 | No private RouteLedger data on the pages, tested with the demo data installed | [x] | [x] |
| W4 | Installing makes `/transport` the home page of the first website, unless another one was already chosen in the settings. It changes no existing page or menu (changed by the owner on 1 January 2027) | [x] | [x] |
| W5 | Text changed in the website editor survives an upgrade | [x] | [x] |
| W6 | `/transport` can become the home page, and the old one can come back | [x] | [x] |
| W7 | Uninstall is safe while our page is the home page | [x] | [x] |
| W8 | Phone, tablet and desktop width checked, with the default theme and with Linea | [x] | [x] |

## Extras (only after every core box is ticked)

| ID | Extra | Built | Tested |
|---|---|---|---|
| X1 | Search and filters | [ ] | [ ] |
| X2 | Charts | [ ] | [ ] |
| X3 | CSV export | [ ] | [ ] |
| X4 | Licence expiry reminders | [ ] | [ ] |
| X5 | Revenue and return on investment | [ ] | [ ] |
| X6 | PDF export | [ ] | [ ] |
| X7 | Dark mode | [ ] | [ ] |

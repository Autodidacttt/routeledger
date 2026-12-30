# RouteLedger

A transport operations app for Odoo 20. It replaces spreadsheets and paper with one place to manage vehicles, drivers, trips, repairs and costs, and it refuses trips that break the rules.

**Status:** all core features are built and tested. Extras, such as charts and PDF export, are not started.

## What it does

- **Dashboard:** live counts and fleet utilisation. Click any number to open its records.
- **Trips:** Draft, Dispatched, Completed or Cancelled. A trip is refused if the vehicle or driver is not free, the licence has expired or the cargo is too heavy.
- **Automatic status:** vehicles and drivers change status with the trip. Nobody types a status.
- **Maintenance:** a vehicle in the workshop cannot be dispatched.
- **Costs and report:** fuel, tolls, repairs and other costs, with total cost and km per litre for each vehicle.
- **Team:** the Fleet Manager adds people and gives them roles, without getting Odoo's administrator rights.

## Who can do what

| | Fleet Manager | Dispatcher | Safety Officer | Finance Analyst |
|---|---|---|---|---|
| Vehicles | Manage | View, without costs | – | View |
| Drivers | View | View | Manage | – |
| Trips | View | Manage | – | View |
| Maintenance | Manage | – | – | View |
| Fuel and expenses | View | – | – | Manage |
| Cost report | View | – | – | View |
| Team | Manage | – | – | – |

## Requirements

- Odoo 20.0
- A PostgreSQL version supported by Odoo 20
- No extra Python libraries. The module uses only Odoo's `base`, `web` and `mail`.

## Install

1. Get this repository.
2. Add the repository folder to `addons_path` in your Odoo configuration file. Use the folder that **contains** `routeledger`, not `routeledger` itself.
3. Restart Odoo.
4. Turn on developer mode, open **Apps**, click **Update Apps List**, search for RouteLedger and click **Activate**.

### First steps in a new database without demo data

1. Log in as the Odoo administrator. The administrator has all four roles.
2. Set the company currency, for example INR. A new Odoo database uses US dollars.
3. Open **RouteLedger → Team** and add your people.

### Try it with demo data

This makes a new database with example records and one user for each role. Replace the values in `<...>`.

```
python odoo-bin -c <odoo.conf> --addons-path=<odoo addons>,<this repository> -d routeledger_demo -i routeledger --with-demo --http-port 8070
```

| Role | Email |
|---|---|
| Fleet Manager | `manager@routeledger.example` |
| Dispatcher | `dispatcher@routeledger.example` |
| Safety Officer | `safety@routeledger.example` |
| Finance Analyst | `finance@routeledger.example` |

The password for all four is `routeledger-demo`. Never install demo data in a real company database.

## Test

```
python odoo-bin -c <odoo.conf> --addons-path=<odoo addons>,<this repository> -d routeledger_test -i routeledger --test-enable --test-tags /routeledger --stop-after-init --http-port 8070
```

Use `-u routeledger` to upgrade and test again. A good run ends with `0 failed, 0 error(s)`.

## Documents

- [Architecture](docs/ARCHITECTURE.md): the design
- [Requirements](docs/REQUIREMENTS.md): the checklist
- [Demo script](docs/DEMO_SCRIPT.md): a 4 minute walk through the app
- [Judge questions](docs/JUDGE_QUESTIONS.md): likely questions with answers
- [Known limitations](docs/LIMITATIONS.md)
- [Changelog](CHANGELOG.md): versions and rollback steps
- [AGENTS.md](AGENTS.md): instructions for AI coding agents

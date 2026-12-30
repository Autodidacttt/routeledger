# What routeledger_invoice changes in the database

These are real results from 30 December 2026, on Odoo 20.0 and PostgreSQL 18.

| Database | What it holds |
|---|---|
| `routeledger_invoice_report` | The link module is installed, with one completed trip and its invoice. **Run the queries here** |
| `routeledger_invoice_removed` | A copy of it, where the link module was uninstalled |

**How the test was done**

1. Install `routeledger` and `account`. Set the currency to INR and load Odoo's generic chart of accounts. Record "before".
2. Install `routeledger_invoice`. Record "after".
3. Complete one trip and create its invoice, each step as the correct role. Record the data.
4. Copy the database, uninstall the module in the copy, and record again.

## Short answer

| | Before | After | After uninstall |
|---|---|---|---|
| Columns in `routeledger_trip` | 19 | 22 | 19 |
| Foreign keys in `routeledger_trip` | 4 | 6 | 4 |
| Check rules in `routeledger_trip` | 4 | 5 | 4 |
| Indexes on `routeledger_trip` | 6 | 8 | 6 |
| Tables in the whole database | 518 | **518** | 518 |

The module makes **no new table**. It uses `_inherit = 'routeledger.trip'` without a new `_name`, so Odoo adds columns to the table that already exists.

## 1. New columns in routeledger_trip

| pos | column_name | data_type | is_nullable |
|---|---|---|---|
| 20 | customer_id | integer | YES |
| 21 | invoice_id | integer | YES |
| 22 | trip_price | numeric | YES |

Only three fields became columns. `currency_id`, `invoice_state` and `can_create_invoice` are worked out when needed, so they are not stored.

All three can be empty (`is_nullable = YES`). That is why trips made before the install keep working.

**New foreign keys and check rule**

| conname | contype | definition |
|---|---|---|
| routeledger_trip_trip_price_not_negative | c | CHECK ((trip_price >= (0)::numeric)) |
| routeledger_trip_customer_id_fkey | f | FOREIGN KEY (customer_id) REFERENCES res_partner(id) ON DELETE RESTRICT |
| routeledger_trip_invoice_id_fkey | f | FOREIGN KEY (invoice_id) REFERENCES account_move(id) ON DELETE SET NULL |

- `f` is a foreign key: the number must exist in the other table. `c` is a check rule.
- `customer_id`: **RESTRICT**. A customer used on a trip cannot be deleted.
- `invoice_id`: **SET NULL**. If the invoice is deleted, this becomes empty and the trip stays.

**New indexes.** They make searching by customer or invoice faster.

| indexname | indexdef |
|---|---|
| routeledger_trip__customer_id_index | CREATE INDEX routeledger_trip__customer_id_index ON public.routeledger_trip USING btree (customer_id) WHERE (customer_id IS NOT NULL) |
| routeledger_trip__invoice_id_index | CREATE INDEX routeledger_trip__invoice_id_index ON public.routeledger_trip USING btree (invoice_id) WHERE (invoice_id IS NOT NULL) |

## 2. Proof that no new table was made

The list of all table names was saved before and after. The two lists are identical: 518 tables. The RouteLedger tables, before and after:

| table_name |
|---|
| routeledger_driver |
| routeledger_expense |
| routeledger_maintenance |
| routeledger_team_add |
| routeledger_team_password |
| routeledger_team_roles |
| routeledger_trip |
| routeledger_trip_complete |
| routeledger_vehicle |

## 3. New rows in Odoo's own tables

Odoo keeps a description of every module, field and screen in tables that start with `ir_`.

**`ir_module_module`: the list of modules.** The row was already there. Its state changed from `uninstalled` to `installed`.

| name | state | latest_version |
|---|---|---|
| account | installed | 20.0.1.6 |
| routeledger | installed | 20.0.1.0.0 |
| routeledger_invoice | installed | 20.0.1.0.0 |

**`ir_model_fields`: the list of fields.** Six fields are new: `customer_id`, `currency_id`, `trip_price`, `invoice_id`, `invoice_state` and `can_create_invoice`. The rows `id` and `display_name` are old. Every model has them, and Odoo notes that our module uses them too.

| name | ttype | relation | store | on_delete |
|---|---|---|---|---|
| can_create_invoice | boolean |  | False |  |
| currency_id | many2one | res.currency | False |  |
| customer_id | many2one | res.partner | True | restrict |
| display_name | char |  | False |  |
| id | integer |  | True |  |
| invoice_id | many2one | account.move | True | set null |
| invoice_state | selection |  | False |  |
| trip_price | monetary |  | True |  |

**`ir_ui_view`: the screens.** One new row. `extension` means it adds to a parent screen. The original form is not changed.

| id | name | model | mode | inherit_id | parent_view |
|---|---|---|---|---|---|
| 620 | routeledger.trip.form | routeledger.trip | primary |  |  |
| 1505 | routeledger.trip.form.invoice | routeledger.trip | extension | 620 | routeledger.trip.form |

**`ir_model_data`: the list of who owns what.** 11 new rows. Odoo reads this list at uninstall, to know what to remove.

| module | name | model | res_id |
|---|---|---|---|
| routeledger_invoice | model_routeledger_trip | ir.model | 1104 |
| routeledger_invoice | constraint_routeledger_trip_trip_price_not_negative | ir.model.constraint | 2002 |
| routeledger_invoice | field_routeledger_trip__can_create_invoice | ir.model.fields | 9455 |
| routeledger_invoice | field_routeledger_trip__currency_id | ir.model.fields | 9451 |
| routeledger_invoice | field_routeledger_trip__customer_id | ir.model.fields | 9450 |
| routeledger_invoice | field_routeledger_trip__display_name | ir.model.fields | 4259 |
| routeledger_invoice | field_routeledger_trip__id | ir.model.fields | 4258 |
| routeledger_invoice | field_routeledger_trip__invoice_id | ir.model.fields | 9453 |
| routeledger_invoice | field_routeledger_trip__invoice_state | ir.model.fields | 9454 |
| routeledger_invoice | field_routeledger_trip__trip_price | ir.model.fields | 9452 |
| routeledger_invoice | trip_view_form | ir.ui.view | 1505 |

**`res_groups_implied_rel`: rights that come with a role.** One new row: the Finance Analyst also gets Invoicing.

| role | also_gets |
|---|---|
| Finance Analyst | Invoicing |
| Finance Analyst | Is regular user |
| Finance Analyst | Role / User |

## 4. One trip and its invoice

**The trip.** `invoice_id` is the link to the invoice.

| id | name | state | customer | trip_price | invoice_id |
|---|---|---|---|---|---|
| 1 | TRIP/00001 | completed | Surat Textiles | 8000.0 | 1 |

**`account_move`: one new row, the invoice itself.** The name is empty because Odoo gives the number when the draft is confirmed.

| id | name | move_type | state | invoice_origin | currency | amount_untaxed | amount_tax | amount_total |
|---|---|---|---|---|---|---|---|---|
| 1 |  | out_invoice | draft | TRIP/00001 | INR | 8000.0 | 0.0 | 8000.0 |

**`account_move_line`: two new rows.**

| id | display_type | name | account | quantity | price_unit | debit | credit |
|---|---|---|---|---|---|---|---|
| 1 | product | Transport: Ahmedabad to Surat (TRIP/00001) | Product Sales | 1.0 | 8000.0 | 0.0 | 8000.0 |
| 2 | payment_term |  | Accounts Receivable | 0.0 | 0.0 | 8000.0 | 0.0 |

- `product` is the line we made. The company earned 8000, so it is a **credit** on the income account.
- `payment_term` was made by Odoo. The customer owes 8000, so it is a **debit** on Accounts Receivable.
- We wrote one line. Odoo added the second, because in accounting debit and credit must always be equal:

| move_id | debit | credit | difference |
|---|---|---|---|
| 1 | 8000.0 | 8000.0 | 0.0 |

There is no tax line. Odoo did not add its default 15% tax, because our line has no product and the income account has no tax. Finance adds tax on the draft when it is needed. Odoo then adds a tax line here.

A draft does not count in the accounts yet. It counts after Finance clicks **Confirm**.

## 5. What happens at uninstall

Tested in the copy, `routeledger_invoice_removed`:

- The columns `customer_id`, `trip_price` and `invoice_id` are **deleted, with their data**. Installing again gives empty columns. Make a backup first if you need the values.
- Their foreign keys, indexes and check rule are gone.
- The rows in `ir_model_fields`, `ir_ui_view` and `ir_model_data` are gone. The module's state is `uninstalled`.
- The Invoicing right is taken back from the Finance Analyst. Odoo does not do this by itself, so our `uninstall_hook` does it.
- The trip stays, and **the invoice stays**, because it belongs to Odoo's `account` module:

| id | name | state |
|---|---|---|
| 1 | TRIP/00001 | completed |

| id | state | invoice_origin | amount_total |
|---|---|---|---|
| 1 | draft | TRIP/00001 | 8000.0 |

All 81 `routeledger` tests also passed in the copy after the uninstall.

## 6. All queries

They only read. In pgAdmin, open `routeledger_invoice_report`, then **Tools → Query Tool**, and run one at a time. Run Q1 to Q11 in `routeledger_invoice_removed` too, and compare.

**Q1: modules**

```sql
SELECT name, state, latest_version
FROM ir_module_module
WHERE name IN ('routeledger', 'account', 'routeledger_invoice')
ORDER BY name;
```

**Q2: trip columns**

```sql
SELECT ordinal_position AS pos, column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_schema = 'public' AND table_name = 'routeledger_trip'
ORDER BY ordinal_position;
```

**Q3: trip constraints**

```sql
SELECT conname, contype, pg_get_constraintdef(oid) AS definition
FROM pg_constraint
WHERE conrelid = 'routeledger_trip'::regclass AND contype IN ('f', 'c')
ORDER BY contype, conname;
```

**Q4: trip indexes**

```sql
SELECT indexname, indexdef
FROM pg_indexes
WHERE tablename = 'routeledger_trip'
ORDER BY indexname;
```

**Q5: routeledger tables**

```sql
SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public' AND table_type = 'BASE TABLE' AND table_name LIKE 'routeledger%'
ORDER BY table_name;
```

**Q6: number of tables**

```sql
SELECT COUNT(*) AS all_tables
FROM information_schema.tables
WHERE table_schema = 'public' AND table_type = 'BASE TABLE';
```

**Q7: fields**

```sql
SELECT f.name, f.ttype, f.relation, f.store, f.on_delete
FROM ir_model_fields f
JOIN ir_model_data d ON d.model = 'ir.model.fields' AND d.res_id = f.id
WHERE d.module = 'routeledger_invoice'
ORDER BY f.name;
```

**Q8: views**

```sql
SELECT v.id, v.name, v.model, v.mode, v.inherit_id, parent.name AS parent_view
FROM ir_ui_view v
LEFT JOIN ir_ui_view parent ON parent.id = v.inherit_id
WHERE v.model = 'routeledger.trip' AND v.type = 'form'
ORDER BY v.id;
```

**Q9: external ids**

```sql
SELECT module, name, model, res_id
FROM ir_model_data
WHERE module = 'routeledger_invoice'
ORDER BY model, name;
```

**Q10: role**

```sql
SELECT g.name->>'en_US' AS role, i.name->>'en_US' AS also_gets
FROM res_groups_implied_rel r
JOIN res_groups g ON g.id = r.gid
JOIN res_groups i ON i.id = r.hid
JOIN ir_model_data d ON d.model = 'res.groups' AND d.res_id = g.id
WHERE d.module = 'routeledger' AND d.name = 'group_finance_analyst'
ORDER BY also_gets;
```

**Q11: row counts**

```sql
SELECT (SELECT COUNT(*) FROM routeledger_trip) AS trips,
       (SELECT COUNT(*) FROM account_move) AS moves,
       (SELECT COUNT(*) FROM account_move_line) AS move_lines;
```

**Q12: trip and its invoice**

```sql
SELECT t.id, t.name, t.state, p.name AS customer, t.trip_price, t.invoice_id
FROM routeledger_trip t
LEFT JOIN res_partner p ON p.id = t.customer_id
ORDER BY t.id;
```

**Q13: account_move**

```sql
SELECT m.id, m.name, m.move_type, m.state, m.invoice_origin, c.name AS currency,
       m.amount_untaxed, m.amount_tax, m.amount_total
FROM account_move m
JOIN res_currency c ON c.id = m.currency_id
WHERE m.id IN (SELECT invoice_id FROM routeledger_trip);
```

**Q14: account_move_line**

```sql
SELECT l.id, l.display_type, l.name, a.name->>'en_US' AS account,
       l.quantity, l.price_unit, l.debit, l.credit
FROM account_move_line l
LEFT JOIN account_account a ON a.id = l.account_id
WHERE l.move_id IN (SELECT invoice_id FROM routeledger_trip)
ORDER BY l.id;
```

**Q15: debit equals credit**

```sql
SELECT move_id, SUM(debit) AS debit, SUM(credit) AS credit, SUM(debit) - SUM(credit) AS difference
FROM account_move_line
WHERE move_id IN (SELECT invoice_id FROM routeledger_trip)
GROUP BY move_id;
```

**Q16: names of all tables** (used to compare the two lists)

```sql
SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public'
ORDER BY table_name;
```

**Q17: the trip and invoice after uninstall** (run in `routeledger_invoice_removed`)

```sql
SELECT id, name, state FROM routeledger_trip;
```

```sql
SELECT id, state, invoice_origin, amount_total FROM account_move;
```

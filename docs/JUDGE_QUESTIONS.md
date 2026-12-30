# Likely judge questions

Short answers in simple words. The file to show is in brackets.

**1. How do you stop two people from booking the same van at the same moment?**
There are two guards. Dispatch first locks the vehicle, the driver and the trip, then checks the status again. The database also has a rule: only one dispatched trip per vehicle and per driver. So even if the Python code had a mistake, the database would refuse the second trip. We tested four people clicking at the same moment. One always won. (`models/trip.py`)

**2. Why is the vehicle status calculated and not typed?**
Because people forget. Odoo works it out from the real records: retired, then on a dispatched trip, then open repairs, else Available. If a van has two open repairs and one is closed, it correctly stays In Shop. (`models/vehicle.py`, `_compute_status`)

**3. Can someone change the status through the API?**
No. `create()` and `write()` refuse protected fields such as `status` and `state`. Only our private methods can write them, and private methods cannot be called from outside. (`models/mixin.py`)

**4. Why did you not use Odoo's Fleet app?**
Our statement needs four exact statuses and strict trip rules. Fleet has different stages and many fields we do not need. We still use Odoo's login, users, groups, activity history and standard views.

**5. How does the access by role work?**
Each role is an Odoo group. `security/ir.access.csv` says what each group may create, read, update or delete. Cost fields also have a group limit, so a Dispatcher cannot read them, even through the API.

**6. Why did you build a Team screen? Odoo already manages users.**
Odoo's user-management right is too strong: a person who has it can make themselves full administrator. Our Team screen can give only the four RouteLedger roles, and it cannot touch an administrator. (`models/team_member.py`)

**7. How do you find duplicate numbers?**
We compare only letters and digits, in capitals. `GJ-01-AB-1234` and `gj01ab1234` are the same, but we show the number as it was typed. A unique rule in the database blocks the second one.

**8. How do you calculate km per litre?**
The distance of completed trips divided by the litres entered when they were completed. Distance is the final odometer minus the starting one. Fuel bought outside a trip counts as a cost, but not here.

**9. What happens if a licence expires today?**
It is still valid today. From tomorrow the driver cannot be dispatched.

**10. What if a dispatched trip is cancelled?**
The van and driver become Available again. The trip stays in the history as Cancelled.

**11. Why is there one table for all expenses?**
Fuel, toll, repair and other costs share the same fields. One table makes the totals simple. The database checks that fuel has litres and that the others do not.

**12. How did you test it?**
With automated tests for every business rule, wrong input and wrong role. One test runs the whole workflow from the problem statement, each step as the correct user. We also checked the screens for each role at desktop and phone width.

**13. What is new in Odoo 20 here?**
`ir.access` replaces the old access file and record rules. Constraints are `models.Constraint` and `models.UniqueIndex`. The dashboard uses OWL 3.

**14. What would you build next?**
Search filters, charts, licence expiry reminders, and revenue with return on investment.

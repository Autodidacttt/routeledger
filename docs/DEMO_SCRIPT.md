# Demo script (about 4 minutes)

Use a database with demo data. Open one private browser window for each role, so you do not have to log in and out. The logins are in the [README](../README.md).

| Time | User | Do | Say |
|---|---|---|---|
| 0:00 | – | Show the login page | "A transport company tracks its fleet in Excel. Vans are booked twice, and drivers with expired licences are sent out. RouteLedger stops both." |
| 0:20 | Fleet Manager | Show the dashboard. Click **In Shop**, then go back | "These are live numbers. Every number opens the records behind it." |
| 0:45 | Fleet Manager | **Fleet → Vehicles → New**: `GJ-01-AB-1234`, Tata Ace, Van, 500 kg, odometer 10000. Save | "The Fleet Manager adds a van." |
| 1:05 | Fleet Manager | **New** again with `gj01ab1234` and any other values. Save, then close the message and discard | "Same number, typed differently. The database refuses it." |
| 1:20 | Safety Officer | **Drivers → New**: Asha, a phone number, a licence number, Light, an expiry date next year. Save | "Only the Safety Officer manages drivers." |
| 1:40 | Dispatcher | **Trips**: open Ahmedabad to Anand | "The driver's licence has expired. The app says why, and there is no Dispatch button." |
| 1:55 | Dispatcher | **Trips → New**: Ahmedabad to Surat, 260 km, the new van, Asha, 600 kg. Save | "600 kg in a 500 kg van is refused." |
| 2:10 | Dispatcher | Change the cargo to 450 kg. Save. Click **Dispatch** | "The van and driver are now On Trip. Nobody typed that." |
| 2:30 | Dispatcher | **New** trip with the same van and driver Ravi Kumar, 100 kg. Save | "The van is busy, so this trip cannot go." |
| 2:45 | Dispatcher | Back to the first trip. **Complete Trip**: final odometer 10260, fuel 20 litres, cost 1900 | "Both are free again, and the fuel cost was saved by itself." |
| 3:10 | Finance Analyst | **Costs → New**: Toll, the van, the trip, 150. Save | "Finance adds a toll." |
| 3:25 | Finance Analyst | **Reports** | "The van cost 2,050 and drove 13 km per litre." |
| 3:40 | Dispatcher | Show that there is no Costs or Reports menu | "Each role sees only its own work, and the server checks it, not only the menu." |
| 3:50 | – | Show the dashboard again | "One place, live numbers, and rules that cannot be skipped." |

If something goes wrong, open a finished demo trip, such as `TRIP/00001`, and continue from there.

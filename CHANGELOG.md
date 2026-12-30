# Changelog

Newest version first. Each approved stage gets a Git tag.

## 20.0.1.0.0: Stages 1 to 5, the complete core app (not committed yet)

- Task 1.1: documents and an empty module that installs.
- Task 1.2: the four roles.
- Task 1.3: vehicles, with access by role, Retire and Reactivate.
- Tasks 1.4 to 1.6: drivers, the Team screen and role tests. Duplicate numbers are found by letters and digits only.
- Stage 2: trips, dispatch checks, complete, cancel, automatic status and double-booking protection.
- Stage 3: maintenance, fuel and expenses, running cost and km per litre.
- Stage 4: clickable dashboard and cost report.
- Stage 5: card views, app icon, demo data and documents.
- Fix: the demo data failed to install in a database with accounting entries, because it changed the company currency. It now keeps the old currency there.

## Tags

| Tag | Stage | Date |
|---|---|---|
| none yet | | |

## How to go back to an earlier version

History is never deleted and never force-pushed.

1. Save or commit your current work. Check with `git status`.
2. See the saved versions: `git tag` and `git log --oneline`.
3. Look at an old version without changing anything: `git switch --detach <tag>`. Return with `git switch main`.
4. Undo one bad commit safely: `git revert <commit>`. This adds a new commit that reverses the old one.
5. Restart Odoo and upgrade the module: `-u routeledger`.

Going back in Git does not change the database. If a version changed the tables, test the older code in a new database.

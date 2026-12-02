# Expense Ledger

Maintain the loopback Django dashboard for adding, editing, deleting, filtering, and exchanging expenses. The transactions app owns the Decimal amount model, SQLite database, validation, CSV preview, and dashboard templates. Preserve two-place arithmetic and date and category filters in both the dashboard and export. The confirmation step rechecks duplicate candidates inside an immediate SQLite transaction.

The archived main.py script still writes local CSV and HTML. The expenses.example fixtures are synthetic. Keep runtime databases and reports out of Git. Verify the first-run migration, core CRUD, duplicate preview, export, and mobile layout when changing this app.

Keep Mohab Gabber's author credit and Email, LinkedIn, and GitHub links in the public-facing interface footer.

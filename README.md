# Expense Ledger

A local spending dashboard with an EGP ledger, monthly summaries, and CSV import and export.

## Start the dashboard

Install Python 3.11 or later, then run these commands in the project directory.

```sh
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```

Open [Expense Ledger](http://127.0.0.1:8000). Use **Add expense** for a new transaction. Choose a month and category to view or export a selection. The browser print dialog produces a clean report.

## Import a CSV

Upload `expenses.example.csv` to try the import preview with synthetic data. Select January 2026 to see the imported records. The original four columns are Amounts, Date, Description, and Shop. Category is optional, and dates may use slashes or hyphens. The preview flags invalid rows and likely duplicates using date, amount, description, and shop. Confirmation rechecks duplicates before saving. Exported text is protected against spreadsheet formula interpretation.

## Local data

The dashboard stores records in the ignored `ledger.sqlite3` file. Set `LEDGER_DB_PATH` to use another location. To make a simple backup, stop the server and copy the database file. The archived `main.py` CSV script still runs separately with pandas and matplotlib. Import its CSV to migrate those records into the dashboard.

The dashboard is designed for one person on loopback. Keep it bound to `127.0.0.1`.

```sh
python manage.py test
```

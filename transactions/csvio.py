import csv
from datetime import date
from decimal import Decimal
from io import StringIO

from .forms import ExpenseForm

MAX_FILE_BYTES = 512 * 1024
MAX_ROWS = 1000
REQUIRED = ("amounts", "date", "description", "shop")
EXPORT_HEADERS = ("Amounts", "Date", "Description", "Shop", "Category")


def identity(expense):
    # Category is editable, so reimporting a recategorized transaction still matches.
    return (
        expense.date.isoformat(), format(expense.amount, ".2f"),
        expense.description.strip().casefold(), expense.shop.strip().casefold(),
    )


def parse_upload(upload):
    raw = upload.read(MAX_FILE_BYTES + 1)
    if len(raw) > MAX_FILE_BYTES:
        raise ValueError("Choose a CSV file of 512 KiB or less.")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("Save the CSV as UTF-8 and upload it again.") from exc

    reader = csv.DictReader(StringIO(text, newline=""), strict=True)
    rows, errors = [], []
    try:
        if reader.fieldnames:
            reader.fieldnames = [name.strip().casefold() for name in reader.fieldnames]
        names = reader.fieldnames or []
        if len(set(names)) != len(names) or not set(REQUIRED).issubset(names):
            raise ValueError("The header must contain Amounts, Date, Description and Shop. Category is optional.")
        for count, row in enumerate(reader, 1):
            if count > MAX_ROWS:
                raise ValueError("Import up to 1,000 expenses at a time.")
            if None in row or any(row[name] is None for name in REQUIRED):
                errors.append(f"Row {reader.line_num} has the wrong number of columns.")
                continue
            form = ExpenseForm({
                "date": row["date"].replace("/", "-"),
                "description": row["description"],
                "shop": row["shop"],
                "category": (row.get("category") or "").strip() or "Uncategorized",
                "amount": row["amounts"],
            })
            if form.is_valid():
                item = form.save(commit=False)
                rows.append({
                    "date": item.date.isoformat(), "description": item.description,
                    "shop": item.shop, "category": item.category, "amount": format(item.amount, ".2f"),
                })
            else:
                labels = ", ".join(form.fields[field].label or field for field in form.errors)
                errors.append(f"Row {reader.line_num} has invalid fields: {labels}.")
    except csv.Error as exc:
        raise ValueError("The CSV is malformed. Check its quoting and separators.") from exc
    return rows, errors


def classify(rows, existing):
    seen = set(existing)
    pending = []
    for row in rows:
        item = dict(row, date=date.fromisoformat(row["date"]), amount=Decimal(row["amount"]))
        key = (item["date"].isoformat(), format(item["amount"], ".2f"),
               item["description"].strip().casefold(), item["shop"].strip().casefold())
        duplicate = key in seen
        seen.add(key)
        pending.append((item, duplicate))
    return pending


def spreadsheet_text(value):
    # Spreadsheet programs may execute a formula in a quoted CSV field.
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value

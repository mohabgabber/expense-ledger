import csv
import secrets
from collections import defaultdict
from datetime import date
from decimal import Decimal
from urllib.parse import urlencode

from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.timezone import localdate
from django.views.decorators.http import require_http_methods, require_safe

from .csvio import EXPORT_HEADERS, classify, identity, parse_upload, spreadsheet_text
from .forms import ExpenseForm, ImportForm
from .models import Expense


def period(request):
    selection = request.GET.get("month", "")
    try:
        return date.fromisoformat(selection + "-01")
    except ValueError:
        return localdate().replace(day=1)


def category_list():
    return Expense.objects.order_by("category").values_list("category", flat=True).distinct()


def selection(request):
    month = period(request)
    category = request.GET.get("category", "")[:60]
    expenses = Expense.objects.filter(date__year=month.year, date__month=month.month)
    if category:
        expenses = expenses.filter(category=category)
    return month, category, expenses


def month_url(name, month, category=""):
    filters = {"month": month.strftime("%Y-%m")}
    if category:
        filters["category"] = category
    return reverse(name) + "?" + urlencode(filters)


@require_safe
def dashboard(request):
    month, category, queryset = selection(request)
    expenses = list(queryset)
    grouped = defaultdict(Decimal)
    for expense in expenses:
        grouped[expense.category] += expense.amount
    total = sum(grouped.values(), Decimal("0.00"))
    breakdown = [
        {"name": name, "amount": amount, "percent": round(amount * 100 / total)}
        for name, amount in sorted(grouped.items(), key=lambda item: (-item[1], item[0]))
    ]
    return render(request, "transactions/dashboard.html", {
        "month": month, "category": category, "categories": category_list(),
        "expenses": expenses, "total": total, "breakdown": breakdown,
        "top": breakdown[0] if breakdown else None,
        "export_url": month_url("export", month, category),
        "import_url": month_url("import", month, category),
    })


@require_http_methods(["GET", "POST"])
def edit(request, pk=None):
    expense = get_object_or_404(Expense, pk=pk) if pk is not None else None
    form = ExpenseForm(
        request.POST if request.method == "POST" else None, instance=expense,
        initial={"date": period(request) if "month" in request.GET else localdate()} if expense is None else None,
    )
    if request.method == "POST" and form.is_valid():
        saved = form.save()
        return redirect(month_url("dashboard", saved.date))
    return render(request, "transactions/edit.html", {
        "form": form, "expense": expense, "categories": category_list(),
        "cancel_url": month_url("dashboard", expense.date if expense else period(request)),
    })


@require_http_methods(["GET", "POST"])
def delete(request, pk):
    expense = get_object_or_404(Expense, pk=pk)
    url = month_url("dashboard", expense.date)
    if request.method == "POST":
        expense.delete()
        return redirect(url)
    return render(request, "transactions/delete.html", {"expense": expense, "cancel_url": url})


def preview(rows):
    if not rows:
        return []
    # Restrict the duplicate lookup to dates in this upload.
    existing = {identity(item) for item in Expense.objects.filter(date__in={row["date"] for row in rows})}
    return classify(rows, existing)


@require_http_methods(["GET", "POST"])
def import_csv(request):
    form = ImportForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and request.POST.get("action") == "confirm":
        saved = request.session.get("pending_expenses", {})
        if not saved or not secrets.compare_digest(saved["token"], request.POST.get("preview_token", "")):
            form.add_error(None, "This preview expired. Select the CSV again.")
        else:
            rows = saved["rows"]
            # SQLite begins an immediate write transaction, so the recheck and write serialize.
            with transaction.atomic():
                approved = [Expense(**item) for item, duplicate in preview(rows) if not duplicate]
                Expense.objects.bulk_create(approved)
            request.session.pop("pending_expenses", None)
            latest = max(date.fromisoformat(row["date"]) for row in rows)
            return redirect(month_url("dashboard", latest))

    pending, errors, preview_token = [], [], ""
    if request.method == "POST" and request.POST.get("action") != "confirm":
        request.session.pop("pending_expenses", None)
        if form.is_valid():
            try:
                rows, errors = parse_upload(form.cleaned_data["csv_file"])
            except ValueError as exc:
                form.add_error("csv_file", str(exc))
            else:
                if not rows and not errors:
                    form.add_error("csv_file", "The file has no expense rows.")
                pending = preview(rows)
                if pending and not errors:
                    preview_token = secrets.token_urlsafe(18)
                    request.session["pending_expenses"] = {"token": preview_token, "rows": rows}
    return render(request, "transactions/import.html", {
        "form": form, "pending": pending[:50], "count": len(pending), "errors": errors[:20],
        "duplicates": sum(duplicate for _, duplicate in pending), "preview_token": preview_token,
        "cancel_url": month_url("dashboard", period(request)),
    })


@require_safe
def export_csv(request):
    month, _, expenses = selection(request)
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="expenses-{month:%Y-%m}.csv"'
    writer = csv.writer(response)
    writer.writerow(EXPORT_HEADERS)
    for item in expenses:
        writer.writerow([
            format(item.amount, ".2f"), item.date.isoformat(), spreadsheet_text(item.description),
            spreadsheet_text(item.shop), spreadsheet_text(item.category),
        ])
    return response

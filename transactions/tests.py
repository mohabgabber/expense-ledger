from datetime import date
from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from .models import Expense


class LedgerTests(TestCase):
    month = "2026-01"

    def test_edit_and_delete_then_export(self):
        response = self.client.post(reverse("new"), {
            "date": "2026-01-08", "description": "Train", "category": "Transit",
            "shop": "Station", "amount": "32.75",
        })
        self.assertRedirects(response, "/?month=2026-01")
        item = Expense.objects.get()
        self.client.post(reverse("edit", args=[item.pk]), {
            "date": "2026-01-08", "description": "Train", "category": "Transit",
            "shop": "Station", "amount": "33.75",
        })
        report = self.client.get(reverse("export"), {"month": self.month, "category": "Transit"})
        self.assertIn(b"33.75,2026-01-08,Train,Station,Transit", report.content)
        self.assertContains(self.client.get("/", {"month": self.month}), "33.75")
        self.client.post(reverse("delete", args=[item.pk]))
        self.assertFalse(Expense.objects.exists())

    def test_import_requires_current_preview_and_rechecks_duplicate(self):
        example = b"Amounts,Date,Description,Shop\n12.50,2026/01/10,Book,Example\n8,2026/01/11,Bus,Example\n"
        response = self.client.post(reverse("import"), {"csv_file": SimpleUploadedFile("expenses.csv", example)})
        self.assertContains(response, "Import preview")
        self.assertEqual(Expense.objects.count(), 0)
        token = self.client.session["pending_expenses"]["token"]
        self.client.post(reverse("import"), {"action": "confirm", "preview_token": "stale-token"})
        self.assertEqual(Expense.objects.count(), 0)
        Expense.objects.create(date=date(2026, 1, 10), description="Book", shop="Example", amount=Decimal("12.50"))
        self.client.post(reverse("import"), {"action": "confirm", "preview_token": token})
        self.assertEqual(Expense.objects.count(), 2)

    def test_invalid_import_rows_are_not_saved(self):
        bad = b"Amounts,Date,Description,Shop\n1.234,broken,Book,Shop\n"
        res = self.client.post(reverse("import"), {"csv_file": SimpleUploadedFile("bad.csv", bad)})
        self.assertContains(res, "invalid fields")
        self.assertNotContains(res, "Confirm import")
        self.assertFalse(Expense.objects.exists())

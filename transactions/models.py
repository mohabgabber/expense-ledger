from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class Expense(models.Model):
    date = models.DateField(db_index=True)
    description = models.CharField(max_length=160)
    shop = models.CharField(max_length=100, blank=True)
    category = models.CharField(max_length=60, default="Uncategorized", db_index=True)
    amount = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))]
    )

    class Meta:
        ordering = ("-date", "-id")
        constraints = [models.CheckConstraint(condition=models.Q(amount__gt=0), name="positive_expense_amount")]

    def __str__(self):
        return self.description

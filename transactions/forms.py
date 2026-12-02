from django import forms

from .models import Expense


class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ("date", "description", "shop", "category", "amount")
        widgets = {
            "date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "description": forms.TextInput(attrs={"autofocus": True}),
            "category": forms.TextInput(attrs={"list": "categories"}),
        }


class ImportForm(forms.Form):
    csv_file = forms.FileField(label="CSV file", widget=forms.ClearableFileInput(attrs={"accept": ".csv,text/csv"}))

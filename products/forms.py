import re

from django import forms
from django.utils import timezone

from .models import Product, ProductUnit


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ["name", "sku", "category", "mrp", "description", "is_active"]
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}

    def clean_sku(self):
        sku = self.cleaned_data["sku"].strip().upper()
        if not re.fullmatch(r"[A-Z0-9\-]{4,40}", sku):
            raise forms.ValidationError("SKU may only contain letters, digits and hyphens (4–40 chars).")
        return sku

    def clean_mrp(self):
        mrp = self.cleaned_data["mrp"]
        if mrp <= 0:
            raise forms.ValidationError("MRP must be greater than zero.")
        return mrp


class GenerateUnitsForm(forms.Form):
    quantity = forms.IntegerField(min_value=1, max_value=500, initial=10,
                                  help_text="How many serialised units to create (max 500 per batch).")
    batch_number = forms.CharField(max_length=40, help_text="e.g. B2026-11-A")
    manufactured_on = forms.DateField(initial=timezone.localdate, widget=forms.DateInput(attrs={"type": "date"}))

    def clean_batch_number(self):
        value = self.cleaned_data["batch_number"].strip().upper()
        if not re.fullmatch(r"[A-Z0-9\-]+", value):
            raise forms.ValidationError("Batch number may only contain letters, digits and hyphens.")
        return value

    def clean_manufactured_on(self):
        date = self.cleaned_data["manufactured_on"]
        if date > timezone.localdate():
            raise forms.ValidationError("Manufacturing date cannot be in the future.")
        return date


class UnitStatusForm(forms.ModelForm):
    class Meta:
        model = ProductUnit
        fields = ["status"]

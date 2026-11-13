from django import forms
from django.utils import timezone

from .models import CounterfeitReport
from .services import SERIAL_PATTERN, normalize_serial


class VerifyForm(forms.Form):
    """Submitted with POST (state-changing: it writes a ScanLog)."""

    serial_number = forms.CharField(
        max_length=20, widget=forms.TextInput(attrs={"placeholder": "CG-XXXXXXXXXX", "autocomplete": "off"})
    )
    secret_code = forms.CharField(
        max_length=12, label="Scratch code",
        widget=forms.TextInput(attrs={"placeholder": "8-character code under the scratch panel", "autocomplete": "off"}),
    )
    location = forms.CharField(max_length=120, required=False, label="Your city (optional)")

    def clean_serial_number(self):
        serial = normalize_serial(self.cleaned_data["serial_number"])
        if not SERIAL_PATTERN.match(serial):
            raise forms.ValidationError("Serial numbers look like CG-1A2B3C4D5E (CG- followed by 10 hex characters).")
        return serial

    def clean_secret_code(self):
        return self.cleaned_data["secret_code"].strip().upper()


class SearchForm(forms.Form):
    """Submitted with GET (read-only search, bookmarkable)."""

    q = forms.CharField(required=False, label="Search", widget=forms.TextInput(attrs={"placeholder": "Product, SKU or brand"}))


class CounterfeitReportForm(forms.ModelForm):
    class Meta:
        model = CounterfeitReport
        fields = ["serial_number", "product_name", "seller_name", "purchase_location",
                  "purchase_date", "price_paid", "description"]
        widgets = {
            "purchase_date": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 5, "placeholder": "Packaging differences, quality issues, seller behaviour…"}),
        }

    def clean_serial_number(self):
        serial = normalize_serial(self.cleaned_data.get("serial_number"))
        if serial and not SERIAL_PATTERN.match(serial):
            raise forms.ValidationError("Leave blank or enter a serial in the format CG-XXXXXXXXXX.")
        return serial

    def clean_purchase_date(self):
        date = self.cleaned_data["purchase_date"]
        if date > timezone.localdate():
            raise forms.ValidationError("Purchase date cannot be in the future.")
        return date

    def clean_price_paid(self):
        price = self.cleaned_data["price_paid"]
        if price <= 0:
            raise forms.ValidationError("Price must be greater than zero.")
        return price

    def clean(self):
        cleaned = super().clean()
        description = cleaned.get("description", "")
        if description and len(description.split()) < 5:
            self.add_error("description", "Please describe the issue in at least 5 words.")
        return cleaned


class ReportReviewForm(forms.ModelForm):
    class Meta:
        model = CounterfeitReport
        fields = ["status", "inspector_notes"]
        widgets = {"inspector_notes": forms.Textarea(attrs={"rows": 4})}

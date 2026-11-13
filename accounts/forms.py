from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from products.models import Manufacturer


class SignUpForm(UserCreationForm):
    ROLE_CONSUMER = "consumer"
    ROLE_MANUFACTURER = "manufacturer"
    ROLE_CHOICES = [
        (ROLE_CONSUMER, "Consumer – I want to verify products and report fakes"),
        (ROLE_MANUFACTURER, "Manufacturer – I want to register and protect my products"),
    ]

    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=30, required=False)
    role = forms.ChoiceField(choices=ROLE_CHOICES, widget=forms.RadioSelect, initial=ROLE_CONSUMER)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email


class ManufacturerProfileForm(forms.ModelForm):
    class Meta:
        model = Manufacturer
        fields = ["company_name", "registration_number", "country", "website", "contact_email"]

    def clean_registration_number(self):
        value = self.cleaned_data["registration_number"].strip().upper()
        if len(value) < 6 or not value.isalnum():
            raise forms.ValidationError("Registration number must be at least 6 alphanumeric characters.")
        return value

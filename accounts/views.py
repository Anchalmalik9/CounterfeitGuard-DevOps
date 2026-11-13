"""User registration, login/logout and profile (Unit VI)."""
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.db import transaction
from django.shortcuts import redirect, render

from verification.models import CounterfeitReport, ScanLog

from .forms import ManufacturerProfileForm, SignUpForm


def signup(request):
    if request.user.is_authenticated:
        return redirect("accounts:profile")

    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                user = form.save()
                role = form.cleaned_data["role"]
                group_name = "Manufacturers" if role == SignUpForm.ROLE_MANUFACTURER else "Consumers"
                group, _ = Group.objects.get_or_create(name=group_name)
                user.groups.add(group)
            login(request, user)
            messages.success(request, f"Welcome, {user.username}! Your account has been created.")
            if role == SignUpForm.ROLE_MANUFACTURER:
                return redirect("accounts:manufacturer_setup")
            return redirect("accounts:profile")
    else:
        form = SignUpForm()
    return render(request, "accounts/signup.html", {"form": form})


class CGLoginView(auth_views.LoginView):
    template_name = "accounts/login.html"
    redirect_authenticated_user = True

    def form_valid(self, form):
        response = super().form_valid(form)
        # Session usage: remember when the user logged in.
        self.request.session["login_count"] = self.request.session.get("login_count", 0) + 1
        messages.success(self.request, f"Logged in as {form.get_user().username}.")
        return response


class CGLogoutView(auth_views.LogoutView):
    """Django 5 requires logout via POST – the navbar uses a small form."""

    def post(self, request, *args, **kwargs):
        messages.info(request, "You have been logged out.")
        return super().post(request, *args, **kwargs)


@login_required
def profile(request):
    user = request.user
    context = {
        "scans": ScanLog.objects.filter(user=user).select_related("unit__product")[:10],
        "reports": CounterfeitReport.objects.filter(reporter=user)[:10],
        "groups": user.groups.values_list("name", flat=True),
        "session_scans": request.session.get("verification_count", 0),
        "login_count": request.session.get("login_count", 0),
    }
    return render(request, "accounts/profile.html", context)


@login_required
def manufacturer_setup(request):
    """Create or edit the manufacturer profile linked to the current user."""
    instance = getattr(request.user, "manufacturer", None)
    if request.method == "POST":
        form = ManufacturerProfileForm(request.POST, instance=instance)
        if form.is_valid():
            manufacturer = form.save(commit=False)
            manufacturer.user = request.user
            manufacturer.save()
            group, _ = Group.objects.get_or_create(name="Manufacturers")
            request.user.groups.add(group)
            messages.success(request, "Manufacturer profile saved. An administrator will verify your company.")
            return redirect("products:dashboard")
    else:
        form = ManufacturerProfileForm(instance=instance, initial={"contact_email": request.user.email})
    return render(request, "accounts/manufacturer_setup.html", {"form": form, "editing": instance is not None})

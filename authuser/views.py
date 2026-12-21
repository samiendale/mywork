from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import reverse

from Hr.models import HrProfile

from .decorators import dashboard_url_for
from .forms import CandidateRegistrationForm, HRRegistrationForm


def landing(request):
    return render(request, "authuser/landing.html")


def register_candidate(request):
    if request.user.is_authenticated:
        return redirect(dashboard_url_for(request.user))
    if request.method == "POST":
        form = CandidateRegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Account created. You can log in now.")
            return redirect(reverse("authuser:landing") + "?login=1")
    else:
        form = CandidateRegistrationForm()
    return render(
        request,
        "authuser/register.html",
        {
            "form": form,
            "title": "Candidate sign up",
            "intro": "Create a candidate account to search jobs and apply.",
        },
    )


def register_hr(request):
    if request.user.is_authenticated:
        return redirect(dashboard_url_for(request.user))
    if request.method == "POST":
        form = HRRegistrationForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                user = form.save()
                HrProfile.objects.create(
                    user=user,
                    company=form.cleaned_data["company"],
                    website=form.cleaned_data["website"],
                )
            messages.success(request, "HR account created. You can log in now.")
            return redirect(reverse("authuser:landing") + "?login=1")
    else:
        form = HRRegistrationForm()
    return render(
        request,
        "authuser/register.html",
        {
            "form": form,
            "title": "HR manager sign up",
            "intro": "Create an HR account to post jobs and review applicants.",
        },
    )


def login_view(request):
    if request.user.is_authenticated:
        return redirect(dashboard_url_for(request.user))
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        if not username or not password:
            messages.error(request, "Please enter both username and password.")
        else:
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                return redirect(dashboard_url_for(user))
            messages.error(request, "Invalid username or password.")
    return redirect(reverse("authuser:landing") + "?login=1")


def dashboard_redirect(request):
    if not request.user.is_authenticated:
        return redirect(reverse("authuser:landing") + "?login=1")
    return redirect(dashboard_url_for(request.user))

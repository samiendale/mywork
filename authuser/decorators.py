from functools import wraps

from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse


def role_of(user):
    if user.is_staff:
        return "admin"
    if hasattr(user, "hrprofile"):
        return "hr"
    return "candidate"


def dashboard_url_for(user):
    role = role_of(user)
    if role == "admin":
        return reverse("ADMIN:dashboard")
    if role == "hr":
        return reverse("Hr:dashboard")
    return reverse("candidate:dashboard")


def role_required(role):
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect(reverse("authuser:landing") + "?login=1")
            if role_of(request.user) != role:
                messages.error(request, "You do not have permission to open that page.")
                return redirect(dashboard_url_for(request.user))
            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator

from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

app_name = "authuser"

urlpatterns = [
    path("", views.landing, name="landing"),
    path("register/candidate/", views.register_candidate, name="register_candidate"),
    path("register/hr/", views.register_hr, name="register_hr"),
    path("login/", views.login_view, name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("dashboard/", views.dashboard_redirect, name="dashboard"),
]

from django.urls import path

from . import views

app_name = "Hr"

urlpatterns = [
    path("dashboard/", views.dashboard, name="dashboard"),
    path("jobs/new/", views.job_create, name="job_create"),
    path("jobs/<int:pk>/edit/", views.job_edit, name="job_edit"),
    path("jobs/<int:pk>/delete/", views.job_delete, name="job_delete"),
]

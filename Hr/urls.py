from django.urls import path

from . import views

app_name = "Hr"

urlpatterns = [
    path("dashboard/", views.dashboard, name="dashboard"),
    path("jobs/new/", views.job_create, name="job_create"),
    path("jobs/<int:pk>/edit/", views.job_edit, name="job_edit"),
    path("jobs/<int:pk>/delete/", views.job_delete, name="job_delete"),
    path("jobs/<int:pk>/applicants/", views.job_applicants, name="job_applicants"),
    path(
        "applications/<int:pk>/resume/",
        views.download_resume,
        name="download_resume",
    ),
    path(
        "applications/<int:pk>/status/",
        views.update_application_status,
        name="update_application_status",
    ),
]

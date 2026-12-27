from django.urls import path

from . import views

app_name = "candidate"

urlpatterns = [
    path("dashboard/", views.dashboard, name="dashboard"),
    path("jobs/<int:pk>/", views.job_detail, name="job_detail"),
]

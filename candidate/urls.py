from django.urls import path

from . import views

app_name = "candidate"

urlpatterns = [
    path("dashboard/", views.dashboard, name="dashboard"),
    path("jobs/<int:pk>/", views.job_detail, name="job_detail"),
    path("jobs/<int:pk>/apply/", views.apply, name="apply"),
    path("applications/", views.my_applications, name="my_applications"),
]

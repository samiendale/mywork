from django.urls import path

from . import views

app_name = "ADMIN"

urlpatterns = [
    path("dashboard/", views.dashboard, name="dashboard"),
    path("users/<int:pk>/delete/", views.delete_user, name="delete_user"),
    path("jobs/<int:pk>/delete/", views.delete_job, name="delete_job"),
    path(
        "applications/<int:pk>/delete/",
        views.delete_application,
        name="delete_application",
    ),
]

from django.urls import include, path

urlpatterns = [
    path("", include("authuser.urls")),
]

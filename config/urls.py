from django.urls import include, path

urlpatterns = [
    path("", include("authuser.urls")),
    path("candidate/", include("candidate.urls")),
    path("hr/", include("Hr.urls")),
    path("admin/", include("ADMIN.urls")),
]

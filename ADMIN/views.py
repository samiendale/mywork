from django.shortcuts import render

from authuser.decorators import role_required


@role_required("admin")
def dashboard(request):
    return render(request, "ADMIN/dashboard.html")

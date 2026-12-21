from django.shortcuts import render

from authuser.decorators import role_required


@role_required("hr")
def dashboard(request):
    return render(request, "Hr/dashboard.html")

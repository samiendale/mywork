from django.shortcuts import render

from authuser.decorators import role_required


@role_required("candidate")
def dashboard(request):
    return render(request, "candidate/dashboard.html")

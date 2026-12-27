from django.db.models import Exists, OuterRef, Q
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from authuser.decorators import role_required
from Hr.models import Job

from .models import Application


@role_required("candidate")
def dashboard(request):
    query = request.GET.get("q", "").strip()
    jobs = Job.objects.filter(deadline__gte=timezone.localdate()).annotate(
        applied=Exists(
            Application.objects.filter(job=OuterRef("pk"), candidate=request.user)
        )
    )
    if query:
        jobs = jobs.filter(
            Q(title__icontains=query)
            | Q(company__icontains=query)
            | Q(location__icontains=query)
        )
    return render(
        request,
        "candidate/dashboard.html",
        {"jobs": jobs, "query": query},
    )


@role_required("candidate")
def job_detail(request, pk):
    job = get_object_or_404(Job, pk=pk)
    application = Application.objects.filter(job=job, candidate=request.user).first()
    return render(
        request,
        "candidate/job_detail.html",
        {"job": job, "application": application},
    )

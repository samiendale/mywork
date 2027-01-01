from django.contrib import messages
from django.db import IntegrityError, transaction
from django.db.models import Count, Exists, F, OuterRef, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from authuser.decorators import role_required
from Hr.models import Job

from .forms import ApplicationForm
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


@role_required("candidate")
def apply(request, pk):
    job = get_object_or_404(Job, pk=pk)
    if not job.is_open:
        messages.error(request, "Applications for this job are closed.")
        return redirect("candidate:job_detail", pk=job.pk)
    existing = Application.objects.filter(candidate=request.user, job=job).first()
    if existing:
        messages.info(request, "You have already applied for this job.")
        return redirect("candidate:job_detail", pk=job.pk)
    if request.method == "POST":
        form = ApplicationForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                with transaction.atomic():
                    application = form.save(commit=False)
                    application.candidate = request.user
                    application.job = job
                    application.save()
                    Job.objects.filter(pk=job.pk).update(
                        apply_count=F("apply_count") + 1
                    )
            except IntegrityError:
                messages.info(request, "You have already applied for this job.")
                return redirect("candidate:job_detail", pk=job.pk)
            messages.success(
                request, f'Your application for "{job.title}" was submitted.'
            )
            return redirect("candidate:job_detail", pk=job.pk)
    else:
        form = ApplicationForm()
    return render(
        request,
        "candidate/apply.html",
        {"form": form, "job": job},
    )


@role_required("candidate")
def my_applications(request):
    applications = Application.objects.filter(candidate=request.user).select_related(
        "job"
    )
    summary = applications.aggregate(
        total=Count("id"),
        pending=Count("id", filter=Q(status=Application.STATUS_PENDING)),
        selected=Count("id", filter=Q(status=Application.STATUS_SELECTED)),
        rejected=Count("id", filter=Q(status=Application.STATUS_REJECTED)),
    )
    return render(
        request,
        "candidate/my_applications.html",
        {"applications": applications, "summary": summary},
    )

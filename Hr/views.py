import os

from django.contrib import messages
from django.db.models import Sum
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from authuser.decorators import role_required
from candidate.models import Application

from .forms import JobForm
from .models import Job


@role_required("hr")
def dashboard(request):
    jobs = Job.objects.filter(hr=request.user)
    total_jobs = jobs.count()
    open_jobs = jobs.filter(deadline__gte=timezone.localdate()).count()
    total_applications = jobs.aggregate(total=Sum("apply_count"))["total"] or 0
    return render(
        request,
        "Hr/dashboard.html",
        {
            "jobs": jobs,
            "total_jobs": total_jobs,
            "open_jobs": open_jobs,
            "total_applications": total_applications,
        },
    )


@role_required("hr")
def job_create(request):
    if request.method == "POST":
        form = JobForm(request.POST)
        if form.is_valid():
            job = form.save(commit=False)
            job.hr = request.user
            job.save()
            messages.success(request, f'Job post "{job.title}" was created.')
            return redirect("Hr:dashboard")
    else:
        form = JobForm(initial={"company": request.user.hrprofile.company})
    return render(
        request,
        "Hr/job_form.html",
        {"form": form, "title": "Post a new job", "submit_label": "Publish job"},
    )


@role_required("hr")
def job_edit(request, pk):
    job = get_object_or_404(Job, pk=pk, hr=request.user)
    if request.method == "POST":
        form = JobForm(request.POST, instance=job)
        if form.is_valid():
            job = form.save()
            messages.success(request, f'Job post "{job.title}" was updated.')
            return redirect("Hr:dashboard")
    else:
        form = JobForm(instance=job)
    return render(
        request,
        "Hr/job_form.html",
        {"form": form, "title": "Edit job", "submit_label": "Save changes"},
    )


@role_required("hr")
@require_POST
def job_delete(request, pk):
    job = get_object_or_404(Job, pk=pk, hr=request.user)
    title = job.title
    job.delete()
    messages.success(request, f'Job post "{title}" was deleted.')
    return redirect("Hr:dashboard")


@role_required("hr")
def job_applicants(request, pk):
    job = get_object_or_404(Job, pk=pk, hr=request.user)
    applications = list(
        Application.objects.filter(job=job).select_related("candidate")
    )
    summary = {
        "total": len(applications),
        "pending": 0,
        "selected": 0,
        "rejected": 0,
    }
    for application in applications:
        summary[application.status] = summary.get(application.status, 0) + 1
    return render(
        request,
        "Hr/applicants.html",
        {"job": job, "applications": applications, "summary": summary},
    )


@role_required("hr")
def download_resume(request, pk):
    application = get_object_or_404(
        Application.objects.select_related("job"),
        pk=pk,
        job__hr=request.user,
    )
    if not application.resume:
        messages.error(request, "This applicant has no resume file.")
        return redirect("Hr:job_applicants", pk=application.job_id)
    try:
        resume_file = application.resume.open("rb")
    except (FileNotFoundError, OSError):
        messages.error(request, "The resume file could not be found on the server.")
        return redirect("Hr:job_applicants", pk=application.job_id)
    filename = os.path.basename(application.resume.name)
    return FileResponse(resume_file, as_attachment=True, filename=filename)


@role_required("hr")
@require_POST
def update_application_status(request, pk):
    application = get_object_or_404(
        Application.objects.select_related("candidate", "job"),
        pk=pk,
        job__hr=request.user,
    )
    status = request.POST.get("status")
    if status not in (Application.STATUS_SELECTED, Application.STATUS_REJECTED):
        messages.error(request, "That applicant action is not valid.")
        return redirect("Hr:job_applicants", pk=application.job_id)
    application.status = status
    application.save(update_fields=["status"])
    if status == Application.STATUS_SELECTED:
        messages.success(
            request,
            f'"{application.candidate.username}" was selected for "{application.job.title}".',
        )
    else:
        messages.success(
            request,
            f'"{application.candidate.username}" was removed from "{application.job.title}".',
        )
    return redirect("Hr:job_applicants", pk=application.job_id)

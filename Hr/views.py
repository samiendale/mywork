from django.contrib import messages
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from authuser.decorators import role_required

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

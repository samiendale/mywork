from django.contrib import messages
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from authuser.decorators import role_required
from candidate.models import Application
from Hr.models import HrProfile, Job


@role_required("admin")
def dashboard(request):
    users = User.objects.select_related("hrprofile").order_by("username")
    jobs = Job.objects.select_related("hr").order_by("-created_at")
    applications = Application.objects.select_related("candidate", "job").order_by(
        "-applied_at"
    )
    stats = {
        "users": User.objects.count(),
        "hr": HrProfile.objects.count(),
        "jobs": Job.objects.count(),
        "applications": Application.objects.count(),
    }
    return render(
        request,
        "ADMIN/dashboard.html",
        {
            "users": users,
            "jobs": jobs,
            "applications": applications,
            "stats": stats,
        },
    )


@role_required("admin")
@require_POST
def delete_user(request, pk):
    account = get_object_or_404(User, pk=pk)
    if account == request.user:
        messages.error(request, "You cannot delete your own account.")
        return redirect("ADMIN:dashboard")
    if account.is_staff:
        messages.error(request, "Admin accounts cannot be removed here.")
        return redirect("ADMIN:dashboard")
    affected_job_ids = list(
        Job.objects.filter(applications__candidate=account)
        .values_list("pk", flat=True)
        .distinct()
    )
    username = account.username
    account.delete()
    for job in Job.objects.filter(pk__in=affected_job_ids):
        job.sync_apply_count()
    messages.success(request, f'User "{username}" was deleted.')
    return redirect("ADMIN:dashboard")


@role_required("admin")
@require_POST
def delete_job(request, pk):
    job = get_object_or_404(Job, pk=pk)
    title = job.title
    job.delete()
    messages.success(request, f'Job post "{title}" was deleted.')
    return redirect("ADMIN:dashboard")


@role_required("admin")
@require_POST
def delete_application(request, pk):
    application = get_object_or_404(
        Application.objects.select_related("candidate", "job"), pk=pk
    )
    username = application.candidate.username
    job = application.job
    title = job.title
    application.delete()
    job.sync_apply_count()
    messages.success(
        request,
        f'Application from "{username}" for "{title}" was deleted.',
    )
    return redirect("ADMIN:dashboard")

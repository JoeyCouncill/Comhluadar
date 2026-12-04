
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render
from django.views.decorators.http import require_GET

from accounts.models import UserReport


@login_required
@require_GET
def moderation_dashboard(request):
    user = request.user

    # Only active administrators with report-viewing
    # permission may access this dashboard.
    if not (
        user.is_active
        and user.is_staff
        and user.has_perm("accounts.view_userreport")
    ):
        raise PermissionDenied(
            "You do not have permission to view moderation tools."
        )

    reports = (
        UserReport.objects
        .select_related("reporter", "reported_user")
        .order_by("-created_at", "-pk")[:50]
    )

    context = {
        "reports": reports,
        "total_reports": UserReport.objects.count(),
        "pending_reports": UserReport.objects.filter(
            status=UserReport.Status.PENDING
        ).count(),
        "reviewed_reports": UserReport.objects.filter(
            status=UserReport.Status.REVIEWED
        ).count(),
        "resolved_reports": UserReport.objects.filter(
            status=UserReport.Status.RESOLVED
        ).count(),
    }

    return render(
        request,
        "moderation_dashboard.html",
        context,
    )

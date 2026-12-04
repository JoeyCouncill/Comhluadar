
import pytest

from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.urls import reverse

from accounts.models import UserReport


pytestmark = pytest.mark.django_db


@pytest.fixture
def staff_user(django_user_model):
    return django_user_model.objects.create_user(
        username="moderator@unomaha.edu",
        email="moderator@unomaha.edu",
        password="TestPassword123!",
        is_staff=True,
    )


@pytest.fixture
def authorized_staff(staff_user):
    content_type = ContentType.objects.get_for_model(
        UserReport
    )

    permission = Permission.objects.get(
        content_type=content_type,
        codename="view_userreport",
    )

    staff_user.user_permissions.add(permission)
    return staff_user


@pytest.fixture
def sample_report(test_user, django_user_model):
    reported_user = django_user_model.objects.create_user(
        username="reported@unomaha.edu",
        email="reported@unomaha.edu",
        password="TestPassword123!",
    )

    return UserReport.objects.create(
        reporter=test_user,
        reported_user=reported_user,
        category=UserReport.Category.SPAM,
        description="Repeated unsolicited messages.",
        status=UserReport.Status.PENDING,
    )


# --------------------------------------------------
# ACCESS CONTROL
# --------------------------------------------------

def test_anonymous_user_cannot_access_dashboard(client):
    response = client.get(reverse("moderation_dashboard"))

    assert response.status_code == 302
    assert response.url.startswith(reverse("user_login"))


def test_regular_student_cannot_access_dashboard(
    client, test_user, sample_report
):
    response = client.get(reverse("moderation_dashboard"))

    assert response.status_code == 403
    assert b"Repeated unsolicited messages" not in response.content


def test_staff_without_permission_cannot_access(
    client, staff_user
):
    client.force_login(staff_user)

    response = client.get(reverse("moderation_dashboard"))

    assert response.status_code == 403


def test_authorized_staff_can_access_dashboard(
    client, authorized_staff, sample_report
):
    client.force_login(authorized_staff)

    response = client.get(reverse("moderation_dashboard"))

    assert response.status_code == 200
    assert b"Moderation Tools" in response.content
    assert b"Recent User Reports" in response.content
    assert b"reported@unomaha.edu" in response.content
    assert b"Spam or Scams" in response.content

    report_url = reverse(
        "admin:accounts_userreport_change",
        args=[sample_report.pk],
    )

    assert report_url in response.content.decode()


def test_superuser_can_access_dashboard(
    client, django_user_model, sample_report
):
    administrator = django_user_model.objects.create_superuser(
        username="admin-test@unomaha.edu",
        email="admin-test@unomaha.edu",
        password="TestPassword123!",
    )

    client.force_login(administrator)

    response = client.get(reverse("moderation_dashboard"))

    assert response.status_code == 200


# --------------------------------------------------
# NAVIGATION VISIBILITY
# --------------------------------------------------


def test_student_cannot_see_admin_navigation(
    client, test_user
):
    response = client.get(reverse("account_summary"))

    assert response.status_code == 200
    assert b'id="moderation-tools-link"' not in response.content


def test_unauthorized_staff_cannot_see_admin_navigation(
    client, staff_user
):
    client.force_login(staff_user)

    response = client.get(reverse("moderation_dashboard"))

    assert response.status_code == 403

    # Test the sidebar on a page that uses base.html.
    response = client.get(
        reverse("account_summary")
    )

    assert response.status_code == 200
    assert b'id="moderation-tools-link"' not in response.content


def test_authorized_staff_sees_admin_navigation(
    client, authorized_staff
):
    client.force_login(authorized_staff)

    response = client.get(
        reverse("moderation_dashboard")
    )

    assert response.status_code == 200
    assert b'id="moderation-tools-link"' in response.content
# --------------------------------------------------
# DASHBOARD FUNCTIONALITY
# --------------------------------------------------

def test_dashboard_displays_correct_report_counts(
    client, authorized_staff, sample_report
):
    UserReport.objects.create(
        reporter=sample_report.reporter,
        reported_user=sample_report.reported_user,
        category=UserReport.Category.HARASSMENT,
        description="Additional test report.",
        status=UserReport.Status.RESOLVED,
    )

    client.force_login(authorized_staff)

    response = client.get(reverse("moderation_dashboard"))

    assert response.status_code == 200

    assert response.context["total_reports"] == 2
    assert response.context["pending_reports"] == 1
    assert response.context["reviewed_reports"] == 0
    assert response.context["resolved_reports"] == 1


def test_dashboard_handles_no_reports(
    client, authorized_staff
):
    client.force_login(authorized_staff)

    response = client.get(reverse("moderation_dashboard"))

    assert response.status_code == 200
    assert b"No reports have been submitted." in response.content


def test_dashboard_rejects_post_requests(
    client, authorized_staff
):
    client.force_login(authorized_staff)

    response = client.post(reverse("moderation_dashboard"))

    assert response.status_code == 405


import pytest

from django.urls import reverse

from accounts.models import UserBlock, UserReport


pytestmark = pytest.mark.django_db


@pytest.fixture
def other_student(django_user_model):
    return django_user_model.objects.create_user(
        username="frontend-test@unomaha.edu",
        email="frontend-test@unomaha.edu",
        first_name="Frontend",
        last_name="Tester",
        password="TestPassword123!",
    )


def test_other_profile_shows_block_and_report(
    client, test_user, other_student
):
    response = client.get(
        reverse("user_profile", args=[other_student.pk])
    )

    assert response.status_code == 200
    assert b'id="block-user-button"' in response.content
    assert b'id="report-user-button"' in response.content
    assert b'id="unblock-user-button"' not in response.content


def test_own_profile_hides_moderation_buttons(
    client, test_user
):
    response = client.get(reverse("account_summary"))

    assert response.status_code == 200
    assert b'id="edit-profile-button"' in response.content
    assert b'id="block-user-button"' not in response.content
    assert b'id="unblock-user-button"' not in response.content
    assert b'id="report-user-button"' not in response.content


def test_blocking_changes_button_to_unblock(
    client, test_user, other_student
):
    client.post(
        reverse("block_user", args=[other_student.pk])
    )

    response = client.get(
        reverse("user_profile", args=[other_student.pk])
    )

    assert UserBlock.objects.filter(
        blocker=test_user,
        blocked=other_student,
    ).exists()

    assert b'id="unblock-user-button"' in response.content
    assert b'id="block-user-button"' not in response.content
    assert b'id="report-user-button"' in response.content


def test_unblocking_restores_block_button(
    client, test_user, other_student
):
    UserBlock.objects.create(
        blocker=test_user,
        blocked=other_student,
    )

    client.post(
        reverse("unblock_user", args=[other_student.pk])
    )

    response = client.get(
        reverse("user_profile", args=[other_student.pk])
    )

    assert not UserBlock.objects.filter(
        blocker=test_user,
        blocked=other_student,
    ).exists()

    assert b'id="block-user-button"' in response.content
    assert b'id="unblock-user-button"' not in response.content


def test_report_button_opens_report_form(
    client, test_user, other_student
):
    response = client.get(
        reverse("report_user", args=[other_student.pk])
    )

    assert response.status_code == 200
    assert b'name="category"' in response.content
    assert b'name="description"' in response.content


def test_report_submission_preserves_block_state(
    client, test_user, other_student
):
    response = client.post(
        reverse("report_user", args=[other_student.pk]),
        {
            "category": UserReport.Category.SPAM,
            "description": "Repeated spam messages.",
        },
    )

    assert response.status_code == 302
    assert UserReport.objects.filter(
        reporter=test_user,
        reported_user=other_student,
    ).exists()

    assert not UserBlock.objects.filter(
        blocker=test_user,
        blocked=other_student,
    ).exists()


def test_block_displays_success_message(
    client, test_user, other_student
):
    response = client.post(
        reverse("block_user", args=[other_student.pk]),
        follow=True,
    )

    assert response.status_code == 200
    assert b"User blocked successfully." in response.content


def test_unblock_displays_success_message(
    client, test_user, other_student
):
    UserBlock.objects.create(
        blocker=test_user,
        blocked=other_student,
    )

    response = client.post(
        reverse("unblock_user", args=[other_student.pk]),
        follow=True,
    )

    assert response.status_code == 200
    assert b"User unblocked successfully." in response.content


def test_report_displays_success_message(
    client, test_user, other_student
):
    response = client.post(
        reverse("report_user", args=[other_student.pk]),
        {
            "category": UserReport.Category.SPAM,
            "description": "Repeated unwanted messages.",
        },
        follow=True,
    )

    assert response.status_code == 200
    assert b"Your report has been submitted for review." in response.content

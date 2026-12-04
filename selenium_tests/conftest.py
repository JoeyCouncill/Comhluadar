
import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from accounts.models import *
from messaging.services import *
from services.engagements import *
from datetime import date, timedelta

@pytest.fixture
def browser():
    driver = webdriver.Chrome()
    try:
        yield driver
    finally:
        driver.quit()

@pytest.fixture
def test_user(django_user_model):
    user = django_user_model.objects.create_user(
        username="seltestuser@unomaha.edu",
        password="T3stp@ssword4Sel",
        email="seltestuser@unomaha.edu",
        first_name="Sel",
        last_name="Tester",
    )
    profile, _ = Profile.objects.get_or_create(user=user)
    profile.skills = ["Technology"]
    profile.interests = "Test interests for selenium"
    profile.bio = "Test bio for selenium."
    profile.save()
    return user

@pytest.fixture
def other_user(django_user_model):
    user = django_user_model.objects.create_user(
        username="seltestuser2@unomaha.edu",
        password="T3stp@ssword4Sel2",
        email="seltestuser2@unomaha.edu",
        first_name="Sel2",
        last_name="Tester",
    )
    profile, _ = Profile.objects.get_or_create(user=user)
    profile.skills = ["Technology"]
    profile.interests = "Test interests for selenium"
    profile.bio = "Test bio for selenium."
    profile.save()
    return user

@pytest.fixture
def third_user(django_user_model):
    user = django_user_model.objects.create_user(
        username="seltestuser3@unomaha.edu",
        password="T3stp@ssword4Sel3",
        email="seltestuser3@unomaha.edu",
        first_name="Sel3",
        last_name="Tester",
    )
    profile, _ = Profile.objects.get_or_create(user=user)
    profile.skills = "Technology"
    profile.interests = "Test interests for selenium"
    profile.bio = "Test bio for selenium."
    profile.save()
    return user

@pytest.fixture
def logged_in_browser(browser, live_server, test_user):
    browser.get(live_server.url + '/user_login/')
    browser.find_element(By.NAME, "email").send_keys("seltestuser@unomaha.edu")
    browser.find_element(By.NAME, "password").send_keys("T3stp@ssword4Sel")
    browser.find_element(By.CSS_SELECTOR, 'button[type="submit"]').click()

    WebDriverWait(browser, 5).until(EC.none_of(EC.url_contains('/user_login/')))

    return browser

@pytest.fixture
def test_offer_listing(other_user):
    return Listing.objects.create(
        author = other_user,
        title = "Selenium Test Offer Listing",
        description = "Offer Test Description",
        service_type = "offer",
        category = "Tutoring",
        date = date.today() + timedelta(days=5),
    )

@pytest.fixture
def test_request_listing(other_user):
    return Listing.objects.create(
        author=other_user,
        title="Selenium Test Request Listing",
        description="Request Test Description",
        service_type="request",
        category="General Labor",
        date=date.today() + timedelta(days=3),
    )

@pytest.fixture
def test_own_listing(test_user):
    return Listing.objects.create(
        author=test_user,
        title="Own Selenium Listing",
        description="Own Test Description",
        service_type="offer",
        category="Tutoring",
        date=date.today() + timedelta(days=5),
    )

@pytest.fixture
def test_open_request(test_own_listing, test_user, other_user):
    """other_user requested test_user's listing, and test_user (author) started the chat"""
    item = create_listing_request(test_own_listing.id, other_user)
    return start_request_chat(test_own_listing.id, item.pk, test_user)


@pytest.fixture
def test_declined_request(test_open_request, test_own_listing, test_user):
    return decide_request(
        test_own_listing.id, test_open_request.pk, test_user,
        agree=False, decision_round=test_open_request.decision_round,
    )

@pytest.fixture
def test_engaged_listing(test_open_request, test_own_listing, test_user, other_user):
    """test_user's own listing with a confirmed engagement (both sides agreed)"""
    for u in (test_user, other_user):
        decide_request(
            test_own_listing.id, test_open_request.pk, u,
            agree=True, decision_round=test_open_request.decision_round,
        )
    return test_own_listing


@pytest.fixture
def test_engaged_other_listing(test_offer_listing, other_user, third_user):
    """other_user's listing engaged with third_user, so test_user is an outsider"""
    item = create_listing_request(test_offer_listing.id, third_user)
    item = start_request_chat(test_offer_listing.id, item.pk, other_user)
    for u in (other_user, third_user):
        decide_request(
            test_offer_listing.id, item.pk, u,
            agree=True, decision_round=item.decision_round,
        )
    return test_offer_listing

@pytest.fixture
def test_chat(test_user, other_user):
    """Plain chat between test_user and other_user, no listing involved"""
    return create_chat(test_user, other_user)


@pytest.fixture
def test_chat_with_incoming_message(test_chat, other_user):
    send_message(test_chat, other_user, "Hello from the other user")
    return test_chat

@pytest.fixture
def superuser(django_user_model):
    return django_user_model.objects.create_superuser(
        username="seladmin@unomaha.edu",
        email="seladmin@unomaha.edu",
        password="T3stp@ssword4SelAdmin",
    )


@pytest.fixture
def staff_user(django_user_model):
    """Staff member with no model permissions, so they can log into admin but not see reports"""
    return django_user_model.objects.create_user(
        username="selstaff@unomaha.edu",
        email="selstaff@unomaha.edu",
        password="T3stp@ssword4SelStaff",
        is_staff=True,
    )


@pytest.fixture
def test_report(test_user, other_user):
    return UserReport.objects.create(
        reporter=test_user,
        reported_user=other_user,
        category="harassment",
        description="Selenium test report description",
    )


@pytest.fixture
def logged_in_admin_browser(browser, live_server, superuser):
    browser.get(live_server.url + reverse('admin:login'))
    browser.find_element(By.NAME, "username").send_keys(superuser.username)
    browser.find_element(By.NAME, "password").send_keys("T3stp@ssword4SelAdmin")
    browser.find_element(By.CSS_SELECTOR, "input[type='submit']").click()

    WebDriverWait(browser, 5).until(EC.none_of(EC.url_contains('/admin/login/')))

    return browser

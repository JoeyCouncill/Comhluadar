import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support.select import Select
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from django.urls import reverse
from services.models import *
from services.engagements import *
from accounts.models import UserBlock, UserReport
from messaging.models import Message
from messaging.services import send_message


class TestBlockAccount:
    """
    Tests for blocking functionality
    """

    def test_block_user_from_profile(self, logged_in_browser, live_server, test_user, other_user):
        """
        Blocking from a profile creates the block and swaps the button to Unblock
        """
        logged_in_browser.get(live_server.url + reverse('user_profile', args=[other_user.pk]))

        logged_in_browser.find_element(By.ID, "block-user-button").click()
        WebDriverWait(logged_in_browser, 5).until(EC.alert_is_present()).accept()

        WebDriverWait(logged_in_browser, 5).until(
            EC.visibility_of_element_located((By.ID, "unblock-user-button"))
        )
        assert "User blocked successfully." in logged_in_browser.find_element(By.ID, "profile-action-messages").text
        assert UserBlock.objects.filter(blocker=test_user, blocked=other_user).exists()

    def test_block_confirm_dismissed_does_nothing(self, logged_in_browser, live_server, test_user, other_user):
        """
        Cancelling the confirm dialog does not block the user
        """
        logged_in_browser.get(live_server.url + reverse('user_profile', args=[other_user.pk]))

        logged_in_browser.find_element(By.ID, "block-user-button").click()
        WebDriverWait(logged_in_browser, 5).until(EC.alert_is_present()).dismiss()

        assert logged_in_browser.find_elements(By.ID, "block-user-button")
        assert not UserBlock.objects.filter(blocker=test_user, blocked=other_user).exists()

    def test_unblock_user_from_profile(self, logged_in_browser, live_server, test_user, other_user):
        """
        Unblocking removes the block and swaps the button back to Block
        """
        UserBlock.objects.create(blocker=test_user, blocked=other_user)
        logged_in_browser.get(live_server.url + reverse('user_profile', args=[other_user.pk]))

        logged_in_browser.find_element(By.ID, "unblock-user-button").click()

        WebDriverWait(logged_in_browser, 5).until(
            EC.visibility_of_element_located((By.ID, "block-user-button"))
        )
        assert "User unblocked successfully." in logged_in_browser.find_element(By.ID, "profile-action-messages").text
        assert not UserBlock.objects.filter(blocker=test_user, blocked=other_user).exists()

    def test_cannot_block_self(self, logged_in_browser, live_server, test_user, other_user):
        """
        Your own profile has no block button, and a direct POST to block yourself creates nothing
        """
        logged_in_browser.get(live_server.url + reverse('user_profile', args=[test_user.pk]))
        assert not logged_in_browser.find_elements(By.ID, "block-user-button")

        # another user's profile has a form with a CSRF token, which sets the cookie
        logged_in_browser.get(live_server.url + reverse('user_profile', args=[other_user.pk]))
        token = logged_in_browser.get_cookie('csrftoken')['value']
        logged_in_browser.execute_async_script("""
            const done = arguments[arguments.length - 1];
            fetch(arguments[0], {method: 'POST', headers: {'X-CSRFToken': arguments[1]}})
                .then(r => done(r.status));
        """, reverse('block_user', args=[test_user.pk]), token)

        assert not UserBlock.objects.filter(blocker=test_user).exists()

    @pytest.mark.parametrize("user_is_blocker", [True, False], ids=["you_blocked_them", "they_blocked_you"])
    def test_blocked_pair_cannot_request_engagement(
            self, logged_in_browser, live_server, test_offer_listing, test_user, other_user, user_is_blocker):
        """
        A block in either direction stops engagement requests on the other person's listing
        """
        blocker, blocked = (test_user, other_user) if user_is_blocker else (other_user, test_user)
        UserBlock.objects.create(blocker=blocker, blocked=blocked)

        logged_in_browser.get(live_server.url + reverse('listing_detail', args=[test_offer_listing.id]))
        logged_in_browser.find_element(
            By.CSS_SELECTOR, "form[action$='/engagement-requests/'] button[type='submit']"
        ).click()

        WebDriverWait(logged_in_browser, 5).until(
            EC.text_to_be_present_in_element((By.TAG_NAME, "body"), "This one's not yours to open")
        )
        assert not ListingRequest.objects.filter(listing=test_offer_listing, requester=test_user).exists()

    def test_blocked_author_cannot_start_chat(
            self, logged_in_browser, live_server, test_own_listing, test_user, other_user):
        """
        An author can not start a chat with a requester they have blocked
        """
        item = create_listing_request(test_own_listing.id, other_user)
        UserBlock.objects.create(blocker=test_user, blocked=other_user)

        logged_in_browser.get(live_server.url + reverse(
            'engagement_request_detail', args=[test_own_listing.id, item.pk]
        ))
        logged_in_browser.find_element(By.XPATH, "//button[normalize-space()='Start chat']").click()

        WebDriverWait(logged_in_browser, 5).until(
            EC.text_to_be_present_in_element((By.TAG_NAME, "body"), "This one's not yours to open")
        )
        item.refresh_from_db()
        assert item.chat_id is None

    def test_existing_chat_preserved_after_block(
            self, logged_in_browser, live_server, test_chat_with_incoming_message, test_user, other_user):
        """
        Blocking does not delete the existing chat or hide its history
        """
        UserBlock.objects.create(blocker=test_user, blocked=other_user)

        logged_in_browser.get(live_server.url + reverse('inbox'))
        assert logged_in_browser.find_elements(By.CSS_SELECTOR, f"a[href$='/{test_chat_with_incoming_message.pk}/']")

        logged_in_browser.get(live_server.url + reverse('chat_detail', args=[test_chat_with_incoming_message.pk]))
        assert "Hello from the other user" in logged_in_browser.page_source

    def test_cannot_send_message_after_block(self, logged_in_browser, live_server, test_chat, test_user, other_user):
        """
        Sending in an existing chat is denied after a block, and nothing is saved
        """
        UserBlock.objects.create(blocker=test_user, blocked=other_user)
        logged_in_browser.get(live_server.url + reverse('chat_detail', args=[test_chat.pk]))

        logged_in_browser.find_element(By.NAME, "body").send_keys("This should not send")
        logged_in_browser.find_element(By.XPATH, "//button[normalize-space()='Send']").click()

        WebDriverWait(logged_in_browser, 5).until(
            EC.text_to_be_present_in_element((By.TAG_NAME, "body"), "This one's not yours to open")
        )
        assert Message.objects.filter(chat=test_chat).count() == 0

    def test_cannot_agree_after_block(self, logged_in_browser, live_server, test_open_request, test_user, other_user):
        """
        Agreeing to an engagement is denied once either side has blocked the other
        """
        UserBlock.objects.create(blocker=other_user, blocked=test_user)
        logged_in_browser.get(live_server.url + reverse('chat_detail', args=[test_open_request.chat_id]))

        logged_in_browser.find_element(By.CSS_SELECTOR, "button[name='decision'][value='agree']").click()

        WebDriverWait(logged_in_browser, 5).until(
            EC.text_to_be_present_in_element((By.TAG_NAME, "body"), "This one's not yours to open")
        )
        test_open_request.refresh_from_db()
        assert test_open_request.author_agreed_at is None

    def test_can_still_decline_after_block(self, logged_in_browser, live_server, test_open_request, test_user,
                                           other_user):
        """
        Declining is still allowed after a block, so either side can back out
        """
        UserBlock.objects.create(blocker=test_user, blocked=other_user)
        logged_in_browser.get(live_server.url + reverse('chat_detail', args=[test_open_request.chat_id]))

        logged_in_browser.find_element(By.CSS_SELECTOR, "button[name='decision'][value='decline']").click()

        WebDriverWait(logged_in_browser, 5).until(
            lambda d: ListingRequest.objects.get(pk=test_open_request.pk).declined_at is not None
        )
        assert "This one's not yours to open" not in logged_in_browser.page_source

    def test_cannot_reopen_after_block(self, logged_in_browser, live_server, test_declined_request, test_user,
                                       other_user):
        """
        A declined request can not be reopened once either side has blocked the other
        """
        UserBlock.objects.create(blocker=other_user, blocked=test_user)
        logged_in_browser.get(live_server.url + reverse('chat_detail', args=[test_declined_request.chat_id]))

        logged_in_browser.find_element(By.XPATH, "//button[normalize-space()='Reopen request']").click()

        WebDriverWait(logged_in_browser, 5).until(
            EC.text_to_be_present_in_element((By.TAG_NAME, "body"), "This one's not yours to open")
        )
        assert ListingRequest.objects.get(pk=test_declined_request.pk).declined_at is not None


class TestReporting:
    """
    Selenium tests for reporting users
    """

    def test_report_button_opens_form(self, logged_in_browser, live_server, other_user):
        """
        The Report User button on another user's profile opens the report form
        """
        logged_in_browser.get(live_server.url + reverse('user_profile', args=[other_user.pk]))

        logged_in_browser.find_element(By.ID, "report-user-button").click()

        WebDriverWait(logged_in_browser, 5).until(
            EC.url_contains(reverse('report_user', args=[other_user.pk]))
        )
        assert logged_in_browser.find_elements(By.NAME, "category")
        assert logged_in_browser.find_elements(By.NAME, "description")

    def test_report_button_hidden_on_own_profile(self, logged_in_browser, live_server, test_user):
        """
        There is no report button on your own profile
        """
        logged_in_browser.get(live_server.url + reverse('user_profile', args=[test_user.pk]))

        assert not logged_in_browser.find_elements(By.ID, "report-user-button")

    def test_submit_valid_report(self, logged_in_browser, live_server, test_user, other_user):
        """
        A valid report is saved with the right users, and the reporter returns to the profile with a success message
        """
        logged_in_browser.get(live_server.url + reverse('report_user', args=[other_user.pk]))

        Select(logged_in_browser.find_element(By.NAME, "category")).select_by_index(1)
        logged_in_browser.find_element(By.NAME, "description").send_keys("Selenium test report description")

        logged_in_browser.find_element(By.XPATH, "//button[normalize-space()='Submit Report']").click()

        WebDriverWait(logged_in_browser, 5).until(
            EC.text_to_be_present_in_element(
                (By.ID, "profile-action-messages"),
                "Your report has been submitted for review.",
            )
        )
        assert "Your report has been submitted for review." in logged_in_browser.find_element(
            By.ID, "profile-action-messages"
        ).text

        report = UserReport.objects.get(reporter=test_user, reported_user=other_user)
        assert report.description == "Selenium test report description"

    def test_submit_empty_report_shows_errors(self, logged_in_browser, live_server, test_user, other_user):
        """
        An empty report stays on the form, shows errors, and saves nothing
        """
        logged_in_browser.get(live_server.url + reverse('report_user', args=[other_user.pk]))

        logged_in_browser.execute_script("document.querySelector('main form').setAttribute('novalidate', '')")
        old_body = logged_in_browser.find_element(By.TAG_NAME, "body")
        logged_in_browser.find_element(By.XPATH, "//button[normalize-space()='Submit Report']").click()
        WebDriverWait(logged_in_browser, 5).until(EC.staleness_of(old_body))

        assert logged_in_browser.find_elements(By.CSS_SELECTOR, ".errorlist")
        assert "This field is required." in logged_in_browser.page_source
        assert reverse('report_user', args=[other_user.pk]) in logged_in_browser.current_url
        assert not UserReport.objects.filter(reporter=test_user).exists()
        assert "This field is required." in logged_in_browser.page_source

    def test_whitespace_only_description_is_rejected(self, logged_in_browser, live_server, test_user, other_user):
        """
        A description of only spaces is rejected with the custom error and saves nothing
        """
        logged_in_browser.get(live_server.url + reverse('report_user', args=[other_user.pk]))

        Select(logged_in_browser.find_element(By.NAME, "category")).select_by_index(1)
        logged_in_browser.find_element(By.NAME, "description").send_keys("     ")

        old_body = logged_in_browser.find_element(By.TAG_NAME, "body")
        logged_in_browser.find_element(By.XPATH, "//button[normalize-space()='Submit Report']").click()
        WebDriverWait(logged_in_browser, 5).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, ".errorlist"))
        )

        assert "This field is required." in logged_in_browser.page_source
        assert not UserReport.objects.filter(reporter=test_user).exists()

    def test_cancel_report_returns_to_profile(self, logged_in_browser, live_server, test_user, other_user):
        """
        Cancel goes back to the profile and saves nothing
        """
        logged_in_browser.get(live_server.url + reverse('report_user', args=[other_user.pk]))
        logged_in_browser.find_element(By.NAME, "description").send_keys("Should not be saved")

        logged_in_browser.find_element(By.LINK_TEXT, "Cancel").click()

        WebDriverWait(logged_in_browser, 5).until(
            EC.url_contains(reverse('user_profile', args=[other_user.pk]))
        )
        assert not UserReport.objects.filter(reporter=test_user).exists()

    def test_cannot_report_self(self, logged_in_browser, live_server, test_user):
        """
        Opening the report page for yourself redirects away and shows no form
        """
        logged_in_browser.get(live_server.url + reverse('report_user', args=[test_user.pk]))

        WebDriverWait(logged_in_browser, 5).until(
            EC.url_contains(reverse('account_summary'))
        )
        assert not logged_in_browser.find_elements(By.NAME, "category")
        assert not UserReport.objects.filter(reporter=test_user).exists()

    def test_report_nonexistent_user_shows_404(self, logged_in_browser, live_server):
        """
        Reporting a user that doesn't exist gives the 404 page
        """
        logged_in_browser.get(live_server.url + reverse('report_user', args=[999999]))

        assert "Looks like this page wandered off" in logged_in_browser.page_source

    def test_anonymous_user_redirected_to_login(self, browser, live_server, other_user):
        """
        A logged out user is sent to the login page instead of seeing the report form
        """
        browser.get(live_server.url + reverse('report_user', args=[other_user.pk]))

        WebDriverWait(browser, 5).until(EC.url_contains('/user_login/'))
        assert not browser.find_elements(By.NAME, "category")

class TestAdmin:
    """
    Selenium tests for moderators reviewing user reports in Django admin
    """

    def test_superuser_sees_report_in_changelist(self, logged_in_admin_browser, live_server, test_report, test_user,
                                                 other_user):
        """
        A report shows up in the admin list with the right reporter, reported user, and category
        """
        logged_in_admin_browser.get(live_server.url + reverse('admin:accounts_userreport_changelist'))

        row = logged_in_admin_browser.find_element(By.CSS_SELECTOR, "#result_list tbody tr")
        assert test_user.username in row.text
        assert other_user.username in row.text
        assert "Harassment or Bullying" in row.text

    def test_submitted_report_appears_in_admin(self, logged_in_browser, live_server, other_user, superuser):
        """
        A report submitted through the real form is visible to a moderator in admin
        """
        logged_in_browser.get(live_server.url + reverse('report_user', args=[other_user.pk]))
        Select(logged_in_browser.find_element(By.NAME, "category")).select_by_value("spam")
        logged_in_browser.find_element(By.NAME, "description").send_keys("Selenium end to end report")
        logged_in_browser.find_element(By.XPATH, "//button[normalize-space()='Submit Report']").click()
        WebDriverWait(logged_in_browser, 5).until(
            EC.text_to_be_present_in_element(
                (By.ID, "profile-action-messages"),
                "Your report has been submitted for review.",
            )
        )

        # switch from the regular user to the moderator in the same browser
        logged_in_browser.delete_all_cookies()
        logged_in_browser.get(live_server.url + reverse('admin:login'))
        logged_in_browser.find_element(By.NAME, "username").send_keys(superuser.username)
        logged_in_browser.find_element(By.NAME, "password").send_keys("T3stp@ssword4SelAdmin")
        logged_in_browser.find_element(By.CSS_SELECTOR, "input[type='submit']").click()
        WebDriverWait(logged_in_browser, 5).until(EC.none_of(EC.url_contains('/admin/login/')))

        logged_in_browser.get(live_server.url + reverse('admin:accounts_userreport_changelist'))
        row = logged_in_browser.find_element(By.CSS_SELECTOR, "#result_list tbody tr")
        assert "Spam or Scams" in row.text

    def test_report_fields_are_read_only_but_status_is_editable(self, logged_in_admin_browser, live_server,
                                                                test_report):
        """
        A moderator can read the report details but only change its status
        """
        logged_in_admin_browser.get(
            live_server.url + reverse('admin:accounts_userreport_change', args=[test_report.pk])
        )

        assert "Selenium test report description" in logged_in_admin_browser.page_source
        assert not logged_in_admin_browser.find_elements(By.NAME, "description")
        assert not logged_in_admin_browser.find_elements(By.NAME, "category")
        assert logged_in_admin_browser.find_elements(By.NAME, "status")

    def test_moderator_can_change_report_status(self, logged_in_admin_browser, live_server, test_report):
        """
        Changing the status in admin and saving updates the report
        """
        original_status = test_report.status
        logged_in_admin_browser.get(
            live_server.url + reverse('admin:accounts_userreport_change', args=[test_report.pk])
        )

        status = Select(logged_in_admin_browser.find_element(By.NAME, "status"))
        new_value = next(
            o.get_attribute("value") for o in status.options if o.get_attribute("value") != original_status)
        status.select_by_value(new_value)
        logged_in_admin_browser.find_element(By.NAME, "_save").click()

        WebDriverWait(logged_in_admin_browser, 5).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, ".messagelist .success"))
        )
        test_report.refresh_from_db()
        assert test_report.status == new_value

    def test_regular_user_cannot_access_admin(self, logged_in_browser, live_server, test_report):
        """
        A logged in non-staff user is sent to the admin login instead of seeing reports
        """
        logged_in_browser.get(live_server.url + reverse('admin:accounts_userreport_changelist'))

        WebDriverWait(logged_in_browser, 5).until(EC.url_contains('/admin/login/'))
        assert not logged_in_browser.find_elements(By.ID, "result_list")

    def test_anonymous_user_cannot_access_admin(self, browser, live_server, test_report):
        """
        A logged out user is sent to the admin login instead of seeing reports
        """
        browser.get(live_server.url + reverse('admin:accounts_userreport_changelist'))

        WebDriverWait(browser, 5).until(EC.url_contains('/user_login/'))
        assert not browser.find_elements(By.ID, "result_list")

    def test_staff_without_permissions_cannot_view_reports(self, browser, live_server, staff_user, test_report):
        """
        A staff member with no report permissions can log in but gets denied on the reports list
        """
        browser.get(live_server.url + reverse('admin:login'))
        browser.find_element(By.NAME, "username").send_keys(staff_user.username)
        browser.find_element(By.NAME, "password").send_keys("T3stp@ssword4SelStaff")
        browser.find_element(By.CSS_SELECTOR, "input[type='submit']").click()
        WebDriverWait(browser, 5).until(EC.none_of(EC.url_contains('/admin/login/')))

        browser.get(live_server.url + reverse('admin:accounts_userreport_changelist'))

        assert "This one's not yours to open" in browser.page_source
        assert not browser.find_elements(By.ID, "result_list")
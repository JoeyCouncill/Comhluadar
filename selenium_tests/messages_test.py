from selenium.webdriver.common.by import By
from messaging.models import *
from messaging.services import *
from django.urls import reverse
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC

class TestInbox:
    """
    Tests for User Inbox page.
    """
    def test_inbox_access_attempt_not_logged_in(self, browser, live_server) -> None:
        """
        Attempting to access the inbox page directly while not logged in redirects to log in page.
        """
        browser.get(live_server.url + '/inbox/')

        assert '/user_login/' in browser.current_url

    def test_inbox_empty_state(self, logged_in_browser, live_server):
        """
        A user with no chats sees the empty inbox message
        """
        logged_in_browser.get(live_server.url + reverse('inbox'))

        assert "No conversations yet." in logged_in_browser.page_source

    def test_inbox_lists_chat_with_other_participant(self, logged_in_browser, live_server, test_chat, other_user):
        """
        The chat shows the other participant's name and not the logged-in user's
        """
        logged_in_browser.get(live_server.url + reverse('inbox'))

        chat_link = logged_in_browser.find_element(By.CSS_SELECTOR, f"a[href$='/{test_chat.pk}/']")
        names = [s.text for s in chat_link.find_elements(By.CSS_SELECTOR, "span:not(.badge)")]
        assert names == [other_user.profile.display_name]

    def test_unread_badge_shows_then_clears_after_opening(self, logged_in_browser, live_server, test_chat_with_incoming_message, test_user):
        """
        A chat with an unseen message shows the Unread badge, and opening the chat clears it
        """
        chat = test_chat_with_incoming_message
        logged_in_browser.get(live_server.url + reverse('inbox'))
        assert logged_in_browser.find_elements(By.CSS_SELECTOR, ".badge.bg-primary")

        logged_in_browser.get(live_server.url + reverse('chat_detail', args=[chat.pk]))
        WebDriverWait(logged_in_browser, 5).until(
            lambda d: not UnreadChat.objects.filter(user=test_user, chat=chat).exists()
        )

        logged_in_browser.get(live_server.url + reverse('inbox'))
        assert not logged_in_browser.find_elements(By.CSS_SELECTOR, ".badge.bg-primary")

class TestChat:
    """
    Selenium tests for the chat detail page
    """

    def test_send_message_appears_as_you(self, logged_in_browser, live_server, test_chat):
        """
        A sent message is saved and shown in the thread labeled "You"
        """
        logged_in_browser.get(live_server.url + reverse('chat_detail', args=[test_chat.pk]))

        logged_in_browser.find_element(By.NAME, "body").send_keys("My selenium message")
        logged_in_browser.find_element(By.XPATH, "//button[normalize-space()='Send']").click()

        WebDriverWait(logged_in_browser, 5).until(
            EC.text_to_be_present_in_element((By.TAG_NAME, "body"), "My selenium message")
        )
        message = logged_in_browser.find_element(By.TAG_NAME, "article")
        assert message.text.startswith("You")
        assert Message.objects.filter(chat=test_chat, body="My selenium message").count() == 1

    def test_incoming_message_shows_sender_name(
            self, logged_in_browser, live_server, test_chat_with_incoming_message, other_user):
        """
        A message from the other participant is labeled with their display name
        """
        logged_in_browser.get(live_server.url + reverse('chat_detail', args=[test_chat_with_incoming_message.pk]))

        message = logged_in_browser.find_element(By.TAG_NAME, "article")
        assert message.text.startswith(other_user.profile.display_name)
        assert "Hello from the other user" in message.text

    def test_empty_message_is_rejected(self, logged_in_browser, live_server, test_chat):
        """
        Submitting an empty message saves nothing and shows a form error
        """
        logged_in_browser.get(live_server.url + reverse('chat_detail', args=[test_chat.pk]))

        # bypass HTML5 "required" so the server-side validation is what gets tested
        logged_in_browser.execute_script(
            "document.querySelector('form[data-chat-seen-url]').setAttribute('novalidate', '')"
        )
        old_body = logged_in_browser.find_element(By.TAG_NAME, "body")
        logged_in_browser.find_element(By.XPATH, "//button[normalize-space()='Send']").click()
        WebDriverWait(logged_in_browser, 5).until(EC.staleness_of(old_body))

        assert logged_in_browser.find_elements(By.CSS_SELECTOR, ".errorlist")
        assert Message.objects.filter(chat=test_chat).count() == 0

    def test_non_participant_cannot_open_chat(self, logged_in_browser, live_server, other_user, third_user):
        """
        A user who is not in a chat gets the 404 page
        """
        chat = create_chat(other_user, third_user)

        logged_in_browser.get(live_server.url + reverse('chat_detail', args=[chat.pk]))

        assert "Looks like this page wandered off" in logged_in_browser.page_source

    def test_listing_context_only_on_engagement_chats(
            self, logged_in_browser, live_server, test_chat, test_open_request):
        """
        Engagement chats show the listing block at the top, plain chats do not
        """
        logged_in_browser.get(live_server.url + reverse('chat_detail', args=[test_open_request.chat_id]))
        assert logged_in_browser.find_elements(By.ID, "chat-listing-title")

        logged_in_browser.get(live_server.url + reverse('chat_detail', args=[test_chat.pk]))
        assert not logged_in_browser.find_elements(By.ID, "chat-listing-title")
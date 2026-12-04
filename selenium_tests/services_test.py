from selenium.webdriver.common.by import By
from django.urls import reverse
from django.utils import timezone
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from datetime import date, timedelta
from selenium.webdriver.common.action_chains import ActionChains
from urllib.parse import quote
from services.models import *
from services.engagements import *
import pytest


class TestBrowselistings:
    """
    Tests for Browse listings page.
    """
    def test_browse_listings_access_attempt_not_logged_in(self, browser, live_server) -> None:
        """
        Attempting to access the 'browse listings' page directly while not logged in redirects to log in page.
        """
        browser.get(live_server.url + '/all_listings_view/')
        assert '/user_login/' in browser.current_url

    def test_browse_listings_loads_logged_in(self, logged_in_browser, live_server):
        """
        Attempting to access the 'browse listings' page directly while logged in loads the page.
        """
        logged_in_browser.get(live_server.url + '/all_listings_view/')
        assert '/user_login/' not in logged_in_browser.current_url
        assert logged_in_browser.find_element(By.TAG_NAME, "h1").text == "View All Listings"

    def test_empty_listings_page(self, logged_in_browser, live_server) -> None:
        """
        The 'browse listings' page displays a 'no listings found' message if no listings are available.
        """
        logged_in_browser.get(live_server.url + '/all_listings_view/')
        assert 'No matching listings found.' in logged_in_browser.page_source

    def test_listing_displayed(self, logged_in_browser, live_server, test_offer_listing) -> None:
        """
        Page displays posts if they exist in the database.
        """
        logged_in_browser.get(live_server.url + '/all_listings_view/')
        assert 'Selenium Test Offer Listing' in logged_in_browser.page_source
        assert 'Offering a service' in logged_in_browser.page_source
        assert 'seltestuser' in logged_in_browser.page_source

    @pytest.mark.parametrize("type_value, shown, hidden", [
        ("offer", ["Selenium Test Offer Listing"], ["Selenium Test Request Listing"]),
        ("request", ["Selenium Test Request Listing"], ["Selenium Test Offer Listing"]),
        ("", ["Selenium Test Offer Listing", "Selenium Test Request Listing"], [])
    ])
    def test_type_filter(self, logged_in_browser, live_server, test_offer_listing, test_request_listing, type_value, shown, hidden) -> None:
        """
        Page displays the correct post type (All/Offer/Request) when filtered by listing type.
        """
        logged_in_browser.get(live_server.url + f'/all_listings_view/?type={type_value}')
        for i in shown:
            assert i in logged_in_browser.page_source
        for j in hidden:
            assert j not in logged_in_browser.page_source

    @pytest.mark.parametrize("cat_value, shown, hidden", [
        ("Tutoring", ["Selenium Test Offer Listing"], ["Selenium Test Request Listing"]),
        ("General Labor", ["Selenium Test Request Listing"], ["Selenium Test Offer Listing"]),
        ("", ["Selenium Test Offer Listing", "Selenium Test Request Listing"], [])
    ])
    def test_category_filter(self, logged_in_browser, live_server, test_offer_listing, test_request_listing, cat_value, shown, hidden) -> None:
        """
        Page displays relevant posts when filtered by category.
        """
        logged_in_browser.get(live_server.url + f'/all_listings_view/?category={quote(cat_value)}')
        for i in shown:
            assert i in logged_in_browser.page_source
        for j in hidden:
            assert j not in logged_in_browser.page_source

    def test_search_no_match(self, logged_in_browser, live_server, test_offer_listing) -> None:
        """
        Page displays a 'no matching listings' message if no posts match a submitted search.
        """
        logged_in_browser.get(live_server.url + f'/all_listings_view/?search=aintthatjusttheway')
        assert "No matching listings found." in logged_in_browser.page_source

    @pytest.mark.parametrize("search_term, shown, hidden", [
        ("Selenium", ["Selenium Test Offer Listing", "Selenium Test Request Listing"], []),
        ("Offer Test Description", ["Selenium Test Offer Listing"], ["Selenium Test Request Listing"]),
        ("Tutoring", ["Selenium Test Offer Listing"], ["Selenium Test Request Listing"]),
        ("tutoring", ["Selenium Test Offer Listing"], ["Selenium Test Request Listing"]),
    ])
    def test_search(self, logged_in_browser, live_server, test_offer_listing, test_request_listing, search_term, shown, hidden) -> None:
        """
        Page displays matching listings when a keyword search is performed. Tests for matches in listing title, description,
        and category as well as upper/lower case sensitivity.
        """
        logged_in_browser.get(live_server.url + f'/all_listings_view/?search={quote(search_term)}')
        for i in shown:
            assert i in logged_in_browser.page_source
        for j in hidden:
            assert j not in logged_in_browser.page_source

    @pytest.mark.parametrize("sort_value, expected_order", [
        ("posted_new", ["Selenium Test Request Listing", "Selenium Test Offer Listing"]),
        ("posted_old", ["Selenium Test Offer Listing", "Selenium Test Request Listing"]),
        ("service_soon", ["Selenium Test Request Listing", "Selenium Test Offer Listing"]),
        ("service_late", ["Selenium Test Offer Listing", "Selenium Test Request Listing"]),
    ])
    def test_sort_listings(self, logged_in_browser, live_server, test_offer_listing, test_request_listing, sort_value, expected_order) -> None:
        """
        'browse listings' page orders listings correctly for each sort option.
        """
        Listing.objects.filter(pk=test_offer_listing.pk).update(created_at=timezone.now())
        Listing.objects.filter(pk=test_request_listing.pk).update(created_at=timezone.now() + timedelta(days=1))

        logged_in_browser.get(live_server.url + f'/all_listings_view/?sort={sort_value}')
        listing_titles = []
        for title in logged_in_browser.find_elements(By.CLASS_NAME, "card-title"):
            listing_titles.append(title.text)
        assert listing_titles == expected_order

    def test_view_button_opens_detail(self, logged_in_browser, live_server, test_offer_listing) -> None:
        """
        Clicking 'View' on a listing opens that listing's detail page.
        """
        logged_in_browser.get(live_server.url + '/all_listings_view/')
        logged_in_browser.find_element(By.LINK_TEXT, "View").click()

        assert str(test_offer_listing.pk) in logged_in_browser.current_url
        assert 'Selenium Test Offer Listing' in logged_in_browser.page_source
        assert 'Offer Test Description' in logged_in_browser.page_source

    def test_pagination(self, logged_in_browser, live_server, test_user) -> None:
        """
        Page shows 12 listings per page, and the Next/Previous links move between pages.
        """
        Listing.objects.bulk_create([
            Listing(
                author=test_user,
                title=f"Pagination Listing {i}",
                service_type="offer",
                category="Tutoring",
                date=date.today() + timedelta(days=1),
            )
            for i in range(13)
        ])

        logged_in_browser.get(live_server.url + '/all_listings_view/')
        assert len(logged_in_browser.find_elements(By.CLASS_NAME, "card")) == 12
        assert "Page 1 of 2" in logged_in_browser.page_source
        assert logged_in_browser.find_elements(By.LINK_TEXT, "Previous") == []

        next_link = logged_in_browser.find_element(By.LINK_TEXT, "Next")
        ActionChains(logged_in_browser).move_to_element(next_link).click().perform()
        assert "page=2" in logged_in_browser.current_url
        assert len(logged_in_browser.find_elements(By.CLASS_NAME, "card")) == 1
        assert "Page 2 of 2" in logged_in_browser.page_source

class TestNewlisting:
    """
    Tests for New listing page
    """
    def test_new_listing_access_attempt_not_logged_in(self, browser, live_server) -> None:
        """
        Attempting to access the 'new listing' page directly while not logged in redirects to log in page.
        """
        browser.get(live_server.url + '/services/new_listing')
        assert '/user_login/' in browser.current_url

    @pytest.mark.parametrize("service_type, category", [("offer", "Tutoring"), ("request", "General Labor"),])
    def test_create_listing(self, logged_in_browser, live_server, test_user, service_type, category):
        """
        Submitting the form saves the listing with entered values and logged-in user as 'author'.
        """
        service_date = timezone.localdate() + timedelta(days=5)
        logged_in_browser.get(live_server.url + '/services/new_listing')

        Select(logged_in_browser.find_element(By.ID, 'service_type')).select_by_value(service_type)
        logged_in_browser.find_element(By.ID, 'title').send_keys('Selenium Created Listing')
        Select(logged_in_browser.find_element(By.ID, 'category')).select_by_value(category)
        logged_in_browser.find_element(By.ID, "date").send_keys(service_date.strftime("%m%d%Y"))
        logged_in_browser.find_element(By.CSS_SELECTOR, 'form button.btn-success').click()

        alert = WebDriverWait(logged_in_browser, 5).until(EC.presence_of_element_located((By.CLASS_NAME, "alert")))
        assert 'Your listing has been saved!' in alert.text

        listing = Listing.objects.get(title='Selenium Created Listing')
        assert listing.author == test_user
        assert listing.service_type == service_type
        assert listing.category == category
        assert listing.date == service_date

    def test_created_listing_shows_on_browse_page(self, logged_in_browser, live_server) -> None:
        """
        A listing created through the form shows up on the 'browse listings' page.
        """
        logged_in_browser.get(live_server.url + '/services/new_listing')

        Select(logged_in_browser.find_element(By.ID, 'service_type')).select_by_value('offer')
        logged_in_browser.find_element(By.ID, 'title').send_keys('Selenium Created Listing')
        Select(logged_in_browser.find_element(By.ID, 'category')).select_by_value('Tutoring')
        logged_in_browser.find_element(By.ID, 'date').send_keys((timezone.localdate() + timedelta(days=5)).strftime("%m%d%Y"))
        logged_in_browser.find_element(By.CSS_SELECTOR, 'form button.btn-success').click()

        alert = WebDriverWait(logged_in_browser, 5).until(EC.presence_of_element_located((By.CLASS_NAME, "alert")))

        assert "Your listing has been saved!" in logged_in_browser.find_element(By.CLASS_NAME, "alert").text

        logged_in_browser.get(live_server.url + '/all_listings_view/')
        assert "Selenium Created Listing" in logged_in_browser.page_source

    def test_create_listing_empty_form_blocked_by_browser(self, logged_in_browser, live_server) -> None:
        """
        Attempting to save an empty form is blocked and doesn't save anything.
        """
        logged_in_browser.get(live_server.url + '/services/new_listing')
        logged_in_browser.find_element(By.CSS_SELECTOR, "form button.btn-success").click()

        assert '/services/new_listing' in logged_in_browser.current_url
        assert "Your listing has been saved!" not in logged_in_browser.page_source
        assert Listing.objects.count() == 0

class TestListingdetail:
    """
    Tests for the listing detail page.
    """
    def test_listing_detail_access_attempt_not_logged_in(self, browser, live_server, test_offer_listing) -> None:
        """
        Accessing a listing detail page while not logged in redirects to the login page.
        """
        browser.get(live_server.url + reverse('listing_detail', args=[test_offer_listing.pk]))
        assert '/user_login/' in browser.current_url

    def test_listing_details_load(self, logged_in_browser, live_server, test_offer_listing, other_user) -> None:
        """
        Detail page displays the listing's title, type, category, description, service date, and author.
        """
        logged_in_browser.get(live_server.url + reverse('listing_detail', args=[test_offer_listing.pk]))
        d = test_offer_listing.date
        assert f"{d:%B} {d.day}, {d.year}" in logged_in_browser.page_source
        assert logged_in_browser.find_element(By.TAG_NAME, "h1").text == "Selenium Test Offer Listing"
        assert "Offering a service" in logged_in_browser.page_source
        assert "Tutoring" in logged_in_browser.page_source
        posted_by = logged_in_browser.find_element(By.XPATH, "//p[strong[normalize-space()='Posted by:']]")
        assert other_user.profile.display_name in posted_by.text

    def test_listing_detail_back_button(self, logged_in_browser, live_server, test_offer_listing, test_user) -> None:
        """
        Back button returns to the page the user came from.
        """
        Listing.objects.bulk_create([
            Listing(
                author=test_user,
                title=f"Pagination Listing {i}",
                service_type="offer",
                category="Tutoring",
                date=date.today() + timedelta(days=1),
            )
            for i in range(13)
        ])

        logged_in_browser.get(live_server.url + '/all_listings_view/?page=2')
        logged_in_browser.find_element(By.LINK_TEXT, "View").click()
        logged_in_browser.find_element(By.LINK_TEXT, "Back").click()

        WebDriverWait(logged_in_browser, 5).until(EC.url_contains('page=2'))
        assert "Page 2 of 2" in logged_in_browser.page_source

    def test_detail_nonexistent_listing(self, logged_in_browser, live_server) -> None:
        """
        Attempting to navigate directly to a listing detail page that doesn't exist gives a 404 page.
        """
        logged_in_browser.get(live_server.url + reverse('listing_detail', args=[99999]))
        assert "Looks like this page wandered off" in logged_in_browser.page_source

    def test_non_author_cannot_see_author_controls(self, logged_in_browser, live_server, test_offer_listing) -> None:
        """
        On someone else's listing: Edit, Delete, and the engagement requests section are not shown.
        """
        logged_in_browser.get(live_server.url + reverse('listing_detail', args=[test_offer_listing.pk]))
        assert not logged_in_browser.find_elements(By.ID, 'edit-listing-button')
        assert not logged_in_browser.find_elements(By.ID, 'delete-listing-button')
        assert "Engagement requests" not in logged_in_browser.page_source

    def test_author_does_not_see_request_button(self, logged_in_browser, live_server, test_own_listing) -> None:
        """
        On your own listing: 'Request engagement' is not shown, and the engagement requests section shows its empty state.
        """
        logged_in_browser.get(live_server.url + reverse('listing_detail', args=[test_own_listing.pk]))
        assert not logged_in_browser.find_elements(By.XPATH, "//button[normalize-space()='Request engagement']")
        assert "No engagement requests yet." in logged_in_browser.page_source

    def test_no_reviews_message(self, logged_in_browser, live_server, test_offer_listing) -> None:
        """
        A listing with no reviews shows the empty-state message.
        """
        logged_in_browser.get(live_server.url + reverse('listing_detail', args=[test_offer_listing.pk]))
        assert logged_in_browser.find_element(By.ID, 'no-listing-reviews-message').is_displayed()

    def test_posted_by_link_goes_to_author_profile(self, logged_in_browser, live_server, test_offer_listing,
                                                   other_user) -> None:
        """
        The 'Posted by' link goes to the author's profile.
        """
        logged_in_browser.get(live_server.url + reverse('listing_detail', args=[test_offer_listing.pk]))
        logged_in_browser.find_element(By.LINK_TEXT, other_user.profile.display_name).click()
        assert logged_in_browser.current_url.endswith(reverse('user_profile', args=[other_user.pk]))

    def test_request_button_form_targets_request_engagement(self, logged_in_browser, live_server,
                                                            test_offer_listing) -> None:
        """
        The 'Request engagement' button submits to this listing's request endpoint.
        """
        logged_in_browser.get(live_server.url + reverse('listing_detail', args=[test_offer_listing.pk]))
        button = logged_in_browser.find_element(By.XPATH, "//button[normalize-space()='Request engagement']")
        form = button.find_element(By.XPATH, "./ancestor::form")
        assert form.get_attribute('action').endswith(reverse('request_engagement', args=[test_offer_listing.pk]))

    def test_edit_button_goes_to_edit_page(self, logged_in_browser, live_server, test_own_listing) -> None:
        """
        The Edit button opens this listing's edit page and carries a 'next' param back to the detail page.
        """
        logged_in_browser.get(live_server.url + reverse('listing_detail', args=[test_own_listing.pk]))
        logged_in_browser.find_element(By.ID, 'edit-listing-button').click()
        assert reverse('edit_listing', args=[test_own_listing.pk]) in logged_in_browser.current_url
        assert 'next=' in logged_in_browser.current_url

    def test_delete_button_form_targets_delete_listing(self, logged_in_browser, live_server, test_own_listing) -> None:
        """
        The Delete button submits to this listing's delete endpoint.
        """
        logged_in_browser.get(live_server.url + reverse('listing_detail', args=[test_own_listing.pk]))
        form = logged_in_browser.find_element(By.ID, 'delete-listing-button').find_element(By.XPATH, "./ancestor::form")
        assert form.get_attribute('action').endswith(reverse('delete_listing', args=[test_own_listing.pk]))

    def test_delete_confirm_dismiss_stays_on_page(self, logged_in_browser, live_server, test_own_listing) -> None:
        """
        Dismissing the delete confirmation leaves the user on the detail page with the listing intact.
        """
        logged_in_browser.get(live_server.url + reverse('listing_detail', args=[test_own_listing.pk]))
        logged_in_browser.find_element(By.ID, 'delete-listing-button').click()
        WebDriverWait(logged_in_browser, 5).until(EC.alert_is_present())
        logged_in_browser.switch_to.alert.dismiss()
        assert reverse('listing_detail', args=[test_own_listing.pk]) in logged_in_browser.current_url
        assert Listing.objects.filter(pk=test_own_listing.pk).exists()

class TestEditListing:
    """
    Selenium tests for the Edit Listing page
    """

    def test_edit_form_prefills_existing_values(self, logged_in_browser, live_server, test_own_listing):
        """
        The edit page will prefill with accurate, existing listing values
        """
        logged_in_browser.get(live_server.url + reverse('edit_listing', args=[test_own_listing.id]))

        assert logged_in_browser.find_element(By.NAME, "title").get_attribute("value") == test_own_listing.title
        assert logged_in_browser.find_element(By.NAME, "description").get_attribute("value") == test_own_listing.description
        assert Select(logged_in_browser.find_element(By.NAME, "category")).first_selected_option.get_attribute(
            "value") == test_own_listing.category

    def test_edit_listing_saves_changes(self, logged_in_browser, live_server, test_own_listing):
        """
        Updating listing values accurately saves new information to database
        """
        logged_in_browser.get(live_server.url + reverse('edit_listing', args=[test_own_listing.id]))

        title = logged_in_browser.find_element(By.NAME, "title")
        title.clear()
        title.send_keys("Edited Selenium Title")

        desc = logged_in_browser.find_element(By.NAME, "description")
        desc.clear()
        desc.send_keys("Edited description")

        Select(logged_in_browser.find_element(By.NAME, "category")).select_by_value("Specialized Labor")

        logged_in_browser.find_element(By.ID, "save-listing-button").click()
        WebDriverWait(logged_in_browser, 5).until(EC.none_of(EC.url_contains('/edit')))

        test_own_listing.refresh_from_db()
        assert test_own_listing.title == "Edited Selenium Title"
        assert test_own_listing.description == "Edited description"
        assert test_own_listing.category == "Specialized Labor"

    def test_cancel_edit_discards_changes(self, logged_in_browser, live_server, test_own_listing):
        """
        Cancelling edit form retains original information and discards changes
        """
        original_title = test_own_listing.title
        logged_in_browser.get(live_server.url + reverse('edit_listing', args=[test_own_listing.id]))

        title = logged_in_browser.find_element(By.NAME, "title")
        title.clear()
        title.send_keys("Should Not Be Saved")

        logged_in_browser.find_element(By.ID, "cancel-edit-button").click()
        WebDriverWait(logged_in_browser, 5).until(EC.none_of(EC.url_contains('/edit')))

        test_own_listing.refresh_from_db()
        assert test_own_listing.title == original_title

    def test_edit_with_blank_title_shows_error(self, logged_in_browser, live_server, test_own_listing):
        """
        A user can not save changes with a blank listing title
        """
        original_title = test_own_listing.title
        logged_in_browser.get(live_server.url + reverse('edit_listing', args=[test_own_listing.id]))

        logged_in_browser.execute_script("document.getElementById('edit-listing-form').setAttribute('novalidate', '')")
        logged_in_browser.find_element(By.NAME, "title").clear()
        logged_in_browser.find_element(By.ID, "save-listing-button").click()

        error = WebDriverWait(logged_in_browser, 5).until(
            EC.visibility_of_element_located((By.CSS_SELECTOR, ".text-danger"))
        )
        assert "required" in error.text.lower()
        assert "/edit" in logged_in_browser.current_url

        test_own_listing.refresh_from_db()
        assert test_own_listing.title == original_title

    def test_cannot_edit_another_users_listing(self, logged_in_browser, live_server, test_offer_listing):
        """
        A user can not edit another users listing
        """
        logged_in_browser.get(live_server.url + reverse('edit_listing', args=[test_offer_listing.id]))

        # view does get_object_or_404 filtered by author, so the form should never render
        assert not logged_in_browser.find_elements(By.ID, "edit-listing-form")

    def test_edit_redirects_to_next_param(self, logged_in_browser, live_server, test_own_listing):
        """
        Saving changes returns user to the page they accessed the edit form from
        """
        detail = reverse('listing_detail', args=[test_own_listing.id])
        logged_in_browser.get(live_server.url + reverse('edit_listing', args=[test_own_listing.id]) + f"?next={detail}")

        logged_in_browser.find_element(By.ID, "save-listing-button").click()
        WebDriverWait(logged_in_browser, 5).until(EC.none_of(EC.url_contains('/edit')))
        assert logged_in_browser.current_url.endswith(detail)

class TestEngagementRequests:
    """
    Selenium tests for requesting, declining, and reopening engagements
    """

    def test_request_engagement_from_listing(self, logged_in_browser, live_server, test_offer_listing):
        """
        A non-author can request engagement and lands on their request page
        """
        logged_in_browser.get(live_server.url + reverse('listing_detail', args=[test_offer_listing.id]))

        logged_in_browser.find_element(
            By.CSS_SELECTOR, "form[action$='/engagement-requests/'] button[type='submit']"
        ).click()

        WebDriverWait(logged_in_browser, 5).until(
            EC.url_contains(f"/listing/{test_offer_listing.id}/engagement-requests/")
        )

        # not the author, so no "Start chat" button
        assert not logged_in_browser.find_elements(By.XPATH, "//button[normalize-space()='Start chat']")

        # listing page now shows their request instead of the request button
        logged_in_browser.get(live_server.url + reverse('listing_detail', args=[test_offer_listing.id]))
        assert logged_in_browser.find_elements(By.LINK_TEXT, "View your request")
        assert not logged_in_browser.find_elements(
            By.CSS_SELECTOR, "form[action$='/engagement-requests/']"
        )

    def test_author_cannot_request_own_listing(self, logged_in_browser, live_server, test_own_listing):
        """
        The request button is not shown on your own listing
        """
        logged_in_browser.get(live_server.url + reverse('listing_detail', args=[test_own_listing.id]))

        assert not logged_in_browser.find_elements(
            By.CSS_SELECTOR, "form[action$='/engagement-requests/']"
        )

    def test_author_sees_incoming_request(self, logged_in_browser, live_server, test_own_listing, test_open_request):
        """
        The author sees the request listed on their listing page
        """
        logged_in_browser.get(live_server.url + reverse('listing_detail', args=[test_own_listing.id]))

        assert not logged_in_browser.find_elements(By.XPATH, "//p[normalize-space()='No engagement requests yet.']")
        assert logged_in_browser.find_elements(By.LINK_TEXT, "Open chat")

    def test_single_agreement_waits_for_other_participant(self, logged_in_browser, live_server, test_open_request):
        """
        When only one participant has agreed, the page says it is waiting on the other
        """
        logged_in_browser.get(live_server.url + reverse('chat_detail', args=[test_open_request.chat_id]))

        btn = logged_in_browser.find_element(By.CSS_SELECTOR, "button[name='decision'][value='agree']")
        btn.click()
        WebDriverWait(logged_in_browser, 5).until(EC.staleness_of(btn))

        WebDriverWait(logged_in_browser, 5).until(
            lambda d: "You agreed. Waiting for the other participant." in d.page_source
        )

    def test_both_agreeing_confirms_engagement(
            self, logged_in_browser, live_server, test_own_listing, test_open_request, other_user):
        """
        Once both participants agree, the listing becomes engaged
        """
        # requester's side of the agreement, done through the service layer
        decide_request(
            test_own_listing.id, test_open_request.pk, other_user,
            agree=True, decision_round=test_open_request.decision_round,
        )

        logged_in_browser.get(live_server.url + reverse('chat_detail', args=[test_open_request.chat_id]))
        logged_in_browser.find_element(By.CSS_SELECTOR, "button[name='decision'][value='agree']").click()

        WebDriverWait(logged_in_browser, 5).until(
            lambda d: hasattr(Listing.objects.get(pk=test_own_listing.id), "engagement")
        )

    def test_decline_closes_request_and_offers_reopen(self, logged_in_browser, live_server, test_open_request):
        """
        Declining removes the decision buttons and shows the reopen button
        """
        logged_in_browser.get(live_server.url + reverse('chat_detail', args=[test_open_request.chat_id]))

        logged_in_browser.find_element(By.CSS_SELECTOR, "button[name='decision'][value='decline']").click()

        WebDriverWait(logged_in_browser, 5).until(
            EC.invisibility_of_element_located((By.CSS_SELECTOR, "button[name='decision'][value='agree']"))
        )
        assert logged_in_browser.find_elements(By.XPATH, "//button[normalize-space()='Reopen request']")

    def test_reopen_declined_request(self, logged_in_browser, live_server, test_declined_request):
        """
        A declined request can be reopened, which brings the decision buttons back
        """
        logged_in_browser.get(live_server.url + reverse('chat_detail', args=[test_declined_request.chat_id]))

        logged_in_browser.find_element(By.XPATH, "//button[normalize-space()='Reopen request']").click()

        WebDriverWait(logged_in_browser, 5).until(
            EC.visibility_of_element_located((By.CSS_SELECTOR, "button[name='decision'][value='agree']"))
        )
        assert not logged_in_browser.find_elements(By.XPATH, "//button[normalize-space()='Reopen request']")

    def test_stale_decision_round_is_rejected(self, logged_in_browser, live_server, test_open_request):
        """
        A decision submitted with an out-of-date round does not change the request
        """
        logged_in_browser.get(live_server.url + reverse('chat_detail', args=[test_open_request.chat_id]))

        logged_in_browser.execute_script(
            "document.querySelector(\"input[name='decision_round']\").value = arguments[0]",
            test_open_request.decision_round + 99,
        )
        old_body = logged_in_browser.find_element(By.TAG_NAME, "body")
        logged_in_browser.find_element(By.CSS_SELECTOR, "button[name='decision'][value='agree']").click()
        WebDriverWait(logged_in_browser, 5).until(EC.staleness_of(old_body))

        test_open_request.refresh_from_db()
        assert test_open_request.author_agreed_at is None

    def test_duplicate_request_is_blocked(self, logged_in_browser, live_server, test_offer_listing, test_user):
        """
        Posting a second request for the same listing does not create another request
        """
        logged_in_browser.get(live_server.url + reverse('listing_detail', args=[test_offer_listing.id]))
        logged_in_browser.find_element(
            By.CSS_SELECTOR, "form[action$='/engagement-requests/'] button[type='submit']"
        ).click()
        WebDriverWait(logged_in_browser, 5).until(
            EC.url_contains(f"/listing/{test_offer_listing.id}/engagement-requests/")
        )

        token = logged_in_browser.get_cookie('csrftoken')['value']
        logged_in_browser.execute_async_script("""
            const done = arguments[arguments.length - 1];
            fetch(arguments[0], {method: 'POST', headers: {'X-CSRFToken': arguments[1]}})
                .then(r => done(r.status));
        """, reverse('request_engagement', args=[test_offer_listing.id]), token)

        assert ListingRequest.objects.filter(listing=test_offer_listing, requester=test_user).count() == 1

    def test_cannot_request_engaged_listing(self, logged_in_browser, live_server, test_engaged_other_listing):
        """
        An outsider sees the confirmed-engagement notice instead of the request button
        """
        logged_in_browser.get(live_server.url + reverse('listing_detail', args=[test_engaged_other_listing.id]))

        assert "This listing has a confirmed engagement." in logged_in_browser.page_source
        assert not logged_in_browser.find_elements(
            By.CSS_SELECTOR, "form[action$='/engagement-requests/']"
        )

    def test_non_participant_cannot_open_request_or_chat(
            self, logged_in_browser, live_server, test_offer_listing, other_user, third_user):
        """
        A user who is not part of a request can not view it or its chat
        """
        item = create_listing_request(test_offer_listing.id, third_user)
        item = start_request_chat(test_offer_listing.id, item.pk, other_user)

        logged_in_browser.get(live_server.url + reverse(
            'engagement_request_detail', args=[test_offer_listing.id, item.pk]
        ))
        assert "Looks like this page wandered off" in logged_in_browser.page_source

        logged_in_browser.get(live_server.url + reverse('chat_detail', args=[item.chat_id]))
        assert "Looks like this page wandered off" in logged_in_browser.page_source

    def test_delete_button_hidden_on_engaged_listing(self, logged_in_browser, live_server, test_engaged_listing):
        """
        An engaged listing can still be edited but not deleted from its detail page
        """
        logged_in_browser.get(live_server.url + reverse('listing_detail', args=[test_engaged_listing.id]))

        assert logged_in_browser.find_elements(By.ID, "edit-listing-button")
        assert not logged_in_browser.find_elements(By.ID, "delete-listing-button")

    def test_only_decliner_can_reopen(
            self, logged_in_browser, live_server, test_own_listing, test_open_request, other_user):
        """
        If the requester declines, the author does not get a reopen button
        """
        decide_request(
            test_own_listing.id, test_open_request.pk, other_user,
            agree=False, decision_round=test_open_request.decision_round,
        )

        logged_in_browser.get(live_server.url + reverse('chat_detail', args=[test_open_request.chat_id]))

        # make sure the page actually rendered before asserting something is absent
        WebDriverWait(logged_in_browser, 5).until(
            EC.presence_of_element_located((By.ID, "chat-listing-title"))
        )
        assert not logged_in_browser.find_elements(By.XPATH, "//button[normalize-space()='Reopen request']")
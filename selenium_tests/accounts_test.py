import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from django.urls import reverse
from services.models import Listing

class TestLogin:
    """
    Tests for Comhluadar 'Log In' page. Validates page loads and various log in/navigation scenarios.
    """

    def test_login_page_loads(self, browser, live_server) -> None:
        """
        Log In page loads correctly
        """
        browser.get(live_server.url + '/user_login/')
        assert 'Log In' in browser.title
        assert browser.find_element(By.TAG_NAME, 'h1').is_displayed()
        assert browser.find_element(By.TAG_NAME, 'h1').text == 'Log in to Comhluadar Account'

    def test_login_fields_exist(self, browser, live_server) -> None:
        """
        Username/Email and password fields and Log In button exist.
        """
        browser.get(live_server.url + '/user_login/')
        username = browser.find_element(By.NAME, 'email')
        password = browser.find_element(By.NAME, 'password')
        login_button = browser.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
        assert username.is_displayed()
        assert password.is_displayed()
        assert login_button.is_displayed()

    def test_login_to_create_account_link(self, browser, live_server) -> None:
        """
        'Create Account' link from Log In page correctly navigates to 'create account' page.
        """
        browser.get(live_server.url + '/user_login/')
        browser.find_element(By.LINK_TEXT, 'Create Account').click()
        assert browser.current_url.endswith('/create_account/')
        assert 'Comhluadar | Create Account' in browser.title
        assert browser.find_element(By.NAME, 'email').is_displayed()

    def test_login_invalid_username(self, browser, live_server) -> None:
        """
        Submitting an invalid username displays an error message and remains on the login page
        """
        browser.get(live_server.url + '/user_login/')
        assert not browser.find_elements(By.CSS_SELECTOR, '.alert')
        browser.find_element(By.NAME, 'email').send_keys('testuser@unomaha.edu')
        browser.find_element(By.NAME, 'password').send_keys('T3stp@ssword4Sel')
        browser.find_element(By.CSS_SELECTOR, 'button[type="submit"]').click()
        assert browser.current_url.endswith('/user_login/')
        alert = WebDriverWait(browser, 10).until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".alert")))
        assert "Invalid email or password." in alert.text

    def test_login_incorrect_password(self, browser, live_server, test_user) -> None:
        """
        Attempting to log in with a wrong password displays an error and remains on the login page
        """
        browser.get(live_server.url + '/user_login/')
        browser.find_element(By.NAME, 'email').send_keys('seltestuser@unomaha.edu')
        browser.find_element(By.NAME, 'password').send_keys('WrongPassword123!')
        browser.find_element(By.CSS_SELECTOR, 'button[type="submit"]').click()
        assert browser.current_url.endswith('/user_login/')
        alert = WebDriverWait(browser, 10).until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".alert")))
        assert "Invalid email or password." in alert.text

    def test_login_empty_form(self, browser, live_server) -> None:
        """
        A submitted empty form is rejected and remains on the login page
        """
        browser.get(live_server.url + '/user_login/')
        browser.find_element(By.CSS_SELECTOR, 'button[type="submit"]').click()
        assert browser.current_url.endswith('/user_login/')

    def test_login_valid(self, browser, live_server, test_user) -> None:
        """
        Submitting correct login credentials proceeds to Comhluadar site.
        """
        browser.get(live_server.url + '/user_login/')
        browser.find_element(By.NAME, 'email').send_keys('seltestuser@unomaha.edu')
        browser.find_element(By.NAME, 'password').send_keys('T3stp@ssword4Sel')
        browser.find_element(By.CSS_SELECTOR, 'button[type="submit"]').click()
        WebDriverWait(browser, 10).until(EC.url_contains('/all_listings_view'))
        assert browser.current_url.endswith('/all_listings_view/')


class TestCreateAccount:
    """
    Tests for Comhluadar 'Create Account' page. Validates page loads and various account creations scenarios.
    """

    def test_create_account_page_loads(self, browser, live_server) -> None:
        """
        Create account page loads correctly
        """
        browser.get(live_server.url + '/create_account/')
        assert 'Create Account' in browser.title
        assert 'Create User Account' in browser.page_source

    def test_create_account_fields_exist(self, browser, live_server) -> None:
        """
        Create account fields exist upon page loading
        """
        browser.get(live_server.url + '/create_account/')
        firstName = browser.find_element(By.NAME, 'firstName')
        lastName = browser.find_element(By.NAME, 'lastName')
        email = browser.find_element(By.NAME, 'email')
        password1 = browser.find_element(By.NAME, 'password1')
        password2 = browser.find_element(By.NAME, 'password2')
        create_button = browser.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
        assert firstName.is_displayed()
        assert lastName.is_displayed()
        assert email.is_displayed()
        assert password1.is_displayed()
        assert password2.is_displayed()
        assert create_button.is_displayed()

    def test_create_account_to_login_link(self, browser, live_server) -> None:
        """
        Clicking Log In link navigates to the user login page
        """
        browser.get(live_server.url + '/create_account/')
        browser.find_element(By.LINK_TEXT, 'Log In').click()
        assert browser.current_url.endswith('/user_login/')

    def test_create_account_valid(self, browser, live_server) -> None:
        """
        Submitting valid new account details navigates directly to the 'account summary' page
        """
        browser.get(live_server.url + '/create_account/')
        browser.find_element(By.NAME, 'firstName').send_keys('FirstNameTest1')
        browser.find_element(By.NAME, 'lastName').send_keys('LastNameTest1')
        browser.find_element(By.NAME, 'email').send_keys('test1@unomaha.edu')
        browser.find_element(By.NAME, 'password1').send_keys('Comhluadart3st1')
        browser.find_element(By.NAME, 'password2').send_keys('Comhluadart3st1')
        browser.find_element(By.CSS_SELECTOR, 'button[type="submit"]').click()
        WebDriverWait(browser, 10).until(EC.url_to_be(live_server.url + '/account_summary/'))
        assert browser.current_url.endswith('/account_summary/')

    def test_create_account_passwords_mismatch(self, browser, live_server) -> None:
        """
        Attempting to create an account with mismatched passwords stays on create account page
        """
        browser.get(live_server.url + '/create_account/')
        assert not browser.find_element(By.ID, 'password-error').is_displayed()
        browser.find_element(By.NAME, 'firstName').send_keys('FirstNameTest2')
        browser.find_element(By.NAME, 'lastName').send_keys('LastNameTest2')
        browser.find_element(By.NAME, 'email').send_keys('test2@unomaha.edu')
        browser.find_element(By.NAME, 'password1').send_keys('ComhluadarTest1')
        browser.find_element(By.NAME, 'password2').send_keys('ComhluadarTest2')
        browser.find_element(By.CSS_SELECTOR, 'button[type="submit"]').click()
        assert browser.current_url.endswith('/create_account/')
        assert browser.find_element(By.ID, 'password-error').is_displayed()

    def test_create_account_email_already_in_use(self, browser, live_server, test_user, django_user_model):
        """
        Attempting to create an account with an email that's already tied to an account
        displays an error and stays on account creation page.
        """
        browser.get(live_server.url + '/create_account/')
        browser.find_element(By.NAME, 'firstName').send_keys('Duplicate')
        browser.find_element(By.NAME, 'lastName').send_keys('Tester')
        browser.find_element(By.NAME, 'email').send_keys('seltestuser@unomaha.edu')
        browser.find_element(By.NAME, 'password1').send_keys('Comhluadart3st1')
        browser.find_element(By.NAME, 'password2').send_keys('Comhluadart3st1')
        browser.find_element(By.CSS_SELECTOR, 'button[type="submit"]').click()

        assert browser.current_url.endswith('/create_account/')
        alert = WebDriverWait(browser, 10).until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".alert")))
        assert "an account with this email already exists." in alert.text.lower()
        assert django_user_model.objects.filter(email='seltestuser@unomaha.edu').count() == 1

    def test_create_account_invalid_email_domain(self, browser, live_server, django_user_model) -> None:
        """
        Attempting to create an account with an email address with a domain other than @unomaha.edu or @nebraska.edu
        will display an error and stay on account creation page.
        """
        browser.get(live_server.url + '/create_account/')
        browser.find_element(By.NAME, 'firstName').send_keys('Test')
        browser.find_element(By.NAME, 'lastName').send_keys('Account')
        browser.find_element(By.NAME, 'email').send_keys('seltestuser@notunomaha.edu')
        browser.find_element(By.NAME, 'password1').send_keys('Comhluadart3st1')
        browser.find_element(By.NAME, 'password2').send_keys('Comhluadart3st1')
        browser.find_element(By.CSS_SELECTOR, 'button[type="submit"]').click()

        assert browser.current_url.endswith('/create_account/')
        alert = WebDriverWait(browser, 10).until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".alert")))
        assert "please use your @unomaha.edu email address." in alert.text.lower()
        assert not django_user_model.objects.filter(email='seltestuser@notunomaha.edu').exists()


class TestAccountSummary:
    """
    Tests for Account Summary page. Validates that Summary loads and displays correctly.
    """

    def test_account_summary_access_attempt_not_logged_in(self, browser, live_server) -> None:
        """
        Attempting to access the account summary page directly while not logged in redirects to log in page.
        """
        browser.get(live_server.url + '/account_summary/')
        assert '/user_login/' in browser.current_url

    def test_account_summary_loads(self, logged_in_browser, live_server, test_user) -> None:
        """
        Own account summary shows the user's name, email, school, and the empty rating state.
        """
        logged_in_browser.get(live_server.url + '/account_summary/')
        assert 'My Profile' in logged_in_browser.title
        assert logged_in_browser.find_element(By.ID, 'profile-full-name').text == test_user.get_full_name()
        assert logged_in_browser.find_element(By.ID, 'profile-email').text == test_user.email
        assert 'University of Nebraska Omaha' in logged_in_browser.find_element(By.ID, 'profile-school').text
        assert 'No ratings yet' in logged_in_browser.find_element(By.ID, 'profile-rating-summary').text

    def test_cover_photo_placeholder(self, logged_in_browser, live_server) -> None:
        """
        Without a cover photo, placeholder text is shown.
        """
        logged_in_browser.get(live_server.url + '/account_summary/')
        assert 'Cover Photo' in logged_in_browser.find_element(By.ID, 'profile-cover-photo').text

    def test_edit_profile_button_goes_to_edit_page(self, logged_in_browser, live_server) -> None:
        """
        The Edit Profile button opens the edit profile page.
        """
        logged_in_browser.get(live_server.url + '/account_summary/')
        logged_in_browser.find_element(By.ID, 'edit-profile-button').click()
        assert logged_in_browser.current_url.endswith(reverse('edit_profile'))

    @pytest.mark.parametrize("tab_id, pane_id", [
        ("about-tab", "about-pane"),
        ("skills-tab", "skills-pane"),
        ("ratings-tab", "ratings-pane"),
        ("listings-tab", "listings-pane"),
        ("engagements-tab", "engagements-pane"),
    ])
    def test_tab_shows_its_pane(self, logged_in_browser, live_server, tab_id, pane_id) -> None:
        """
        Clicking a tab shows its pane and hides the others.
        """
        logged_in_browser.get(live_server.url + '/account_summary/')
        logged_in_browser.find_element(By.ID, tab_id).click()
        WebDriverWait(logged_in_browser, 5).until(EC.visibility_of_element_located((By.ID, pane_id)))
        panes = logged_in_browser.find_elements(By.CSS_SELECTOR, '#profile-tab-content > .tab-pane')
        assert [p.get_attribute('id') for p in panes if p.is_displayed()] == [pane_id]

    def test_listings_tab_badge_count(self, logged_in_browser, live_server, test_own_listing) -> None:
        """
        The My Listings tab shows a count badge when the user has listings.
        """
        logged_in_browser.get(live_server.url + '/account_summary/')
        badge = logged_in_browser.find_element(By.CSS_SELECTOR, '#listings-tab .badge')
        assert badge.text == '1'

    def test_other_users_profile_hides_own_only_content(self, logged_in_browser, live_server, other_user) -> None:
        """
        Another user's profile doesn't show their email, Edit Profile, or the My Listings and Engagements tabs.
        """
        logged_in_browser.get(live_server.url + reverse('user_profile', args=[other_user.pk]))
        assert other_user.profile.display_name in logged_in_browser.title
        assert not logged_in_browser.find_elements(By.ID, 'edit-profile-button')
        assert not logged_in_browser.find_elements(By.ID, 'profile-email')
        assert other_user.email not in logged_in_browser.page_source
        assert not logged_in_browser.find_elements(By.ID, 'listings-tab')
        assert not logged_in_browser.find_elements(By.ID, 'engagements-tab')

    """
    Specific Tab Tests Below Here
    """

    ##### About Tab #####
    def test_about_tab_shows_bio(self, logged_in_browser, live_server, test_user) -> None:
        """
        The About tab (open by default) shows the user's bio.
        """
        logged_in_browser.get(live_server.url + '/account_summary/')
        assert logged_in_browser.find_element(By.ID, 'profile-bio').text == test_user.profile.bio

    def test_empty_profile_placeholders(self, logged_in_browser, live_server, test_user) -> None:
        """
        A profile with no bio, skills, or interests shows the placeholder text for each.
        """
        profile = test_user.profile
        profile.bio = ""
        profile.skills = ""
        profile.interests = ""
        profile.save()

        logged_in_browser.get(live_server.url + '/account_summary/')
        assert 'No bio added yet.' in logged_in_browser.find_element(By.ID, 'profile-bio').text
        logged_in_browser.find_element(By.ID, 'skills-tab').click()
        WebDriverWait(logged_in_browser, 5).until(EC.visibility_of_element_located((By.ID, 'profile-skills')))
        assert 'No skills added yet.' in logged_in_browser.find_element(By.ID, 'profile-skills').text
        assert 'No interests added yet.' in logged_in_browser.find_element(By.ID, 'profile-interests').text

    ##### Skills & Interests Tab #####
    def test_skills_and_interests_tab(self, logged_in_browser, live_server, test_user) -> None:
        """
        The Skills & Interests tab shows the user's skill and interests.
        """
        logged_in_browser.get(live_server.url + '/account_summary/')
        logged_in_browser.find_element(By.ID, 'skills-tab').click()
        WebDriverWait(logged_in_browser, 5).until(EC.visibility_of_element_located((By.ID, 'profile-skills')))
        assert test_user.profile.get_skills_display() in logged_in_browser.find_element(By.ID, 'profile-skills').text
        assert test_user.profile.interests in logged_in_browser.find_element(By.ID, 'profile-interests').text

    def test_other_skill_is_shown(self, logged_in_browser, live_server, test_user) -> None:
        """
        When the skill is 'Other', the custom skill text is shown instead.
        """
        profile = test_user.profile
        profile.skills = "Other"
        profile.other_skill = "Other Skill Test"
        profile.save()

        logged_in_browser.get(live_server.url + '/account_summary/')
        logged_in_browser.find_element(By.ID, 'skills-tab').click()
        WebDriverWait(logged_in_browser, 5).until(EC.visibility_of_element_located((By.ID, 'profile-skills')))
        assert 'Other Skill Test' in logged_in_browser.find_element(By.ID, 'profile-skills').text

    ##### Ratings Tab #####
    def test_ratings_tab_empty_state(self, logged_in_browser, live_server) -> None:
        """
        With no reviews, the Ratings tab shows zero counts and the provider empty message in 'own profile' wording.
        """
        logged_in_browser.get(live_server.url + '/account_summary/')
        logged_in_browser.find_element(By.ID, 'ratings-tab').click()
        message = WebDriverWait(logged_in_browser, 5).until(
            EC.visibility_of_element_located((By.ID, 'no-provider-reviews-message')))
        assert 'As Provider (0)' in logged_in_browser.find_element(By.ID, 'provider-reviews-tab').text
        assert 'As Recipient (0)' in logged_in_browser.find_element(By.ID, 'recipient-reviews-tab').text
        assert "you've provided services to" in message.text

    def test_ratings_subtabs_switch(self, logged_in_browser, live_server) -> None:
        """
        The As Recipient sub-tab swaps the provider empty message for the recipient one.
        """
        logged_in_browser.get(live_server.url + '/account_summary/')
        logged_in_browser.find_element(By.ID, 'ratings-tab').click()
        WebDriverWait(logged_in_browser, 5).until(EC.visibility_of_element_located((By.ID, 'no-provider-reviews-message')))
        logged_in_browser.find_element(By.ID, 'recipient-reviews-tab').click()
        WebDriverWait(logged_in_browser, 5).until(EC.visibility_of_element_located((By.ID, 'no-recipient-reviews-message')))
        WebDriverWait(logged_in_browser, 5).until(EC.invisibility_of_element_located((By.ID, 'no-provider-reviews-message')))

    def test_other_users_ratings_empty_wording(self, logged_in_browser, live_server, other_user) -> None:
        """
        On another user's profile, the empty ratings message uses third-person wording.
        """
        logged_in_browser.get(live_server.url + reverse('user_profile', args=[other_user.pk]))
        logged_in_browser.find_element(By.ID, 'ratings-tab').click()
        message = WebDriverWait(logged_in_browser, 5).until(
            EC.visibility_of_element_located((By.ID, 'no-provider-reviews-message')))
        assert 'this user has provided services to' in message.text

    ##### My Listings Tab #####
    def test_listings_tab_empty_state(self, logged_in_browser, live_server) -> None:
        """
        With no listings, the My Listings tab shows the empty message and no count badge.
        """
        logged_in_browser.get(live_server.url + '/account_summary/')
        assert not logged_in_browser.find_elements(By.CSS_SELECTOR, '#listings-tab .badge')
        logged_in_browser.find_element(By.ID, 'listings-tab').click()
        message = WebDriverWait(logged_in_browser, 5).until(
            EC.visibility_of_element_located((By.ID, 'no-listings-message')))
        assert 'No active listings' in message.text

    def test_listings_tab_shows_listing_card(self, logged_in_browser, live_server, test_own_listing) -> None:
        """
        The My Listings tab shows the listing's title, type, category, and description.
        """
        logged_in_browser.get(live_server.url + '/account_summary/')
        logged_in_browser.find_element(By.ID, 'listings-tab').click()
        card = WebDriverWait(logged_in_browser, 5).until(
            EC.visibility_of_element_located((By.ID, f'listing-{test_own_listing.pk}')))
        assert test_own_listing.title in card.text
        assert test_own_listing.get_service_type_display() in card.text
        assert test_own_listing.category in card.text
        assert test_own_listing.description in card.text

    def test_listing_card_link_goes_to_detail(self, logged_in_browser, live_server, test_own_listing) -> None:
        """
        Clicking a listing card opens that listing's detail page.
        """
        logged_in_browser.get(live_server.url + '/account_summary/')
        logged_in_browser.find_element(By.ID, 'listings-tab').click()
        WebDriverWait(logged_in_browser, 5).until(
            EC.visibility_of_element_located((By.ID, f'listing-{test_own_listing.pk}')))
        logged_in_browser.find_element(By.CSS_SELECTOR, f'#listing-{test_own_listing.pk} a.stretched-link').click()
        assert logged_in_browser.current_url.endswith(reverse('listing_detail', args=[test_own_listing.pk]))

    def test_listing_edit_button_goes_to_edit_page(self, logged_in_browser, live_server, test_own_listing) -> None:
        """
        The card's Edit button opens the edit page and carries a 'next' param that returns to the listings tab.
        """
        logged_in_browser.get(live_server.url + '/account_summary/')
        logged_in_browser.find_element(By.ID, 'listings-tab').click()
        edit = WebDriverWait(logged_in_browser, 5).until(
            EC.element_to_be_clickable((By.ID, f'edit-listing-{test_own_listing.pk}')))
        edit.click()
        assert reverse('edit_listing', args=[test_own_listing.pk]) in logged_in_browser.current_url
        assert 'listings-pane' in logged_in_browser.current_url

    def test_listing_delete_button_form_targets_delete_listing(self, logged_in_browser, live_server, test_own_listing) -> None:
        """
        The card's Delete button submits to that listing's delete endpoint.
        """
        logged_in_browser.get(live_server.url + '/account_summary/')
        logged_in_browser.find_element(By.ID, 'listings-tab').click()
        button = WebDriverWait(logged_in_browser, 5).until(
            EC.visibility_of_element_located((By.ID, f'delete-listing-{test_own_listing.pk}')))
        form = button.find_element(By.XPATH, "./ancestor::form")
        assert form.get_attribute('action').endswith(reverse('delete_listing', args=[test_own_listing.pk]))

    def test_listing_delete_dismiss_keeps_listing(self, logged_in_browser, live_server, test_own_listing) -> None:
        """
        Dismissing the delete confirmation leaves the listing in place.
        """
        logged_in_browser.get(live_server.url + '/account_summary/')
        logged_in_browser.find_element(By.ID, 'listings-tab').click()
        button = WebDriverWait(logged_in_browser, 5).until(
            EC.element_to_be_clickable((By.ID, f'delete-listing-{test_own_listing.pk}')))
        button.click()
        WebDriverWait(logged_in_browser, 5).until(EC.alert_is_present())
        logged_in_browser.switch_to.alert.dismiss()
        assert Listing.objects.filter(pk=test_own_listing.pk).exists()

    ##### Engagements Tab #####
    def test_engagements_tab_empty_states(self, logged_in_browser, live_server) -> None:
        """
        With no engagements, both sections of the Engagements tab show their empty messages.
        """
        logged_in_browser.get(live_server.url + '/account_summary/')
        logged_in_browser.find_element(By.ID, 'engagements-tab').click()
        pane = WebDriverWait(logged_in_browser, 5).until(
            EC.visibility_of_element_located((By.ID, 'engagements-pane')))
        assert 'Confirmed and completed engagements' in pane.text
        assert 'No confirmed engagements yet.' in pane.text
        assert 'Pending requests' in pane.text
        assert 'No pending engagement requests.' in pane.text

class TestMiscellaneous:
    """
    Misc. tests for Comhluadar including sidebar links and functionality
    """

    def test_logout(self, logged_in_browser, live_server) -> None:
        """
        A logged-in user who clicks the Logout button will be logged out of their account and returned to the splash page.
        """
        logged_in_browser.get(live_server.url + '/account_summary/')
        logout_button = logged_in_browser.find_element(By.XPATH, "//button[normalize-space()='Logout']")
        logout_button.click()
        # Waits for splash page to load before continuing
        WebDriverWait(logged_in_browser, 5).until(EC.url_to_be(live_server.url + '/'))
        # attempts to access account summary (while logged out) so is redirected to login page
        logged_in_browser.get(live_server.url + '/account_summary/')
        assert '/user_login/' in logged_in_browser.current_url

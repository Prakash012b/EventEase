# Import Python's built-in testing framework.
import unittest

# Import Selenium browser automation tools.
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


# Automated functional testing for EventEase.
class TestEventEase(unittest.TestCase):

    # Runs before every test.
    def setUp(self):

        # Open the Chrome browser.
        self.driver = webdriver.Chrome()

        # Define the local EventEase URL.
        self.base_url = "http://127.0.0.1:5000"

        # Wait up to 10 seconds for webpage elements.
        self.wait = WebDriverWait(self.driver, 10)


    # AT01 - Verify the registration page.
    def test_registration_page(self):

        # Open the registration page.
        self.driver.get(self.base_url + "/register")

        # Wait for the email input field.
        email = self.wait.until(
            EC.visibility_of_element_located(
                (By.NAME, "email")
            )
        )

        # Verify the registration form is displayed.
        self.assertTrue(email.is_displayed())


    # AT02 - Verify the login page.
    def test_login_page(self):

        # Open the login page.
        self.driver.get(self.base_url + "/login")

        # Locate the password input field.
        password = self.wait.until(
            EC.visibility_of_element_located(
                (By.NAME, "password")
            )
        )

        # Verify the password field is displayed.
        self.assertTrue(password.is_displayed())


    # AT03 - Verify that an unregistered login is rejected.
    def test_invalid_login(self):

        # Open the login page.
        self.driver.get(self.base_url + "/login")

        # Locate the email and password fields.
        email = self.wait.until(
            EC.visibility_of_element_located(
                (By.NAME, "email")
            )
        )

        password = self.driver.find_element(
            By.NAME, "password"
        )

        # Enter fictional invalid login details.
        email.send_keys("invalid@example.com")
        password.send_keys("IncorrectTestValue123")

        # Locate and submit the login form.
        password.submit()

        # Verify that the login form remains available.
        self.wait.until(
            EC.visibility_of_element_located(
                (By.NAME, "password")
            )
        )

        # Verify that protected student content
        # remains inaccessible.
        self.driver.get(
            self.base_url + "/my-bookings"
        )

        self.wait.until(
            EC.url_contains("/login")
        )

        self.assertIn(
            "/login", self.driver.current_url
        )


    # AT04 - Verify the Browse Events page.
    def test_browse_events(self):

        # Open the events page.
        self.driver.get(self.base_url + "/events")

        # Retrieve the visible webpage text.
        page_text = self.driver.find_element(
            By.TAG_NAME, "body"
        ).text

        # Verify that event-related content is displayed.
        self.assertIn("Events", page_text)


    # AT05 - Verify the View Event Details functionality.
    def test_event_details(self):

        # Open the events listing.
        self.driver.get(self.base_url + "/events")

        # Locate the View Details link.
        details_link = self.wait.until(
            EC.element_to_be_clickable(
                (By.PARTIAL_LINK_TEXT, "View Details")
            )
        )

        # Store the event details URL.
        details_url = details_link.get_attribute("href")

        # Open the selected event.
        details_link.click()

        # Verify navigation to the selected event.
        self.wait.until(
            EC.url_to_be(details_url)
        )

        # Verify the correct destination was opened.
        self.assertEqual(
            self.driver.current_url,
            details_url
        )


    # AT06 - Verify administrator access restrictions.
    def test_admin_access(self):

        # Attempt to open the administrator dashboard
        # without logging in.
        self.driver.get(self.base_url + "/admin")

        # Verify that authentication is required.
        self.wait.until(
            EC.url_contains("/login")
        )

        self.assertIn(
            "/login", self.driver.current_url
        )


    # AT07 - Verify the homepage loads.
    def test_homepage(self):

        # Open the EventEase homepage.
        self.driver.get(self.base_url)

        # Verify the application title.
        self.assertIn(
            "EventEase", self.driver.title
        )


    # Runs after every test.
    def tearDown(self):

        # Close Chrome and release resources.
        self.driver.quit()


# Execute the automated tests.
if __name__ == "__main__":
    unittest.main(verbosity=2)
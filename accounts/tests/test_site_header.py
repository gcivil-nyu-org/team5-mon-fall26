"""Bug #125: one header on every page, with the same links and the account part
(email and Sign out, or Sign in and Sign up)."""

from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse

from accounts.models import Profile

User = get_user_model()

PASSWORD = "taxi-route-7319"

# One page of each kind: the map, Compare, a page on routes/base.html (saved items,
# fare reports, rides) and a page on accounts/base.html.
SIGNED_IN_PAGES = [
    "zones:map",
    "zones:compare",
    "routes:my_routes",
    "routes:my_plans",
    "reports:my_reports",
    "rides:my_rides",
    "accounts:account",
]
GUEST_PAGES = ["zones:map", "zones:compare", "accounts:signin", "accounts:signup"]

NAV_LINKS = [
    ("routes:my_routes", "Routes"),
    ("routes:my_plans", "Plans"),
    ("routes:my_day_plans", "Day plans"),
    ("routes:my_comparisons", "Comparisons"),
    ("reports:my_reports", "Fare reports"),
    ("rides:find_rides", "Shared rides"),
]


class SiteHeaderTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            "alex@example.com", "alex@example.com", PASSWORD
        )
        # Ride pages ask for a display name first (US30).
        Profile.objects.create(user=cls.user, display_name="Alex")

    def page(self, name):
        response = self.client.get(reverse(name))
        self.assertEqual(response.status_code, 200, name)
        return response

    def header(self, response):
        html = response.content.decode()
        start = html.index('<header class="site-header')
        return html[start : html.index("</header>", start)]

    def assert_same_links(self, response):
        self.assertContains(response, '<header class="site-header', count=1)
        self.assertContains(response, 'class="site-nav"', count=1)
        for url_name, text in NAV_LINKS:
            self.assertContains(
                response, f'<a href="{reverse(url_name)}">{text}</a>', html=True
            )
        self.assertContains(response, 'id="my-rides-link"')

    def test_signed_in_every_page_has_the_links_email_and_sign_out(self):
        self.client.force_login(self.user)
        for name in SIGNED_IN_PAGES:
            with self.subTest(page=name):
                response = self.page(name)
                self.assert_same_links(response)
                self.assertContains(response, "alex@example.com")
                self.assertContains(response, f'action="{reverse("accounts:signout")}"')
                self.assertContains(response, "Sign out")
                self.assertNotIn(
                    f'href="{reverse("accounts:signin")}"', self.header(response)
                )

    def test_signed_out_every_page_has_the_links_sign_in_and_sign_up(self):
        for name in GUEST_PAGES:
            with self.subTest(page=name):
                response = self.page(name)
                self.assert_same_links(response)
                self.assertContains(
                    response,
                    f'<a href="{reverse("accounts:signin")}">Sign in</a>',
                    html=True,
                )
                self.assertContains(
                    response,
                    f'<a href="{reverse("accounts:signup")}">Sign up</a>',
                    html=True,
                )
                self.assertNotContains(response, "Sign out")

    def test_sign_out_from_an_inner_page_is_a_csrf_protected_post(self):
        self.client.force_login(self.user)
        response = self.page("routes:my_routes")
        self.assertContains(response, 'name="csrfmiddlewaretoken"')
        self.client.post(reverse("accounts:signout"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_title_links_home_on_inner_pages_and_is_the_h1_on_the_map(self):
        self.client.force_login(self.user)
        home = reverse("zones:map")
        self.assertContains(
            self.page("routes:my_routes"),
            f'<a class="site-title home-link" href="{home}">TaxiScope NYC</a>',
            html=True,
        )
        for name in ["zones:map", "zones:compare"]:
            with self.subTest(page=name):
                self.assertContains(
                    self.page(name),
                    '<h1 class="site-title">TaxiScope NYC</h1>',
                    html=True,
                )

    def test_compare_has_back_to_map_and_every_other_page_has_compare(self):
        compare = self.page("zones:compare")
        self.assertContains(compare, 'id="back-to-map"')
        self.assertNotContains(compare, 'id="compare-link"')
        for name in ["zones:map", "accounts:signin"]:
            with self.subTest(page=name):
                self.assertContains(
                    self.page(name),
                    f'<a id="compare-link" href="{reverse("zones:compare")}">'
                    "Compare</a>",
                    html=True,
                )

    def test_every_page_loads_the_header_stylesheet(self):
        for name in GUEST_PAGES:
            with self.subTest(page=name):
                self.assertContains(self.page(name), "accounts/css/site-header.css")


class PhoneWidthTests(TestCase):
    """Bug #153: the header fits at phone width and long names stay in their cards.
    Layout is CSS, so these check the hooks and rules that the fix relies on."""

    def css(self, path):
        return (finders.find(path) and open(finders.find(path)).read()) or ""

    def test_map_and_compare_keep_a_one_row_header_other_pages_wrap(self):
        for name in ["zones:map", "zones:compare"]:
            with self.subTest(page=name):
                self.assertContains(
                    self.client.get(reverse(name)),
                    '<header class="site-header site-header--one-row">',
                )
        self.assertContains(
            self.client.get(reverse("accounts:signin")), '<header class="site-header">'
        )

    def test_header_rules_for_phone_width(self):
        css = self.css("accounts/css/site-header.css")
        self.assertIn("@media (max-width: 600px)", css)
        self.assertIn("overflow-x: auto", css)  # one-row header scrolls inside itself
        self.assertIn("text-overflow: ellipsis", css)  # long email shortened
        self.assertIn("white-space: nowrap", css)  # links never break inside

    def test_long_names_break_inside_cards(self):
        self.assertIn("overflow-wrap: anywhere", self.css("routes/css/routes.css"))
        self.assertIn("overflow-wrap: anywhere", self.css("zones/css/map.css"))

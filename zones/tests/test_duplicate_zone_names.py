"""Bug #126: repeated zone names in dropdowns (Corona x2, Governor's Island x3)
include the zone ID so every option can be told apart."""

from datetime import time

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Profile
from routes.day_plans import create_day_plan
from zones.importer.load import upsert_zones
from zones.importer.read import read_zone_lookup
from zones.models import Zone
from zones.views import NYC_TZ


class DuplicateZoneDropdownTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        upsert_zones(read_zone_lookup())
        cls.rider = get_user_model().objects.create_user(
            "rider@example.com", "rider@example.com", "taxi-route-7319"
        )
        Profile.objects.create(user=cls.rider, display_name="Early Bird")
        midtown = Zone.objects.get(zone_id=161)
        jfk = Zone.objects.get(zone_id=132)
        cls.plan = create_day_plan(
            cls.rider, "Queens loop", 0, [midtown, jfk], [time(9, 0)]
        )

    def setUp(self):
        self.client.force_login(self.rider)

    def _select_html(self, response, marker):
        html = response.content.decode()
        return html.split(marker, 1)[1].split("</select>", 1)[0]

    def test_compare_dropdowns_add_zone_id_to_repeated_names(self):
        response = self.client.get(reverse("zones:compare"))
        for side in ("a", "b"):
            select = self._select_html(response, f'id="{side}-choose"')
            self.assertIn('<option value="56">Queens: Corona (#56)</option>', select)
            self.assertIn('<option value="57">Queens: Corona (#57)</option>', select)
            self.assertNotIn(">Queens: Corona<", select)
            for zone_id in (103, 104, 105):
                self.assertIn(
                    f'<option value="{zone_id}">Manhattan: '
                    f"Governor&#x27;s Island/Ellis Island/Liberty Island "
                    f"(#{zone_id})</option>",
                    select,
                )
            self.assertIn('<option value="7">Queens: Astoria</option>', select)

    def test_day_plan_add_stop_dropdown_adds_zone_id_to_repeated_names(self):
        response = self.client.get(reverse("routes:open_day_plan", args=[self.plan.pk]))
        select = self._select_html(response, 'name="zone"')
        self.assertIn('<option value="56">Queens: Corona (#56)</option>', select)
        self.assertIn('<option value="57">Queens: Corona (#57)</option>', select)
        self.assertNotIn(">Queens: Corona<", select)
        self.assertIn('<option value="161">Manhattan: Midtown Center</option>', select)

    def test_rides_and_fare_report_dropdowns_add_zone_id_to_repeated_names(self):
        urls = [
            (reverse("rides:find_rides"), ('name="from"', 'name="to"')),
            (reverse("rides:post_ride"), ('name="pickup_zone"', 'name="dropoff_zone"')),
            (
                reverse("reports:report_fare"),
                ('name="pickup_zone"', 'name="dropoff_zone"'),
            ),
        ]
        for url, markers in urls:
            response = self.client.get(url)
            for marker in markers:
                with self.subTest(url=url, marker=marker):
                    select = self._select_html(response, marker)
                    self.assertIn(
                        '<option value="56">Corona (Queens, #56)</option>', select
                    )
                    self.assertIn(
                        '<option value="57">Corona (Queens, #57)</option>', select
                    )
                    self.assertNotIn(">Corona (Queens)<", select)
                    for zone_id in (103, 104, 105):
                        self.assertIn(
                            f'<option value="{zone_id}">'
                            "Governor&#x27;s Island/Ellis Island/Liberty Island "
                            f"(Manhattan, #{zone_id})</option>",
                            select,
                        )
                    self.assertIn(
                        '<option value="161">Midtown Center (Manhattan)</option>',
                        select,
                    )

    def test_selecting_each_corona_zone_by_id_keeps_them_distinct(self):
        today = timezone.now().astimezone(NYC_TZ).date().isoformat()
        for zone_id in (56, 57):
            response = self.client.get(
                reverse("rides:find_rides"),
                {"from": zone_id, "to": 132, "date": today},
            )
            self.assertEqual(response.status_code, 200)
            self.assertIn(
                f'<option value="{zone_id}" selected>', response.content.decode()
            )

    def test_admin_renamed_duplicate_zone_gets_zone_id_automatically(self):
        Zone.objects.filter(zone_id=7).update(name="Midtown Center")
        response = self.client.get(reverse("rides:post_ride"))
        select = self._select_html(response, 'name="pickup_zone"')
        self.assertIn('<option value="7">Midtown Center (Queens, #7)</option>', select)
        self.assertIn(
            '<option value="161">Midtown Center (Manhattan, #161)</option>', select
        )

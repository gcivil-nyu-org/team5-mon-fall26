"""Bug #135: an owner could end up with 4 open posts, because a Full post
didn't count towards the limit of 3 and reopens when a seat frees up."""

from datetime import timedelta

from django.urls import reverse

from rides import forms as ride_forms
from rides.forms import RidePostForm
from rides.models import MAX_OPEN_POSTS, RideInterest, RidePost

from .test_show_interest import NOW, TOMORROW, InterestTestData, at


class PostLimitTests(InterestTestData):
    """self.owner (Early Bird) posts; self.rider (Night Owl) is a rider."""

    def form(self):
        data = {
            "pickup_zone": self.midtown.pk,
            "dropoff_zone": self.jfk.pk,
            "departure_at": f"{TOMORROW:%Y-%m-%d}T10:00",
            "seats": "1",
            "note": "",
        }
        return RidePostForm(self.owner, data, now=NOW)

    def post_page(self):
        self.client.force_login(self.owner)
        return self.client.post(
            reverse("rides:post_ride"),
            {
                "pickup_zone": self.midtown.pk,
                "dropoff_zone": self.jfk.pk,
                "departure_at": f"{TOMORROW:%Y-%m-%d}T10:00",
                "seats": "1",
                "note": "",
            },
        )

    def active(self):
        return RidePost.objects.filter(
            owner=self.owner,
            status__in=(RidePost.OPEN, RidePost.FULL),
            departure_at__gt=NOW,
        ).count()

    def test_the_issues_steps_never_reach_4_open_posts(self):
        # Post two rides; fill one by accepting a rider.
        self.assertEqual(self.post_page().status_code, 302)
        self.assertEqual(self.post_page().status_code, 302)
        full = RidePost.objects.filter(owner=self.owner).first()
        interest = self.interest(full)
        self.client.post(reverse("rides:accept_interest", args=[full.pk, interest.pk]))
        full.refresh_from_db()
        self.assertEqual(full.status, RidePost.FULL)

        # A third is allowed, a fourth is not: the Full post counts.
        self.assertEqual(self.post_page().status_code, 302)
        response = self.post_page()
        self.assertContains(response, ride_forms.TOO_MANY_OPEN)
        self.assertEqual(RidePost.objects.filter(owner=self.owner).count(), 3)

        # Undoing the acceptance reopens the full post: still 3 open.
        self.client.post(reverse("rides:undo_acceptance", args=[full.pk, interest.pk]))
        full.refresh_from_db()
        self.assertEqual(full.status, RidePost.OPEN)
        self.assertEqual(RidePost.objects.open(NOW).filter(owner=self.owner).count(), 3)

    def test_full_posts_count_towards_the_limit(self):
        self.post(status=RidePost.FULL)
        self.post(status=RidePost.FULL)
        self.post()
        form = self.form()
        self.assertFalse(form.is_valid())
        self.assertEqual(form.non_field_errors(), [ride_forms.TOO_MANY_OPEN])

    def test_departed_closed_deleted_and_removed_posts_do_not_count(self):
        self.post(status=RidePost.FULL, departure=NOW - timedelta(minutes=1))
        self.post(departure=NOW - timedelta(minutes=1))
        for status in (RidePost.CLOSED, RidePost.DELETED, RidePost.REMOVED):
            self.post(status=status)
        self.post(status=RidePost.FULL)
        self.post()
        form = self.form()
        self.assertTrue(form.is_valid(), form.errors)
        self.assertIsNotNone(form.save())
        self.assertEqual(self.active(), MAX_OPEN_POSTS)

    def test_a_full_post_departing_frees_its_place(self):
        for _ in range(MAX_OPEN_POSTS):
            self.post(status=RidePost.FULL, departure=at(TOMORROW, 9))
        self.assertFalse(self.form().is_valid())
        later = RidePostForm(
            self.owner,
            {
                "pickup_zone": self.midtown.pk,
                "dropoff_zone": self.jfk.pk,
                "departure_at": f"{TOMORROW:%Y-%m-%d}T12:00",
                "seats": "1",
                "note": "",
            },
            now=at(TOMORROW, 9, 30),
        )
        self.assertTrue(later.is_valid(), later.errors)

    def test_closing_a_full_post_frees_its_place(self):
        full = self.post(status=RidePost.FULL)
        self.post()
        self.post()
        self.assertFalse(self.form().is_valid())
        self.client.force_login(self.owner)
        self.client.post(reverse("rides:close_ride", args=[full.pk]))
        self.assertTrue(self.form().is_valid())

    def test_a_full_post_saved_meanwhile_counts_in_the_locked_recount(self):
        form = self.form()
        self.assertTrue(form.is_valid())
        self.post(status=RidePost.FULL)
        self.post(status=RidePost.FULL)
        self.post()
        self.assertIsNone(form.save())
        self.assertEqual(form.non_field_errors(), [ride_forms.TOO_MANY_OPEN])

    def test_a_rider_withdrawing_from_a_full_post_keeps_3_at_most(self):
        full = self.post(seats=1)
        RideInterest.objects.create(
            post=full, rider=self.rider, status=RideInterest.ACCEPTED
        )
        full.status = RidePost.FULL
        full.save()
        self.post()
        self.assertTrue(self.form().is_valid())
        self.form().save()
        self.assertFalse(self.form().is_valid())
        self.client.force_login(self.rider)
        self.client.post(reverse("rides:withdraw_interest", args=[full.pk]))
        full.refresh_from_db()
        self.assertEqual(full.status, RidePost.OPEN)
        self.assertEqual(RidePost.objects.open(NOW).filter(owner=self.owner).count(), 3)

    def test_the_message_says_full_rides_count(self):
        self.assertIn("open or full", ride_forms.TOO_MANY_OPEN)
        self.assertIn("close", ride_forms.TOO_MANY_OPEN)

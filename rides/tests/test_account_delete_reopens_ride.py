"""Bug #146: deleting an accepted rider's account frees their seat and reopens
a Full ride, and existing stuck rides are repaired by the data migration."""

from importlib import import_module

from django.apps import apps
from django.contrib.auth import get_user_model
from django.urls import reverse

from accounts.models import Profile
from rides.models import RideInterest, RidePost
from rides.search import find_rides

from .test_show_interest import PASSWORD, TOMORROW, InterestTestData, at

reopen_migration = import_module("rides.migrations.0008_reopen_stuck_full_rides")


class AccountDeleteReopensRideTests(InterestTestData):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        users = get_user_model().objects
        cls.searcher = users.create_user("searcher@example.com", password=PASSWORD)
        Profile.objects.create(user=cls.searcher, display_name="Third Rider")

    def _delete_account(self, user, password=PASSWORD):
        self.client.force_login(user)
        return self.client.post(reverse("accounts:delete"), {"password": password})

    def test_deleting_accepted_riders_account_reopens_full_ride(self):
        post = self.post(seats=1)
        ri = self.interest(post)
        self.client.force_login(self.owner)
        self.client.post(reverse("rides:accept_interest", args=[post.pk, ri.pk]))
        post.refresh_from_db()
        self.assertEqual(post.status, RidePost.FULL)
        self.assertEqual(
            find_rides(self.searcher, self.midtown, self.jfk, TOMORROW), []
        )

        self._delete_account(self.rider)

        post.refresh_from_db()
        self.assertEqual(post.status, RidePost.OPEN)
        self.assertEqual(post.seats_left(), 1)
        matches = find_rides(self.searcher, self.midtown, self.jfk, TOMORROW)
        self.assertEqual([m.post.pk for m in matches], [post.pk])

        self.client.force_login(self.owner)
        detail = self.client.get(self.detail(post))
        self.assertContains(detail, '<span class="status status-open">Open</span>')
        self.assertContains(detail, "Edit post")

    def test_deleting_one_of_two_accepted_riders_reopens_multi_seat_ride(self):
        extra = get_user_model().objects.create_user(
            "extra@example.com", password=PASSWORD
        )
        Profile.objects.create(user=extra, display_name="Second Rider")
        post = self.post(seats=2)
        self.interest(post, status=RideInterest.ACCEPTED)
        self.interest(post, rider=extra, status=RideInterest.ACCEPTED)
        post.status = RidePost.FULL
        post.save(update_fields=["status"])

        self._delete_account(extra)

        post.refresh_from_db()
        self.assertEqual(post.status, RidePost.OPEN)
        self.assertEqual(post.seats_left(), 1)

    def test_deleting_pending_or_declined_rider_keeps_ride_status(self):
        post = self.post(seats=1, status=RidePost.FULL)
        self.interest(post, rider=self.searcher, status=RideInterest.ACCEPTED)
        self.interest(post, status=RideInterest.PENDING)

        self._delete_account(self.rider)

        post.refresh_from_db()
        self.assertEqual(post.status, RidePost.FULL)

    def test_deleting_accepted_rider_does_not_reopen_closed_or_deleted_ride(self):
        for status in (RidePost.CLOSED, RidePost.DELETED, RidePost.REMOVED):
            with self.subTest(status=status):
                victim = get_user_model().objects.create_user(
                    f"{status}@example.com", password=PASSWORD
                )
                post = self.post(seats=1, status=status)
                self.interest(post, rider=victim, status=RideInterest.ACCEPTED)
                victim.delete()
                post.refresh_from_db()
                self.assertEqual(post.status, status)

    def test_deleting_owner_account_with_accepted_riders_succeeds(self):
        owner2 = get_user_model().objects.create_user(
            "owner2@example.com", password=PASSWORD
        )
        Profile.objects.create(user=owner2, display_name="Leaving Owner")
        post = self.post(owner=owner2, seats=1, status=RidePost.FULL)
        self.interest(post, status=RideInterest.ACCEPTED)

        self._delete_account(owner2)

        self.assertFalse(RidePost.objects.filter(pk=post.pk).exists())


class StuckFullRidesMigrationTests(InterestTestData):
    def test_migration_reopens_only_full_rides_with_free_seats(self):
        stuck_empty = self.post(seats=1, status=RidePost.FULL)
        stuck_partial = self.post(
            departure=at(TOMORROW, 10), seats=2, status=RidePost.FULL
        )
        self.interest(stuck_partial, status=RideInterest.ACCEPTED)

        truly_full = self.post(
            departure=at(TOMORROW, 11), seats=1, status=RidePost.FULL
        )
        self.interest(truly_full, status=RideInterest.ACCEPTED)

        closed_empty = self.post(
            departure=at(TOMORROW, 12), seats=1, status=RidePost.CLOSED
        )

        reopen_migration.reopen_stuck_full_rides(apps, None)

        for post in (stuck_empty, stuck_partial, truly_full, closed_empty):
            post.refresh_from_db()
        self.assertEqual(stuck_empty.status, RidePost.OPEN)
        self.assertEqual(stuck_partial.status, RidePost.OPEN)
        self.assertEqual(truly_full.status, RidePost.FULL)
        self.assertEqual(closed_empty.status, RidePost.CLOSED)

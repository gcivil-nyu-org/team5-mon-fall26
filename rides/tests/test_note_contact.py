"""Bug #150 (a): phone numbers and email addresses written in other common
ways are refused in a ride note, while ordinary notes still pass."""

from django.urls import reverse

from rides import forms as ride_forms
from rides.forms import RidePostForm, contains_contact_details
from rides.models import RidePost

from .test_post_ride import NOW, RideTestData, next_quarter
from .test_show_interest import TOMORROW, InterestTestData


class ContactDetailsTests(RideTestData):
    def form(self, note):
        return RidePostForm(
            self.user, self.data(next_quarter(NOW, days=1), note=note), now=NOW
        )

    def assert_refused(self, note):
        form = self.form(note)
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors["note"], [ride_forms.NOTE_CONTACT])

    def test_the_issues_notes_are_refused(self):
        for note in ("QA text me 212/555/0199", "QA email qa.rider @ gmail.com"):
            with self.subTest(note=note):
                self.assert_refused(note)

    def test_phone_numbers_with_other_separators_are_refused(self):
        for note in (
            "212/555/0199",
            "212 / 555 / 0199",
            "212_555_0199",
            "(212)555-0199",
            "212.555.0199",
            "+1 212 555 0199",
            "call 1-212-555-0199 when close",
        ):
            with self.subTest(note=note):
                self.assert_refused(note)

    def test_email_addresses_written_out_are_refused(self):
        for note in (
            "qa.rider @ gmail.com",
            "qa.rider@ gmail.com",
            "qa.rider @gmail.com",
            "qa.rider@gmail . com",
            "qa.rider (at) gmail.com",
            "qa.rider [at] gmail.com",
            "qa.rider {at} gmail.com",
            "qa.rider(at)gmail(dot)com",
            "qa.rider [at] gmail [dot] com",
            "qa.rider at gmail dot com",
            "QA.RIDER AT GMAIL DOT COM",
            "me @ example.co.uk",
            "write to qa_rider+taxi @ mail.example.org please",
        ):
            with self.subTest(note=note):
                self.assert_refused(note)

    def test_ordinary_notes_are_still_fine(self):
        for note in (
            "Flight UA 1234 lands at 10:30, terminal 4, 2 bags",
            "Leaving 10:30, 11:45 or 12:15",
            "Meet at Penn Station by the clock",
            "Looking at Uber.com prices, splitting is cheaper",
            "Pickup at 5th Ave / 42nd St, 2 bags / 1 stroller",
            "Back on 12/05 or 12/06",
            "Meet @ 5pm at gate B12",
            "I'll be @ Penn St. Station",
            "Gate 4 at terminal 8, seats 2 and 3",
            "Room for 2 small bags.",
        ):
            with self.subTest(note=note):
                self.assertFalse(contains_contact_details(note), note)
                self.assertTrue(self.form(note).is_valid(), self.form(note).errors)


class EditedNoteContactTests(InterestTestData):
    """The issue's steps: Edit post, same rule as posting (US35)."""

    def test_edit_refuses_the_issues_notes(self):
        post = self.post(seats=2)
        self.client.force_login(self.owner)
        url = reverse("rides:edit_ride", args=[post.pk])
        for note in ("QA text me 212/555/0199", "QA email qa.rider @ gmail.com"):
            with self.subTest(note=note):
                response = self.client.post(
                    url,
                    {
                        "departure_at": f"{TOMORROW:%Y-%m-%d}T10:00",
                        "seats": "2",
                        "note": note,
                    },
                )
                self.assertContains(
                    response, "Remove the email address or phone number"
                )
        self.assertEqual(RidePost.objects.get(pk=post.pk).note, "")

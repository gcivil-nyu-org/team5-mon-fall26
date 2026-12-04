"""Bug #152: a line break counts as 1 character, as in the browser.

A textarea's maxlength counts a line break as 1 character, but the browser
sends it as \\r\\n (2). Text that fits the box must not be refused as too
long, and is stored with \\n line breaks."""

from django.test import SimpleTestCase
from django.urls import reverse

from rides.forms import (
    MESSAGE_TOO_LONG,
    NOTE_TOO_LONG,
    ContentReportForm,
    RideMessageForm,
    RidePostForm,
)
from rides.models import (
    MESSAGE_MAX_LENGTH,
    NOTE_MAX_LENGTH,
    REPORT_NOTE_MAX_LENGTH,
    ContentReport,
    RideMessage,
    RidePost,
)

from .test_report_content import ReportTestData
from .test_show_interest import NOW

REPORT_NOTE_TOO_LONG = f"Keep the note to {REPORT_NOTE_MAX_LENGTH} characters or fewer."


def multiline(length, line_break="\r\n"):
    """Text of `length` characters when each line break counts as 1 (the
    browser's count): lines of 9 letters, then letters up to the length."""
    lines = length // 10
    text = line_break.join(["y" * 9] * lines)
    return text + "z" * (length - (10 * lines - 1))


def stored(text):
    return text.replace("\r\n", "\n")


class MultilineHelperTests(SimpleTestCase):
    def test_multiline_counts_a_line_break_as_one(self):
        for length in (200, 201, 300, 500, 501):
            with self.subTest(length=length):
                text = multiline(length)
                self.assertIn("\r\n", text)
                self.assertEqual(len(stored(text)), length)
                self.assertEqual(len(text), length + text.count("\r\n"))


class LineBreakTests(ReportTestData):
    """self.owner (Early Bird) posted self.ride; self.rider (Night Owl), the
    signed-in user, is interested; self.to_rider is a message to the rider."""

    def send(self, text):
        url = reverse("rides:conversation", args=[self.ride.pk, self.rider.pk])
        return self.client.post(url, {"text": text})

    def new_post(self, note):
        return self.client.post(
            reverse("rides:post_ride"),
            {
                "pickup_zone": self.midtown.pk,
                "dropoff_zone": self.jfk.pk,
                "departure_at": "2026-11-12T10:00",
                "seats": "2",
                "note": note,
            },
        )

    def edit(self, note):
        self.client.force_login(self.owner)
        return self.client.post(
            reverse("rides:edit_ride", args=[self.ride.pk]),
            {"departure_at": "2026-11-12T10:00", "seats": "2", "note": note},
        )

    # Messages (US36): 500 characters
    def test_the_issues_message_of_ten_lines_is_sent(self):
        text = "\r\n".join(["m" * 49] * 10) + "!"  # 500 in the box
        self.assertEqual(self.send(text).status_code, 302)
        message = RideMessage.objects.get(sender=self.rider, text__startswith="m")
        self.assertEqual(message.text, stored(text))

    def test_a_message_at_the_limit_with_line_breaks_is_sent(self):
        text = multiline(MESSAGE_MAX_LENGTH)
        self.assertEqual(self.send(text).status_code, 302)
        message = RideMessage.objects.get(sender=self.rider, text__startswith="y")
        self.assertEqual(message.text, stored(text))
        self.assertEqual(len(message.text), MESSAGE_MAX_LENGTH)

    def test_a_message_one_over_the_limit_with_line_breaks_is_refused(self):
        response = self.send(multiline(MESSAGE_MAX_LENGTH + 1))
        self.assertContains(response, MESSAGE_TOO_LONG)
        self.assertFalse(RideMessage.objects.filter(text__startswith="y").exists())

    # Ride notes (US31 post, US35 edit): 200 characters
    def test_a_new_post_note_at_the_limit_with_line_breaks_is_saved(self):
        note = multiline(NOTE_MAX_LENGTH)
        response = self.new_post(note)
        post = RidePost.objects.get(owner=self.rider)
        self.assertRedirects(response, self.detail(post))
        self.assertEqual(post.note, stored(note))

    def test_a_new_post_note_one_over_the_limit_is_refused(self):
        response = self.new_post(multiline(NOTE_MAX_LENGTH + 1))
        self.assertContains(response, NOTE_TOO_LONG)
        self.assertFalse(RidePost.objects.filter(owner=self.rider).exists())

    def test_an_edited_note_at_the_limit_with_line_breaks_is_saved(self):
        note = multiline(NOTE_MAX_LENGTH)
        self.assertRedirects(self.edit(note), self.detail(self.ride))
        self.ride.refresh_from_db()
        self.assertEqual(self.ride.note, stored(note))

    def test_an_edited_note_one_over_the_limit_is_refused(self):
        response = self.edit(multiline(NOTE_MAX_LENGTH + 1))
        self.assertContains(response, NOTE_TOO_LONG)
        self.ride.refresh_from_db()
        self.assertEqual(self.ride.note, "Meet at the blue door")

    # Report notes (US38): 300 characters, on a post or a message
    def test_a_report_note_at_the_limit_with_line_breaks_is_saved(self):
        note = multiline(REPORT_NOTE_MAX_LENGTH)
        for send in (self.report_post, self.report_message):
            with self.subTest(report=send.__name__):
                self.assertEqual(send(note=note).status_code, 302)
        for report in ContentReport.objects.all():
            self.assertEqual(report.note, stored(note))
        self.assertEqual(ContentReport.objects.count(), 2)

    def test_the_issues_report_note_of_ten_lines_is_saved(self):
        note = "\r\n".join(["r" * 29] * 10)  # 299 in the box
        self.assertEqual(
            self.report_message(reason="other", note=note).status_code, 302
        )
        self.assertEqual(ContentReport.objects.get().note, stored(note))

    def test_a_report_note_one_over_the_limit_is_refused(self):
        for send in (self.report_post, self.report_message):
            with self.subTest(report=send.__name__):
                response = send(note=multiline(REPORT_NOTE_MAX_LENGTH + 1))
                self.assertContains(response, REPORT_NOTE_TOO_LONG)
        self.assertFalse(ContentReport.objects.exists())

    # A lone \r (old Mac line break) is a line break too
    def test_a_lone_carriage_return_becomes_a_line_break(self):
        forms = (
            (RideMessageForm({"text": "a\rb\r\nc"}), "text"),
            (ContentReportForm({"reason": "spam", "note": "a\rb\r\nc"}), "note"),
            (
                RidePostForm(
                    self.rider,
                    {
                        "pickup_zone": self.midtown.pk,
                        "dropoff_zone": self.jfk.pk,
                        "departure_at": "2026-11-12T10:00",
                        "seats": "2",
                        "note": "a\rb\r\nc",
                    },
                    now=NOW,
                ),
                "note",
            ),
        )
        for form, field in forms:
            with self.subTest(form=type(form).__name__):
                self.assertTrue(form.is_valid(), form.errors)
                self.assertEqual(form.cleaned_data[field], "a\nb\nc")

import re
from datetime import date, datetime, time, timedelta

from django import forms
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from reports.forms import NycDateTimeField
from zones.models import Zone
from zones.views import NYC_TZ, configure_zone_fields

from .models import (
    MAX_OPEN_POSTS,
    MAX_SEATS,
    MESSAGE_MAX_LENGTH,
    NOTE_MAX_LENGTH,
    REPORT_NOTE_MAX_LENGTH,
    ContentReport,
    RideInterest,
    RidePost,
)

MAX_DAYS_AHEAD = 14
STEP_MINUTES = 15


class MultilineField(forms.CharField):
    """Bug #152: a textarea's text with every line break as \\n.

    The box's maxlength counts a line break as 1 character, but the browser
    sends it as \\r\\n (2). \\r\\n and \\r become \\n before the length check, so
    the browser and the server count the same, and the text is stored that
    way."""

    def to_python(self, value):
        value = super().to_python(value)
        return value.replace("\r\n", "\n").replace("\r", "\n")


SAME_ZONES = "Choose a dropoff zone that is different from the pickup zone."
DEPARTURE_REQUIRED = "Enter the departure date and time."
DEPARTURE_PAST = "Choose a departure time in the future."
DEPARTURE_TOO_FAR = (
    f"Choose a departure time in the next {MAX_DAYS_AHEAD} days. "
    "You can post rides up to 2 weeks ahead."
)
DEPARTURE_STEP = "Choose a departure time on the quarter hour (:00, :15, :30 or :45)."
NOTE_TOO_LONG = f"Keep the note to {NOTE_MAX_LENGTH} characters or fewer."
NOTE_CONTACT = (
    "Remove the email address or phone number from the note. "
    "Other riders will see it."
)
TOO_MANY_OPEN = (
    f"You already have {MAX_OPEN_POSTS} upcoming shared rides (open or full), the "
    "most you can have at a time. You can post another once one of them has "
    "departed, or after you close or delete one."
)
TOO_FEW_SEATS = "Seats cannot be fewer than the riders already accepted."
EDIT_UNAVAILABLE = "Only an open, upcoming ride can be edited."

# Contact details riders might put in the note by mistake: an email address,
# or a phone number (10 or more digits, with or without separators).
# Bug #150: how strict these are was chosen by Shyam, PO to confirm; see
# docs/decisions.md. Change the two constants to make them looser or stricter.
# Characters that may sit between the digits of a phone number. Not ":" or
# ",", so a list of times ("10:30, 11:45, 12:15") stays allowed.
PHONE_SEPARATORS = r"\s().+/_\\-"
# Endings an email address written out with spaces, "(at)" or "dot" must
# have, so ordinary words around "at" aren't taken for one.
EMAIL_ENDINGS = "com|net|org|edu|gov|io|co|us|uk|ca|me|info|biz|app|dev|ai|ly|nyc"
EMAIL_IN_TEXT = re.compile(r"[^\s@]+@[^\s@]+\.[^\s@]+")
PHONE_IN_TEXT = re.compile(rf"(?:\d[{PHONE_SEPARATORS}]*){{10,}}")
_LOCAL = r"[a-z0-9._%+-]+"
_BRACKETED = r"\s*[(\[{{]\s*{word}\s*[)\]}}]\s*"
_DOT = rf"(?:\s*\.\s*|\s+dot\s+|{_BRACKETED.format(word='dot')})"
_DOMAIN = rf"[a-z0-9-]+(?:{_DOT}[a-z0-9-]+)*?{_DOT}(?:{EMAIL_ENDINGS})\b"
# "@" with spaces around it, or "(at)", "[at]", "{at}": "qa.rider @ gmail.com".
WRITTEN_EMAIL = re.compile(
    rf"{_LOCAL}(?:\s*@\s*|{_BRACKETED.format(word='at')}){_DOMAIN}", re.IGNORECASE
)
# A plain "at" only with a spelled-out "dot" ("qa.rider at gmail dot com"),
# so "Looking at Uber.com prices" is fine.
SPELLED_EMAIL = re.compile(
    rf"{_LOCAL}\s+at\s+[a-z0-9-]+(?:\s+dot\s+|{_BRACKETED.format(word='dot')})"
    rf"(?:[a-z0-9-]+{_DOT})*(?:{EMAIL_ENDINGS})\b",
    re.IGNORECASE,
)


def contains_contact_details(text):
    """True if the text has an email address or a phone number in it."""
    return any(
        pattern.search(text)
        for pattern in (EMAIL_IN_TEXT, WRITTEN_EMAIL, SPELLED_EMAIL, PHONE_IN_TEXT)
    )


def _quarter_floor(moment):
    moment = moment.replace(second=0, microsecond=0)
    return moment - timedelta(minutes=moment.minute % STEP_MINUTES)


def first_departure(now):
    """The earliest departure allowed: the first quarter hour after now."""
    return _quarter_floor(now.astimezone(NYC_TZ)) + timedelta(minutes=STEP_MINUTES)


def last_departure(now):
    """The latest departure allowed: the last quarter hour within 14 days."""
    return _quarter_floor(now.astimezone(NYC_TZ) + timedelta(days=MAX_DAYS_AHEAD))


def default_departure(now):
    """What the form starts at: a quarter hour at least 15 minutes away, so
    there is time to fill in the form before it passes."""
    soon = now.astimezone(NYC_TZ) + timedelta(minutes=STEP_MINUTES)
    floor = _quarter_floor(soon)
    return floor if floor == soon else floor + timedelta(minutes=STEP_MINUTES)


# Bug #135: Full posts count towards the limit of MAX_OPEN_POSTS, because a
# full post reopens when a seat frees up (undo acceptance, withdraw, account
# deletion), which could otherwise leave 4 open. Chosen by Shyam, PO to
# confirm; see docs/decisions.md. Remove RidePost.FULL to count open only.
COUNTED_TOWARDS_LIMIT = (RidePost.OPEN, RidePost.FULL)


def open_posts(user, now):
    """The user's posts that count towards the limit: open or full, and not
    yet departed."""
    return RidePost.objects.filter(
        owner=user, status__in=COUNTED_TOWARDS_LIMIT, departure_at__gt=now
    ).count()


class RidePostForm(forms.ModelForm):
    """US31 #93: "Post a shared ride". The owner and the status are set
    here, never taken from the request."""

    departure_at = NycDateTimeField(
        label="Departure date and time (New York time)",
        error_messages={"required": DEPARTURE_REQUIRED},
    )
    seats = forms.TypedChoiceField(
        label="Seats offered",
        choices=[(n, str(n)) for n in range(1, MAX_SEATS + 1)],
        coerce=int,
        initial=1,
        help_text="How many other riders can join you.",
    )
    note = MultilineField(
        label="Note (optional)",
        required=False,
        max_length=NOTE_MAX_LENGTH,
        error_messages={"max_length": NOTE_TOO_LONG},
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text="Don't include addresses, phone numbers, email addresses or "
        "other contact details. Other riders will see this note.",
    )

    class Meta:
        model = RidePost
        fields = ["pickup_zone", "dropoff_zone", "departure_at", "seats", "note"]
        labels = {"pickup_zone": "Pickup zone", "dropoff_zone": "Dropoff zone"}

    def __init__(self, user, *args, now=None, **kwargs):
        self.user = user
        self.now = now or timezone.now()
        super().__init__(*args, **kwargs)
        if "pickup_zone" in self.fields:
            configure_zone_fields(self, "pickup_zone", "dropoff_zone")
        self.fields["departure_at"].widget.attrs.update(
            {
                "step": str(STEP_MINUTES * 60),
                "min": f"{first_departure(self.now):%Y-%m-%dT%H:%M}",
                "max": f"{last_departure(self.now):%Y-%m-%dT%H:%M}",
            }
        )

    def clean_departure_at(self):
        departure = self.cleaned_data["departure_at"]
        if departure <= self.now:
            raise forms.ValidationError(DEPARTURE_PAST)
        if departure > self.now + timedelta(days=MAX_DAYS_AHEAD):
            raise forms.ValidationError(DEPARTURE_TOO_FAR)
        local = departure.astimezone(NYC_TZ)
        if local.minute % STEP_MINUTES or local.second or local.microsecond:
            raise forms.ValidationError(DEPARTURE_STEP)
        return departure

    def clean_note(self):
        note = self.cleaned_data["note"]
        if contains_contact_details(note):
            raise forms.ValidationError(NOTE_CONTACT)
        return note

    def clean(self):
        cleaned = super().clean()
        pickup = cleaned.get("pickup_zone")
        if pickup is not None and pickup == cleaned.get("dropoff_zone"):
            self.add_error("dropoff_zone", SAME_ZONES)
        if (
            self.instance._state.adding
            and open_posts(self.user, self.now) >= MAX_OPEN_POSTS
        ):
            raise forms.ValidationError(TOO_MANY_OPEN)
        return cleaned

    def save(self):
        """Save as an open post of this user. Returns None if the user
        reached the limit meanwhile: the count runs again with the user's
        row locked, so two posts sent at once can't make a 4th."""
        post = super().save(commit=False)
        post.owner = self.user
        post.status = RidePost.OPEN
        with transaction.atomic():
            get_user_model().objects.select_for_update().get(pk=self.user.pk)
            if open_posts(self.user, self.now) >= MAX_OPEN_POSTS:
                self.add_error(None, TOO_MANY_OPEN)
                return None
            post.save()
        return post


class RidePostEditForm(RidePostForm):
    """Use the posting rules for the three fields an owner may edit."""

    class Meta(RidePostForm.Meta):
        fields = ["departure_at", "seats", "note"]

    def clean_seats(self):
        seats = self.cleaned_data["seats"]
        if (
            self.instance.pk
            and seats
            < self.instance.interests.filter(status=RideInterest.ACCEPTED).count()
        ):
            raise forms.ValidationError(TOO_FEW_SEATS)
        return seats

    def save(self):
        """Recheck capacity and editability under the same post row lock."""
        with transaction.atomic():
            post = RidePost.objects.select_for_update().get(
                pk=self.instance.pk, owner=self.user
            )
            now = timezone.now()
            if post.status != RidePost.OPEN or post.departure_at <= now:
                self.add_error(None, EDIT_UNAVAILABLE)
                return None
            departure = self.cleaned_data["departure_at"]
            if departure <= now or departure > now + timedelta(days=MAX_DAYS_AHEAD):
                self.add_error(
                    "departure_at",
                    DEPARTURE_PAST if departure <= now else DEPARTURE_TOO_FAR,
                )
                return None
            seats = self.cleaned_data["seats"]
            accepted = post.interests.filter(status=RideInterest.ACCEPTED).count()
            if seats < accepted:
                self.add_error("seats", TOO_FEW_SEATS)
                return None
            post.departure_at = departure
            post.seats = seats
            post.note = self.cleaned_data["note"]
            post.status = RidePost.FULL if seats == accepted else RidePost.OPEN
            post.save(update_fields=["departure_at", "seats", "note", "status"])
        return post


def requested_departure(day, at_time, now):
    """US32 #94: the departure the "Post a shared ride" link from an empty
    search asks for (?date=&time=), rounded up to a quarter hour. Without a
    time it keeps the usual time of day. Anything unreadable, past or too
    far ahead gives the usual start."""
    usual = default_departure(now)
    try:
        wanted = date.fromisoformat(day)
        clock = time.fromisoformat(at_time) if at_time else usual.time()
    except (TypeError, ValueError):
        return usual
    moment = datetime.combine(wanted, clock, NYC_TZ)
    floor = _quarter_floor(moment)
    moment = floor if floor == moment else floor + timedelta(minutes=STEP_MINUTES)
    if first_departure(now) <= moment <= last_departure(now):
        return moment
    return usual


# ---- US32 #94: find shared rides ----

SEARCH_DATE_PAST = "Choose today or a later date."
SEARCH_DATE_TOO_FAR = f"Choose a date in the next {MAX_DAYS_AHEAD} days."


class RideSearchForm(forms.Form):
    """US32 #94: pickup, dropoff and date are required, the time is optional.
    Sent with GET, so a search can be bookmarked and linked to."""

    date = forms.DateField(
        label="Date",
        error_messages={"required": "Choose a date."},
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )
    time = forms.TimeField(
        label="Time (optional, New York time)",
        required=False,
        help_text="Shows rides leaving within 1 hour of it.",
        widget=forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
    )

    def __init__(self, *args, now=None, **kwargs):
        self.now = now or timezone.now()
        super().__init__(*args, **kwargs)
        # "from" and "to" match the other pages' links (?from=&to=).
        zones = {}
        for name, label in (("from", "Pickup zone"), ("to", "Dropoff zone")):
            zones[name] = forms.ModelChoiceField(
                queryset=Zone.objects.none(),
                label=label,
                error_messages={"required": f"Choose a {label.lower()}."},
            )
        self.fields = {**zones, **self.fields}
        configure_zone_fields(self, "from", "to")
        today = self.today()
        self.fields["date"].widget.attrs.update(
            {
                "min": today.isoformat(),
                "max": (today + timedelta(days=MAX_DAYS_AHEAD)).isoformat(),
            }
        )

    def today(self):
        return self.now.astimezone(NYC_TZ).date()

    def clean_date(self):
        day = self.cleaned_data["date"]
        if day < self.today():
            raise forms.ValidationError(SEARCH_DATE_PAST)
        if day > self.today() + timedelta(days=MAX_DAYS_AHEAD):
            raise forms.ValidationError(SEARCH_DATE_TOO_FAR)
        return day

    def clean(self):
        cleaned = super().clean()
        pickup = cleaned.get("from")
        if pickup is not None and pickup == cleaned.get("to"):
            self.add_error("to", SAME_ZONES)
        return cleaned


MESSAGE_EMPTY = "Write a message before sending."
MESSAGE_TOO_LONG = f"Keep your message to {MESSAGE_MAX_LENGTH} characters or fewer."


class RideMessageForm(forms.Form):
    """US36 #98: one message, 1 to 500 characters after trimming spaces."""

    text = MultilineField(
        label="Message",
        max_length=MESSAGE_MAX_LENGTH,
        strip=True,
        error_messages={"required": MESSAGE_EMPTY, "max_length": MESSAGE_TOO_LONG},
        widget=forms.Textarea(
            attrs={
                "rows": 1,
                "maxlength": MESSAGE_MAX_LENGTH,
                "required": True,
                "placeholder": "Write a message…",
                "autocomplete": "off",
            }
        ),
    )


class ContentReportForm(forms.ModelForm):
    """US38 #101: why a post or message is being reported."""

    class Meta:
        model = ContentReport
        fields = ["reason", "note"]
        field_classes = {"note": MultilineField}
        labels = {"reason": "Why are you reporting this?", "note": "Note (optional)"}
        help_texts = {
            "note": f"Up to {REPORT_NOTE_MAX_LENGTH} characters. Only admins see it."
        }
        widgets = {
            "reason": forms.RadioSelect,
            "note": forms.Textarea(
                attrs={"rows": 3, "maxlength": REPORT_NOTE_MAX_LENGTH}
            ),
        }
        error_messages = {
            "reason": {"required": "Choose a reason."},
            "note": {
                "max_length": f"Keep the note to {REPORT_NOTE_MAX_LENGTH} characters "
                "or fewer."
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # No empty "---------" choice in the radio list.
        self.fields["reason"].choices = ContentReport.REASON_CHOICES

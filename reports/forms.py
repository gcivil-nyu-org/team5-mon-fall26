from datetime import datetime
from datetime import timezone as dt_timezone

from django import forms
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from zones.models import Zone
from zones.views import NYC_TZ, shape_zone_ids

from .models import MAX_FARE, FareReport
from .review import DAILY_LIMIT, MAX_AGE, far_from_usual, reports_today

FARE_NOT_POSITIVE = "Enter a taxi fare above $0."
FARE_TOO_HIGH = "Enter a taxi fare of $500 or less."
QUOTE_NOT_POSITIVE = "Enter a rideshare quote above $0."
QUOTE_TOO_HIGH = "Enter a rideshare quote of $500 or less."
QUOTE_NEEDS_SERVICE = "Choose the rideshare service that gave this quote."
SERVICE_NEEDS_QUOTE = "Enter the price the rideshare service quoted."
RIDE_IN_FUTURE = "The ride time can't be in the future."
RIDE_TOO_OLD = "Report rides from the last 30 days only."
TIME_SKIPPED = (
    "That time doesn't exist in New York: the clocks jump from 2:00 to "
    "3:00 AM that night. Choose a time before 2:00 AM or from 3:00 AM."
)
DAILY_LIMIT_REACHED = (
    f"You can submit up to {DAILY_LIMIT} fare reports a day. Try again tomorrow."
)


class NycDateTimeField(forms.DateTimeField):
    """A date and time typed in New York time, whatever TIME_ZONE says."""

    widget = forms.DateTimeInput(
        attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
    )

    def prepare_value(self, value):
        with timezone.override(NYC_TZ):
            return super().prepare_value(value)

    def to_python(self, value):
        """Read the typed time as New York time (#149 a).

        Django refuses a time the clock change makes ambiguous or skips with
        a technical message, so the time is made aware here instead:
        - 1:00-1:59 AM on the night the clocks go back happens twice; we take
          the first one (daylight time), as a rider reporting "1:30 AM" most
          likely means the first time the clock showed it.
        - 2:00-2:59 AM on the night the clocks go forward doesn't exist; we
          say so in plain words.
        """
        if isinstance(value, datetime) and timezone.is_aware(value):
            return value
        with timezone.override(dt_timezone.utc):
            # Parsed as UTC only to get the typed wall-clock time back.
            parsed = super().to_python(value)
        if parsed is None:
            return None
        typed = parsed.replace(tzinfo=None)
        # fold=0 picks the first of two. Returned in UTC: Python never treats
        # an ambiguous New York time as equal to (or ordered against) a time
        # in another zone, which would break the 30-day and future checks.
        moment = typed.replace(tzinfo=NYC_TZ).astimezone(dt_timezone.utc)
        if moment.astimezone(NYC_TZ).replace(tzinfo=None) != typed:
            raise forms.ValidationError(TIME_SKIPPED, code="time_skipped")
        return moment


def _check_amount(value, not_positive, too_high):
    if value is not None and value <= 0:
        raise forms.ValidationError(not_positive)
    if value is not None and value > MAX_FARE:
        raise forms.ValidationError(too_high)
    return value


class FareReportForm(forms.ModelForm):
    """US24 #71: a fare report from a signed-in rider; the owner and the
    status are set here, never taken from the request."""

    ride_at = NycDateTimeField(label="Ride date and time (New York time)")

    class Meta:
        model = FareReport
        fields = [
            "pickup_zone",
            "dropoff_zone",
            "ride_at",
            "taxi_fare",
            "rideshare_service",
            "rideshare_quote",
        ]
        labels = {
            "pickup_zone": "Pickup zone",
            "dropoff_zone": "Dropoff zone",
            "taxi_fare": "Taxi fare before tip ($)",
            "rideshare_service": "Rideshare service (optional)",
            "rideshare_quote": "Rideshare quote ($, optional)",
        }
        help_texts = {
            "taxi_fare": "What you paid in total, including tolls and surcharges, "
            "minus the tip. This matches the fare before tip the map shows.",
            "rideshare_quote": "The Uber or Lyft price you were quoted for the "
            "same trip at the same time.",
        }

    def __init__(self, user, *args, now=None, **kwargs):
        self.user = user
        self.now = now or timezone.now()
        super().__init__(*args, **kwargs)
        on_map = Zone.objects.filter(zone_id__in=shape_zone_ids()).order_by(
            "borough", "name"
        )
        for name in ("pickup_zone", "dropoff_zone"):
            self.fields[name].queryset = on_map
            self.fields[name].label_from_instance = (
                lambda zone: f"{zone.name} ({zone.borough})"
            )
        self.fields["rideshare_service"].choices = [
            ("", "None")
        ] + FareReport.SERVICE_CHOICES
        for name in ("taxi_fare", "rideshare_quote"):
            self.fields[name].widget.attrs.update({"min": "0.01", "step": "0.01"})

    def clean_taxi_fare(self):
        return _check_amount(
            self.cleaned_data["taxi_fare"], FARE_NOT_POSITIVE, FARE_TOO_HIGH
        )

    def clean_rideshare_quote(self):
        return _check_amount(
            self.cleaned_data["rideshare_quote"], QUOTE_NOT_POSITIVE, QUOTE_TOO_HIGH
        )

    @property
    def editing(self):
        return self.instance.pk is not None

    def clean_ride_at(self):
        ride_at = self.cleaned_data["ride_at"]
        if ride_at > self.now:
            raise forms.ValidationError(RIDE_IN_FUTURE)
        # US25 #72: an edit counts the 30 days from when the report was made,
        # so a report keeps its ride time however late it is corrected.
        reported = self.instance.created_at if self.editing else self.now
        if ride_at < reported - MAX_AGE:
            raise forms.ValidationError(RIDE_TOO_OLD)
        return ride_at

    def clean(self):
        cleaned = super().clean()
        # The daily limit is on new reports; editing one adds nothing.
        if not self.editing and reports_today(self.user, self.now) >= DAILY_LIMIT:
            raise forms.ValidationError(DAILY_LIMIT_REACHED)
        service = cleaned.get("rideshare_service")
        quote = cleaned.get("rideshare_quote")
        if quote is not None and not service:
            self.add_error("rideshare_service", QUOTE_NEEDS_SERVICE)
        if service and quote is None and "rideshare_quote" not in self.errors:
            self.add_error("rideshare_quote", SERVICE_NEEDS_QUOTE)
        return cleaned

    def save(self):
        """Set the owner and run the review check, on a new report and
        again after every edit (US25 #72)."""
        with transaction.atomic():
            user = get_user_model().objects.select_for_update().get(pk=self.user.pk)
            if not user.is_active:
                self.add_error(None, "This account is suspended.")
                return None
            report = super().save(commit=False)
            if report.pk is not None:
                current = FareReport.objects.select_for_update().get(pk=report.pk)
                if current.status == FareReport.REMOVED:
                    self.add_error(None, "This report was removed by a moderator.")
                    return None
            report.user = self.user
            # #140: the Uber/Lyft quote is checked too; the view says which
            # price looked wrong.
            self.far_from_usual = far_from_usual(
                report.pickup_zone_id,
                report.dropoff_zone_id,
                report.ride_at,
                report.taxi_fare,
                report.rideshare_quote,
            )
            report.status = (
                FareReport.HELD if self.far_from_usual else FareReport.VISIBLE
            )
            if report.pk is None:
                report.save()
            else:
                report.save(
                    update_fields=[
                        "pickup_zone",
                        "dropoff_zone",
                        "ride_at",
                        "taxi_fare",
                        "rideshare_service",
                        "rideshare_quote",
                        "status",
                    ]
                )
        return report

"""US24 #71: the rules that decide whether a fare report is shown or held."""

from datetime import datetime, time, timedelta

from django.utils import timezone

from zones.stats import rideshare_route_stats, route_stats
from zones.views import NYC_TZ

from .models import FareReport

DAILY_LIMIT = 10
MAX_AGE = timedelta(days=30)
# Held when the fare is below a third of the route's average, or above 3 times.
OUTLIER_FACTOR = 3


# The prices far_from_usual() can name.
TAXI = "taxi"
RIDESHARE = "rideshare"


def _is_far(amount, stats):
    """True when amount is below a third, or above 3 times, the average.
    Too few past trips (enough_data False) means nothing to compare with."""
    if amount is None or not stats["enough_data"]:
        return False
    average = stats["fare_avg"]
    return amount * OUTLIER_FACTOR < average or amount > average * OUTLIER_FACTOR


def far_from_usual(
    pickup_zone_id, dropoff_zone_id, ride_at, taxi_fare, rideshare_quote=None
):
    """Which prices are far from the route's historical average at the
    ride's day of week (Monday=0) and hour, in NYC time: [TAXI], [RIDESHARE],
    both, or []. The taxi fare is compared with taxi trips (route_stats), the
    Uber/Lyft quote with Uber and Lyft trips (rideshare_route_stats, #140).
    """
    local = ride_at.astimezone(NYC_TZ)
    day, hour = local.weekday(), local.hour
    far = []
    if _is_far(taxi_fare, route_stats(pickup_zone_id, dropoff_zone_id, day, hour)):
        far.append(TAXI)
    if rideshare_quote is not None and _is_far(
        rideshare_quote,
        rideshare_route_stats(pickup_zone_id, dropoff_zone_id, day, hour),
    ):
        far.append(RIDESHARE)
    return far


def review_status(
    pickup_zone_id, dropoff_zone_id, ride_at, taxi_fare, rideshare_quote=None
):
    """HELD when the taxi fare or the Uber/Lyft quote is far from usual (see
    far_from_usual), else VISIBLE. A route with too few trips at that hour
    has nothing to compare with, so that price doesn't hold the report."""
    if far_from_usual(
        pickup_zone_id, dropoff_zone_id, ride_at, taxi_fare, rideshare_quote
    ):
        return FareReport.HELD
    return FareReport.VISIBLE


def start_of_today(now):
    """Midnight today in NYC: the daily limit resets then."""
    local = now.astimezone(NYC_TZ)
    return datetime.combine(local.date(), time.min, tzinfo=NYC_TZ)


def reports_today(user, now):
    return FareReport.objects.filter(
        user=user, created_at__gte=start_of_today(now)
    ).count()


# ---- US44 #118: staff approve or remove held reports ----


def _set_status(reports, status, staff_email, reason, now):
    """Give every report in `reports` not already at `status` that status,
    with who, when and the reason. Returns how many changed."""
    return reports.exclude(status=status).update(
        status=status,
        reviewed_by=staff_email,
        reviewed_at=now or timezone.now(),
        review_reason=reason.strip(),
    )


def approve(reports, staff_email, reason="", now=None):
    """Make the reports visible: they count in the rider reports summary
    (US26) from the next request."""
    return _set_status(reports, FareReport.VISIBLE, staff_email, reason, now)


def remove(reports, staff_email, reason="", now=None):
    """Hide the reports from every public view; their owners see
    "Removed by a moderator" on My fare reports."""
    return _set_status(reports, FareReport.REMOVED, staff_email, reason, now)


def usual_fare(report):
    """The route's historical average fare at the report's day of week and
    hour (New York time), as route_stats gives it, for staff to compare."""
    local = report.ride_at.astimezone(NYC_TZ)
    return route_stats(
        report.pickup_zone_id, report.dropoff_zone_id, local.weekday(), local.hour
    )


def usual_rideshare_fare(report):
    """The route's historical Uber/Lyft average at the report's day of week
    and hour (New York time), to compare with its quote (#140)."""
    local = report.ride_at.astimezone(NYC_TZ)
    return rideshare_route_stats(
        report.pickup_zone_id, report.dropoff_zone_id, local.weekday(), local.hour
    )

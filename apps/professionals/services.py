from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.db.models import Q
from django.utils import timezone

from apps.booking.constants import PENDING_PAYMENT_TIMEOUT
from apps.booking.models import Booking

KTM = ZoneInfo("Asia/Kathmandu")
SLOT_MINUTES = 60


def _booked_ranges(professional, date):
    day_start = datetime.combine(date, time.min, tzinfo=KTM)
    day_end = day_start + timedelta(days=1)
    qs = Booking.objects.filter(
        professional=professional,
        start__lt=day_end, end__gt=day_start,
    ).filter(
        Q(status__in=(Booking.Status.CONFIRMED, Booking.Status.IN_PROGRESS))
        | Q(
            status=Booking.Status.PENDING_PAYMENT,
            created_at__gt=timezone.now() - PENDING_PAYMENT_TIMEOUT,
        )
    )
    return [(b.start, b.end) for b in qs]


def _overlaps(ranges, start, end):
    return any(s < end and e > start for s, e in ranges)


def is_slot_available(professional, start, end):
    start = start.astimezone(KTM)
    end = end.astimezone(KTM)
    if _overlaps(_booked_ranges(professional, start.date()), start, end):
        return False
    windows = professional.availability.filter(day_of_week=start.weekday())
    for w in windows:
        ws = datetime.combine(start.date(), w.start_time, tzinfo=KTM)
        we = datetime.combine(start.date(), w.end_time, tzinfo=KTM)
        elapsed = (start - ws).total_seconds()
        if (
            start >= ws
            and end <= we
            and elapsed % (SLOT_MINUTES * 60) == 0
        ):
            return True
    return False


def available_slots(professional, date):
    booked = _booked_ranges(professional, date)
    slots = []
    for w in professional.availability.filter(day_of_week=date.weekday()):
        t = datetime.combine(date, w.start_time, tzinfo=KTM)
        window_end = datetime.combine(date, w.end_time, tzinfo=KTM)
        while t + timedelta(minutes=SLOT_MINUTES) <= window_end:
            slot_end = t + timedelta(minutes=SLOT_MINUTES)
            if t > datetime.now(KTM) and not _overlaps(booked, t, slot_end):
                slots.append(t.isoformat())
            t += timedelta(minutes=SLOT_MINUTES)
    return sorted(slots)
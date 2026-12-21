"""Read only configured iCalendar sources. Never follow links inside events."""

from datetime import datetime, time, timedelta
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

import recurring_ical_events
from icalendar import Calendar


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def read_source(source):
    limit = 5_000_000
    if source.startswith(("https://", "webcal://")):
        url = source.replace("webcal://", "https://", 1)
        if urlsplit(url).username is not None:
            raise ValueError("Use a private subscription URL")
        stream = build_opener(NoRedirect).open(
            Request(url, headers={"Accept": "text/calendar"}), timeout=7
        )
    else:
        path = Path(source).expanduser()
        if not path.is_absolute() or path.suffix.lower() != ".ics":
            raise ValueError("Expected an absolute .ics path")
        stream = path.open("rb")
    with stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("Calendar is too large")
    return raw


def events(raw, now):
    zone = now.tzinfo
    start = datetime.combine(now.date(), time.min, zone)
    end = start + timedelta(days=2)

    def local(value):
        if isinstance(value, datetime):
            return (
                value.astimezone(zone) if value.tzinfo else value.replace(tzinfo=zone)
            )
        return datetime.combine(value, time.min, zone)

    cal = Calendar.from_ical(raw)
    for event in recurring_ical_events.of(cal).between(start, end):
        if event.get("STATUS") == "CANCELLED":
            continue
        value = event.decoded("DTSTART")
        begin = local(value)
        finish = local(event.decoded("DTEND")) if "DTEND" in event else begin
        if begin >= end or finish <= start:
            continue
        yield (
            (str(event.get("UID", "")), begin.isoformat()),
            {
                "title": str(event.get("SUMMARY") or "Busy")[:180],
                "location": str(event.get("LOCATION", ""))[:300],
                "allDay": not isinstance(value, datetime),
                "start": begin.isoformat(),
                "end": finish.isoformat(),
            },
        )


def agenda(sources, now):
    found, failed = {}, []
    for label, source in sources.items():
        try:
            rows = list(events(read_source(source), now))
        except Exception:  # noqa: BLE001 - isolate malformed provider feeds
            # Subscription URLs can contain credentials. Don't log provider exceptions.
            failed.append(label)
            continue
        for key, item in rows:
            found.setdefault(
                key if key[0] else (item["title"], key[1]), dict(item, calendar=label)
            )
    return {
        "events": sorted(
            found.values(), key=lambda e: datetime.fromisoformat(e["start"])
        ),
        "failed": failed,
        "configured": bool(sources),
    }

"""Local jobs share one worker. No scheduled inference or API writes."""

from ..plugins import family, github


def alerts(ctx, now):
    today = now.date()
    if "family" in ctx.plugins:
        yield from family.alerts(ctx.store.records("family"), now)
    if "engineering" in ctx.plugins:
        yield from github.failures(ctx.settings.get("github_repos", []))
        if now.hour >= 8 and any(
            r["kind"] == "study" and r["day"] == str(today)
            for r in ctx.store.records("engineering")
        ):
            yield ("study", today), "Certification study is on today's schedule."
    if (
        "health" in ctx.plugins
        and today.weekday() == 6
        and now.hour >= 18
        and ctx.store.records("health")
    ):
        yield ("health", today), "Your seven-day health report is ready in Mai."
    if "planning" in ctx.plugins and now.hour >= 19 and ctx.store.records("planning"):
        yield (
            ("planning", today),
            "Time for a quick debrief. Tomorrow will appreciate the head start.",
        )

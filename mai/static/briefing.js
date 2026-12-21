import { choose } from "./travel.js";
import { updateReminder } from "./reminders.js";
const el = (id) => document.getElementById(id);
const set = (id, text) => (el(id).textContent = text);
export function render({ agenda, planner, zone, ai, now }) {
  const format = (date, opts) =>
    new Date(date).toLocaleString("en-US", { timeZone: zone, ...opts });
  const hour = Number(now.slice(11, 13));
  set("date", format(now, { weekday: "long", month: "long", day: "numeric" }));
  set(
    "greeting",
    "Good " + (hour < 12 ? "morning" : hour < 18 ? "afternoon" : "evening"),
  );
  const time = (e) =>
    format(
      e.start,
      e.allDay
        ? { weekday: "short" }
        : { weekday: "short", hour: "numeric", minute: "2-digit" },
    ) + (e.allDay ? " · All day" : "");
  const upcoming = agenda.events.filter(
    (e) => Math.max(Date.parse(e.end), Date.parse(e.start)) >= Date.parse(now),
  );
  const next = upcoming.find((e) => !e.allDay) || upcoming[0];
  const empty = !agenda.configured
    ? "No calendars linked"
    : agenda.failed.length
      ? "Schedule incomplete"
      : "No more events through tomorrow";
  set("next", next?.title || empty);
  set(
    "when",
    next
      ? time(next) + " · " + next.calendar
      : agenda.configured
        ? "Check your agenda below."
        : "Add calendar subscriptions in settings.toml.",
  );
  el("route").hidden = !next?.location;
  el("route").onclick = () => choose(next.location);
  set(
    "status",
    zone +
      (agenda.failed.length
        ? " · Cannot read " + agenda.failed.join(", ")
        : ""),
  );
  el("meetings").replaceChildren();
  for (const event of upcoming) {
    const row = document.createElement("article");
    for (const value of [time(event), event.title, event.calendar]) {
      const item = document.createElement("span");
      item.textContent = value;
      row.append(item);
    }
    if (event.location) {
      const button = document.createElement("button");
      button.textContent = event.location;
      button.onclick = () => choose(event.location);
      row.append(button);
    }
    el("meetings").append(row);
  }
  const ready = planner.status === "ready";
  set(
    "progress",
    ready
      ? planner.work + " min active · " + planner.study + " h study"
      : planner.status === "disconnected"
        ? "Planner not linked"
        : "Planner unavailable",
  );
  set(
    "nudge",
    ready ? planner.message : "Check your Daybook connection on the PC.",
  );
  const briefing = [
    el("greeting").textContent,
    next ? next.title + ", " + time(next) : empty,
    agenda.failed.length ? "Some calendars could not load." : "",
    planner.message,
  ]
    .filter(Boolean)
    .join(". ");
  el("cloudLabel").hidden = !ai;
  if (!ai) el("cloud").checked = false;
  set(
    "privacy",
    ai
      ? "Voice submits automatically. Browser speech may use online services. General questions go to OpenAI and may incur charges."
      : "Browser speech may use online services. Ask about your schedule or planner. General questions require an API key.",
  );
  el("pair").hidden = true;
  el("workspace").hidden = false;
  el("lock").hidden = false;
  updateReminder(planner, now);
  return briefing;
}

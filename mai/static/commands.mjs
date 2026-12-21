import { toolIntent } from "./tools/voice.mjs";
// Only explicitly recognized actions can populate device handoffs.
// Model output is display-only and never runs as a command.
export function intent(input) {
  const text = input
    .trim()
    .replace(/^(?:hey\s+)?mai[, ]+/i, "")
    .replace(/[.?!]+$/, "");
  const tool = toolIntent(text);
  if (tool) return tool;
  if (
    /^(?:what(?:'s| is) my day (?:looking )?like|how does (?:my day|today) look|what do i have (?:going on )?today|give me (?:my |a )?(?:daily |morning )?briefing)$/i.test(
      text,
    )
  )
    return { type: "brief" };
  if (
    /^(?:how many calories|what(?:'s| is) my calorie (?:balance|total)|calories (?:left|remaining)|show my calories)\b/i.test(
      text,
    )
  )
    return { type: "calories" };
  const utility = text.match(/^open (?:the )?(calculator|notepad)$/i);
  if (utility) return { type: "desktop", app: utility[1].toLowerCase() };
  const list = text.match(
    /^(?:add (.+?) to|read|show|what's on) (?:my )?(shopping|grocery|household) list$/i,
  );
  if (list)
    return {
      type: "list",
      kind: list[2].toLowerCase() === "household" ? "household" : "shopping",
      add: list[1],
    };
  const goal = text.match(
    /^(?:set|change) (?:my )?(?:daily )?calorie goal (?:to |at )?([0-9,]+)(?: calories)?$/i,
  );
  if (goal) return { type: "goal", value: goal[1].replaceAll(",", "") };
  if (
    /^(?:(?:for )?(?:breakfast|lunch|dinner|snack)\b|i (?:ate|had|drank) |log (?:my )?(?:meal|breakfast|lunch|dinner|snack)\b)/i.test(
      text,
    )
  )
    return { type: "meal", value: text };
  if (
    /^(?:what(?:'s| is) (?:on )?my (?:agenda|schedule)|read (?:my )?briefing|(?:what|when)(?:'s| is) my next (?:meeting|appointment)|(?:show|read) my meetings)(?: today)?$/i.test(
      text,
    )
  )
    return { type: "brief" };
  if (/\b(?:daybook|my planner|my study goal|my workout goal)\b/i.test(text))
    return { type: "planner" };
  const trip = text.match(
    /^(?:navigate to|directions to|take me to|drive to) (.+)$/i,
  );
  if (trip) return { type: "trip", value: trip[1] };
  const sms = text.match(/^(?:text|message|send a text to) (.+)$/i);
  if (sms) return { type: "draft", value: sms[1] };
  return { type: "question" };
}

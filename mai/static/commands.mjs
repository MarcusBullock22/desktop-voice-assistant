// Only explicitly recognized actions can populate device handoffs.
// Model output is display-only and never runs as a command.
export function intent(input) {
  const text = input
    .trim()
    .replace(/^(?:hey\s+)?mai[, ]+/i, "")
    .replace(/[.?!]+$/, "");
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

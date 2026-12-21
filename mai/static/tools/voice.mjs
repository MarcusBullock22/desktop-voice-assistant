// Route personal requests before the general question provider.
export function toolIntent(text) {
  const water = text.match(
    /^(?:log|add|i drank) (\d+(?:\.\d+)?) (ml|milliliters?|oz|ounces?)(?: of)? water$/i,
  );
  if (water)
    return {
      type: "tool",
      name: "health",
      action: "water",
      data: {
        ml: String(
          Math.round(Number(water[1]) * (/^o/i.test(water[2]) ? 29.57353 : 1)),
        ),
      },
    };
  const purchase = text.match(
    /^i spent \$?([\d.]+)(?: dollars?)? (?:at|on) (.+)$/i,
  );
  if (/^i spent\b/i.test(text))
    return {
      type: "tool",
      name: "finance",
      form: "purchase",
      data: purchase ? { amount: purchase[1], label: purchase[2] } : {},
    };
  const jira = text.match(
    /^(?:create|draft) (?:a )?jira ticket(?: for| about)?\s*(.*)$/i,
  );
  if (jira)
    return {
      type: "tool",
      name: "engineering",
      form: "ticket",
      data: { title: jira[1] },
    };
  const route = new Map([
    ["plan my day", ["planning", "plan"]],
    ["evening debrief", ["planning", "evening"]],
    ["weekly health report", ["health", "weekly"]],
    ["monthly spending", ["finance", "report"]],
    ["weekly accomplishments", ["engineering", "report"]],
    ["family agenda", ["family", "report"]],
  ]).get(text.toLowerCase());
  if (route) return { type: "tool", name: route[0], action: route[1] };
}

export async function handleTool(tools, command, respond) {
  if (!(await tools.select(command.name)))
    return respond("That tool is unavailable.");
  if (command.form) {
    const section = document.querySelector(
      '#moduleForms [data-action="' + command.form + '"]',
    );
    section.open = true;
    for (const [key, value] of Object.entries(command.data))
      section.querySelector("form").elements.namedItem(key).value = value;
    section.scrollIntoView({ block: "center" });
    return respond("Draft ready. Review the details before continuing.");
  }
  const result = await tools.run(command.action, command.data);
  if (result) respond(result.text);
}

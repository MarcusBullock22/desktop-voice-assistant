import test from "node:test";
import assert from "node:assert/strict";
import { directions, messageLink } from "../mai/static/routes.mjs";
const place = "123 Main & 4th #2, Queens";
for (const [provider, host, key] of [
  ["Waze", "waze.com", "q"],
  ["Google Maps", "www.google.com", "destination"],
  ["Apple Maps", "maps.apple.com", "daddr"],
]) {
  test(provider, () => {
    const url = new URL(directions(provider, place));
    assert.equal(url.hostname, host);
    assert.equal(url.searchParams.get(key), place);
    assert.equal(directions(provider, "  "), "");
  });
}
test("coordinates and draft recipients", () => {
  assert.match(directions("Waze", "40.75, -73.98"), /ll=40.75,-73.98/);
  assert.equal(messageLink("+1 (212) 555-0100"), "sms:+12125550100");
  assert.equal(messageLink("5550100?body=text"), "");
});
import { intent } from "../mai/static/commands.mjs";
test("local requests are routed before OpenAI", () => {
  assert.equal(intent("Hey Mai, what is my next meeting?").type, "brief");
  assert.equal(intent("How is my planner?").type, "planner");
  assert.equal(intent("Navigate to 87 Park Place.").value, "87 Park Place");
  assert.equal(intent("Text Sam hello").type, "draft");
  assert.equal(intent("How does a join work?").type, "question");
});
import { wakeTurn } from "../mai/static/wake.mjs";
test("wake phrase accepts one command and expires", () => {
  assert.deepEqual(wakeTurn("I said hey Mai", 100), {});
  assert.equal(
    wakeTurn("Hey Mai, read my briefing", 100).text,
    "read my briefing",
  );
  const { deadline } = wakeTurn("Hey Mai!", 100);
  assert.equal(wakeTurn("How are you?", 500, deadline).text, "How are you?");
  assert.deepEqual(wakeTurn("unrelated", 8000, deadline), {});
});
import { contactShortcut } from "../mai/static/routes.mjs";
test("Messages handoff only passes draft text", () => {
  const link = new URL(contactShortcut("12 & 5? #1"));
  assert.equal(link.searchParams.get("text"), "12 & 5? #1");
  assert.equal(link.searchParams.get("name"), "Mai Message");
  assert.equal(contactShortcut(" "), "");
});
import { healthLink } from "../mai/static/routes.mjs";
test("meal and goal stay local; shortcut receives only confirmed energy", () => {
  assert.equal(intent("For breakfast I had 2 eggs and a coffee").type, "meal");
  assert.equal(intent("Set my daily calorie goal to 1,900").value, "1900");
  const link = new URL(healthLink(189));
  assert.equal(link.searchParams.get("text"), "189");
  assert.equal(healthLink("memo"), "");
});
import { mealReceipt } from "../mai/static/totals.mjs";
test("daily summary intents and meal confirmations", () => {
  assert.equal(intent("Hey Mai, what's my day looking like?").type, "brief");
  assert.equal(intent("How many calories do I have left?").type, "calories");
  assert.match(
    mealReceipt(510, { added: true, total: 799, goal: 1900 }),
    /799 calories. 1,101 calories remaining/,
  );
  assert.match(
    mealReceipt(510, { added: false, total: 799, goal: 1900 }),
    /already counted/,
  );
});
test("workspace requests stay local", () => {
  assert.equal(intent("Log 16 ounces of water").data.ml, "473");
  assert.equal(intent("I spent $25 at Target").form, "purchase");
  assert.equal(
    intent("Draft a Jira ticket for cache misses").data.title,
    "cache misses",
  );
  assert.equal(intent("plan my day").action, "plan");
});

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

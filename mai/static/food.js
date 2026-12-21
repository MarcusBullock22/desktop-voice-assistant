import { mealReceipt } from "./totals.mjs";
import { healthLink } from "./routes.mjs";
const field = (id) => document.getElementById(id);
export function foodPanel(api, refresh, respond) {
  let ai = false;
  let draft,
    version = 0;
  const health = field("health");
  health.onclick = () => {
    setTimeout(() => {
      health.hidden = true;
      health.removeAttribute("href");
    }, 0);
  };
  const status = (message) => (field("foodStatus").textContent = message);
  function reset() {
    field("foodAI").hidden = true;
    field("suggestion").textContent = "";
    draft = null;
    version++;
    field("addFood").disabled = true;
    field("portions").textContent = "";
    field("kcal").value = "";
  }
  field("meal").oninput = reset;
  async function preview(text) {
    reset();
    health.hidden = true;
    const request = version;
    field("meal").value = text;
    field("food").scrollIntoView();
    if (!text.trim()) return status("Enter a meal first.");
    try {
      const result = await api("/api/meals/estimate", { description: text });
      if (request !== version) return;
      draft = {
        id: crypto.randomUUID().replaceAll("-", ""),
        day: result.day,
        description: text,
      };
      field("portions").textContent =
        result.items.join(" · ") +
        (result.unknown.length ? " · Check: " + result.unknown.join(", ") : "");
      field("foodAI").hidden = !ai || !result.unknown.length;
      field("kcal").value = result.calories ?? "";
      field("addFood").disabled = !result.enabled;
      status(
        result.enabled
          ? "Review the total before saving."
          : "Daybook writes are off.",
      );
      respond(
        result.calories
          ? "About " +
              result.calories +
              " calories. Check the portions before saving."
          : "I need a total for this meal. Check the portions and enter the calories.",
      );
    } catch (e) {
      status(e.message);
    }
  }
  field("foodAI").onclick = async () => {
    const pending = draft;
    if (
      !pending ||
      !confirm(
        "Send your meal description to OpenAI for a rough estimate? API charges may apply. The memo and planner are excluded.",
      )
    )
      return;
    field("foodAI").disabled = true;
    try {
      const result = await api("/api/ask", {
        question:
          "Give an approximate total in kcal and list assumed portions for this entire meal. Mention uncertainties. Food description: " +
          pending.description,
        tone: "direct",
        memory: false,
      });
      if (pending === draft)
        field("suggestion").textContent =
          result.answer + " Review and enter the full calorie amount below.";
    } catch (e) {
      status(e.message);
    } finally {
      field("foodAI").disabled = false;
    }
  };
  field("estimate").onclick = () => preview(field("meal").value);
  field("addFood").onclick = async () => {
    if (!draft) return;
    const calories = Number(field("kcal").value);
    if (!Number.isInteger(calories) || calories < 1)
      return status("Enter whole calories.");
    const pending = draft;
    field("addFood").disabled = true;
    try {
      const saved = await api("/api/meals/save", {
        ...pending,
        confirmed: true,
        calories,
        memo: field("memo").value,
      });
      if (draft === pending) {
        reset();
        field("meal").value = field("memo").value = "";
      }
      if (saved.added && !draft) {
        health.href = healthLink(calories);
        health.textContent =
          "Send " + calories + " kcal to Mai Calories on iPhone ↗";
        health.hidden = false;
      }
      const receipt = mealReceipt(calories, saved);
      status(receipt);
      respond(receipt);
      await refresh();
    } catch {
      status(
        "Check Daybook before retrying. A new day requires a fresh estimate.",
      );
      if (draft === pending) field("addFood").disabled = false;
    }
  };
  field("changeGoal").onclick = async () => {
    const calories = Number(field("goal").value);
    if (
      !Number.isInteger(calories) ||
      calories < 1 ||
      !confirm("Change Daybook's daily goal to " + calories + " kcal?")
    )
      return;
    try {
      await api("/api/meals/goal", { calories, confirmed: true });
      status("Goal saved.");
      await refresh();
    } catch (e) {
      status(e.message);
    }
  };
  return {
    preview,
    update({ planner, mealWrites, ai: available }) {
      ai = available;
      field("balance").textContent =
        planner.status === "ready"
          ? (planner.calories ?? 0) +
            " kcal logged" +
            (planner.goal
              ? " · Goal " +
                planner.goal +
                " · " +
                Math.abs(planner.goal - (planner.calories ?? 0)) +
                (planner.calories > planner.goal ? " over" : " remaining")
              : "")
          : "Connect Daybook to see totals.";
      field("changeGoal").disabled = !mealWrites;
      if (!mealWrites) status("Daybook writes are off.");
    },
  };
}

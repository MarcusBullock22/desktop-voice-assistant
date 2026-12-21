import { handleTool } from "./tools/voice.mjs";
import { setupTools } from "./tools/panel.js";
import "./nearby.js";
import { followups } from "./followup.js";
import { lists } from "./lists.js";
import { foodPanel } from "./food.js";
import { setupWake } from "./wake.mjs";
import { render } from "./briefing.js";
import { enableVoice, speak } from "./speech.js";
import { intent } from "./commands.mjs";
import { choose } from "./travel.js";
const el = (id) => document.getElementById(id);
const set = (id, text) => (el(id).textContent = text);
let snapshot;
let briefing = "",
  loading = false;

async function api(path, data) {
  const response = await fetch(
    path,
    data
      ? {
          method: "POST",
          headers: { "X-Mai": "1", "Content-Type": "application/json" },
          body: JSON.stringify(data),
        }
      : {},
  );
  if (response.status === 401) {
    if (!el("workspace").hidden) location.reload();
    el("pair").hidden = false;
    if (path === "/api/today") return;
    throw Error("Check your pairing key.");
  }
  if (response.status === 402)
    throw Error(
      "Monthly request or cost limit reached. Check the PC budget settings.",
    );
  if (
    !response.ok &&
    response.headers.get("content-type")?.includes("application/json")
  ) {
    const body = await response.json();
    throw Error(body.error || "Request unavailable.");
  }
  if (!response.ok)
    throw Error(
      response.status === 429
        ? "Please wait a few seconds before asking again."
        : "Mai could not complete that request.",
    );
  return response.json();
}

const tools = setupTools(api);
const listAction = lists(api, respond);
const food = foodPanel(api, refresh, respond);
async function refresh() {
  if (loading) await loading;
  loading = loadSnapshot();
  return loading;
}
async function loadSnapshot() {
  try {
    const result = await api("/api/today");
    if (result) {
      if (!snapshot) tools.load();
      snapshot = result;
      el("traffic").hidden = !(
        result.trafficEnabled && result.briefing.destination
      );
      food.update(result);
      briefing = render(result);
      set("error", "");
      return true;
    }
  } catch {
    set("error", "Cannot reach Mai. The briefing may be stale.");
    briefing = "Unable to refresh.";
  } finally {
    loading = false;
  }
}
el("pair").onsubmit = async (e) => {
  e.preventDefault();
  try {
    await api("/pair", { key: el("key").value.trim() });
    el("key").value = "";
    await refresh();
  } catch (err) {
    set("error", err.message);
  }
};
el("lock").onclick = async () => {
  await api("/api/lock", {});
  location.reload();
};
function respond(text) {
  set("answer", text);
  el("speak").hidden = !("speechSynthesis" in window);
  speak(text, false, nextTurn);
}
function localAction(command) {
  if (command.type === "calories") return snapshot.briefing.calories;
  if (command.type === "brief") return briefing;
  if (command.type === "planner")
    return snapshot.planner.message || "Daybook is unavailable.";
  if (command.type === "trip") {
    const next = /^(?:my )?next meeting$/i.test(command.value);
    const location = next ? snapshot.briefing.destination : command.value;
    if (!location) return "No meeting address available.";
    choose(location);
    return (
      "Ready for " +
      location +
      ". Confirm the address in " +
      el("provider").value +
      "."
    );
  }
  if (command.type === "draft") {
    const parts = command.value.match(/^(\+?[\d ()-]{7,})[, ]+(.+)$/);
    const phone = el("phone");
    phone.value = parts ? parts[1] : "";
    phone.dispatchEvent(new Event("input"));
    el("draft").value = parts ? parts[2] : command.value;
    el("draft").dispatchEvent(new Event("input"));
    document.querySelector("details").open = true;
    return "Draft ready. Check the recipient and message before sending.";
  }
  if (!snapshot.ai) return "Set an API key on your PC for general questions.";
}
function submitTranscript(text) {
  el("question").value = text;
  el("ask").requestSubmit();
}
const nextTurn = followups(submitTranscript);
enableVoice(submitTranscript);
setupWake(submitTranscript);
el("ask").onsubmit = async (e) => {
  e.preventDefault();
  const question = el("question").value.trim();
  if (!question || el("send").disabled) return;
  const command = intent(question);
  if (command.type === "tool") return handleTool(tools, command, respond);
  if (command.type === "desktop") {
    if (confirm("Open " + command.app + " on this PC?")) {
      try {
        await api("/api/desktop", { app: command.app, confirmed: true });
        respond("Opening " + command.app);
      } catch {
        respond(
          "Desktop controls require a local Windows session and explicit setup.",
        );
      }
    }
    return;
  }
  if (command.type === "list")
    return listAction(
      command.kind,
      command.add ? { add: command.add } : {},
      true,
    );
  if (command.type === "goal") {
    el("goal").value = command.value;
    el("goal").scrollIntoView({ block: "center" });
    respond(
      "Review your daily goal of " + command.value + " calories before saving.",
    );
    return;
  }
  if (command.type === "meal") return food.preview(command.value);
  if (
    ["brief", "calories", "planner"].includes(command.type) ||
    (command.type === "trip" && /next meeting/i.test(command.value))
  )
    if (!(await refresh())) return respond("I could not refresh your day.");
  const local = localAction(command);
  if (local) {
    respond(local);
    return;
  }
  el("send").disabled = el("mic").disabled = true;
  el("speak").hidden = true;
  set("answer", "Thinking…");
  try {
    respond(
      (
        await api("/api/ask", {
          question,

          memory: el("remember").checked,
          archive: el("archive").checked,
        })
      ).answer,
    );
  } catch (err) {
    set("answer", err.message);
  } finally {
    el("send").disabled = el("mic").disabled = false;
  }
};
el("read").hidden = !("speechSynthesis" in window);
el("read").onclick = () => speak(briefing, true);
el("speak").onclick = () => speak(el("answer").textContent, true);
function resume() {
  if (!document.hidden && !el("workspace").hidden) refresh();
}
document.addEventListener("visibilitychange", resume);
setInterval(resume, 300000);
refresh();

async function editMemory(clear) {
  if (
    clear &&
    !confirm(
      "Delete saved conversations and preferences for every paired device?",
    )
  )
    return;
  try {
    await api(
      "/api/memory",
      clear ? { clear: true } : { note: el("note").value },
    );
    el("note").value = "";
    if (clear) {
      el("remember").checked = el("archive").checked = false;
      el("matches").replaceChildren();
    }
    set("memoryStatus", clear ? "Memory cleared." : "Preference saved.");
  } catch (err) {
    set("memoryStatus", err.message);
  }
}
el("saveNote").onclick = () => editMemory(false);
el("forget").onclick = () => editMemory(true);
el("preview").onclick = () => speak("Hi, I'm Mai. Ready when you are.", true);
el("preview").disabled = !("speechSynthesis" in window);

el("find").onclick = async () => {
  try {
    const { results } = await api("/api/memory/search", {
      term: el("term").value,
    });
    el("matches").replaceChildren(
      ...results.map((entry) => {
        const p = document.createElement("p");
        p.textContent = entry.question + " — " + entry.answer;
        return p;
      }),
    );
    set(
      "memoryStatus",
      results.length ? "Latest matches" : "No saved matches.",
    );
  } catch (err) {
    set("memoryStatus", err.message);
  }
};

el("eta").onclick = async () => {
  const origin = el("origin").value.trim(),
    destination = snapshot.briefing.destination;
  if (!origin || !destination)
    return set(
      "driveStatus",
      "Choose an origin and a meeting with an address.",
    );
  if (
    !confirm(
      "Share " +
        origin +
        " and " +
        destination +
        " with Google Routes? Charges may apply.",
    )
  )
    return;
  el("eta").disabled = true;
  try {
    const { minutes } = await api("/api/traffic", {
      origin,
      destination,
      confirmed: true,
    });
    set(
      "driveStatus",
      "Google Maps estimate: " + minutes + " minutes. Recheck in 15 minutes.",
    );
    await refresh();
    respond(briefing);
  } catch (err) {
    set("driveStatus", err.message);
  } finally {
    el("eta").disabled = false;
  }
};

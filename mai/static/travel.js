import { directions, messageLink, contactShortcut } from "./routes.mjs";
const el = (id) => document.getElementById(id);
const set = (id, text) => (el(id).textContent = text);
function updateRoute() {
  const provider = el("provider").value;
  const url = directions(provider, el("destination").value);
  el("go").hidden = !url;
  el("go").href = url;
  set("go", "Open in " + provider + " ↗");
}
el("provider").value = localStorage.getItem("maps") || "Waze";
el("provider").onchange = () => {
  localStorage.setItem("maps", el("provider").value);
  updateRoute();
};
el("destination").oninput = updateRoute;
el("phone").oninput = () => {
  const url = messageLink(el("phone").value);
  el("sms").hidden = !url;
  el("sms").href = url;
};
el("copy").onclick = async () => {
  try {
    await navigator.clipboard.writeText(el("draft").value);
    set("copy", "Copied");
  } catch {
    el("draft").select();
    set("copy", "Select and copy");
  }
};
el("draft").oninput = () => {
  set("copy", "Copy draft");
  const url = contactShortcut(el("draft").value);
  el("contact").hidden = !url;
  el("contact").href = url;
};

export function choose(address) {
  el("destination").value = address;
  updateRoute();
  el("destination").scrollIntoView({ block: "center" });
}

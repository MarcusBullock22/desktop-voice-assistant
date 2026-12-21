// Each feature describes its forms. The browser renders only trusted field types.
const el = (id) => document.getElementById(id);
function node(tag, label) {
  const item = document.createElement(tag);
  if (label !== undefined) item.textContent = label;
  return item;
}
function field(spec) {
  const [key, title, type = "text", values] = spec.split("|");
  const label = node("label", title);
  const input = node(
    type === "multiline" ? "textarea" : type === "select" ? "select" : "input",
  );
  input.name = key;
  if (type === "select")
    for (const value of values.split(",")) input.add(new Option(value, value));
  else if (type !== "multiline") {
    input.type = type;
    if (type === "number") input.step = "any";
    if (type === "file") input.accept = values;
  }
  input.required = !title.includes("optional");
  label.append(input);
  return label;
}
async function encode(file) {
  if (file.size > 1200000) throw Error("Choose a file under 1.2 MB.");
  const data = new Uint8Array(await file.arrayBuffer());
  let raw = "";
  for (let i = 0; i < data.length; i += 8192)
    raw += String.fromCharCode(...data.subarray(i, i + 8192));
  return btoa(raw);
}
export function setupTools(api) {
  let current,
    catalog,
    serial = 0;
  const tabs = el("moduleTabs"),
    forms = el("moduleForms"),
    output = el("moduleResult");
  async function run(action, data = {}, source) {
    if (!current) return;
    const id = ++serial;
    const module = current;
    output.textContent = "Working…";
    const button = source?.querySelector("button");
    if (button) button.disabled = true;
    try {
      const result = await api("/api/modules/" + module.name, {
        ...data,
        action,
      });
      if (id !== serial) return;
      output.textContent = result.text || "";
      if (result.records) {
        const history = el("moduleRecords");
        history.replaceChildren();
        for (const { kind, day, id, ...record } of result.records) {
          const row = node("div");
          const remove = node("button", "Remove");
          remove.onclick = () => {
            if (confirm("Remove this entry?")) run("remove", { id });
          };
          row.append(
            node(
              "span",
              day + " · " + kind + " · " + Object.values(record).join(" · "),
            ),
            remove,
          );
          history.append(row);
        }
        if (source) source.reset();
      }
      if (result.prompt) {
        el("question").value = result.prompt;
        el("question").focus();
        el("question").scrollIntoView({ block: "center" });
      }
      return result;
    } catch (e) {
      if (id === serial) output.textContent = e.message;
    } finally {
      if (button) button.disabled = false;
    }
  }
  function select(module) {
    current = module;
    forms.replaceChildren();
    el("moduleRecords").replaceChildren();
    for (const tab of tabs.children)
      tab.setAttribute("aria-pressed", tab.textContent === module.title);
    for (const [action, [title, ...fields]] of Object.entries(module.forms)) {
      const section = node("details");
      section.dataset.action = action;
      const form = node("form");
      section.append(node("summary", title), form);
      for (const spec of fields) form.append(field(spec));
      form.append(node("button", title));
      form.onsubmit = async (event) => {
        event.preventDefault();
        try {
          const data = Object.fromEntries(new FormData(form));
          for (const [key, value] of Object.entries(data))
            if (value instanceof File) data[key] = await encode(value);
          if (module === current) await run(action, data, form);
        } catch (e) {
          output.textContent = e.message;
        }
      };
      forms.append(section);
    }
    run("report");
  }
  async function load(name) {
    try {
      catalog = await api("/api/modules");
      el("usage").textContent =
        catalog.calls +
        " metered requests this month · $" +
        (catalog.reserved / 100).toFixed(2) +
        " reserved";
      tabs.replaceChildren();
      for (const module of catalog.modules) {
        const tab = node("button", module.title);
        tab.onclick = () => select(module);
        tabs.append(tab);
      }
      if (catalog.modules.length)
        select(
          catalog.modules.find((m) => m.name === name) || catalog.modules[0],
        );
    } catch (e) {
      output.textContent = e.message;
    }
  }
  el("reloadTools").onclick = () => load(current?.name);
  return {
    load,
    run,
    select: async (name) => {
      if (!catalog) await load(name);
      const found = catalog?.modules.find((m) => m.name === name);
      if (!found) return false;
      if (current !== found) select(found);
      el("tools").scrollIntoView();
      return true;
    },
  };
}

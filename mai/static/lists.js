export function lists(api, respond) {
  const el = (id) => document.getElementById(id);
  async function run(kind, change = {}, announce = false) {
    el("kind").value = kind;
    try {
      const { items } = await api("/api/lists", { kind, ...change });
      if (el("kind").value !== kind) return;
      el("listItems").replaceChildren(
        ...items.map(({ label, id }) => {
          const button = document.createElement("button");
          button.textContent = "✓ Done · " + label;
          button.onclick = () => run(kind, { done: id });
          return button;
        }),
      );
      el("listStatus").textContent = items.length
        ? "Tap an item to mark it done."
        : "Your list is empty.";
      if (announce) {
        el("listItems").scrollIntoView({ block: "center" });
        respond(
          change.add
            ? change.add + " is on your " + kind + " list."
            : items.map((i) => i.label).join(", ") || "Your list is empty.",
        );
      }
    } catch (err) {
      el("listStatus").textContent = err.message;
    }
  }
  el("kind").onchange = () => run(el("kind").value);
  el("viewList").onclick = () => run(el("kind").value);
  el("addItem").onclick = () => {
    const add = el("newItem").value.trim();
    if (add) {
      el("newItem").value = "";
      run(el("kind").value, { add });
    }
  };
  return run;
}

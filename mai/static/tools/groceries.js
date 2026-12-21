const el = (id) => document.getElementById(id);
async function post(path, data) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Mai": "1" },
    body: JSON.stringify(data),
  });
  if (!response.ok) throw Error("Check the grocery key and connection.");
  return response.json();
}
async function sync(change = {}) {
  try {
    const result = await post("/api/lists", { kind: "shopping", ...change });
    el("join").hidden = true;
    el("shared").hidden = false;
    el("notice").textContent = "";
    el("rows").replaceChildren(
      ...result.items.map(({ id, label }) => {
        const button = document.createElement("button");
        button.textContent = "Done · " + label;
        button.onclick = () => sync({ done: id });
        return button;
      }),
    );
  } catch (e) {
    el("notice").textContent = e.message;
  }
}
el("join").onsubmit = async (e) => {
  e.preventDefault();
  try {
    await post("/grocery-pair", { key: el("key").value });
    el("key").value = "";
    await sync();
  } catch (err) {
    el("notice").textContent = err.message;
  }
};
el("add").onsubmit = (e) => {
  e.preventDefault();
  sync({ add: el("item").value });
  el("item").value = "";
};
el("reload").onclick = () => sync();
el("exit").onclick = async () => {
  await post("/api/lock", {});
  location.reload();
};

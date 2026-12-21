// One visible-page reminder per device. Never transmit coordinates.
const el = (id) => document.getElementById(id);
let watch = null;
let target = null;
function clear() {
  if (watch !== null) navigator.geolocation.clearWatch(watch);
  watch = null;
  target = null;
}
function start() {
  clear();
  if (!navigator.geolocation) return;
  const task = el("task").value.trim();
  if (!task) return;
  const lat = Number(el("lat").value),
    lon = Number(el("lon").value);
  if (
    !el("lat").value ||
    !el("lon").value ||
    !(Math.abs(lat) <= 90 && Math.abs(lon) <= 180)
  )
    return (el("nearStatus").textContent = "Check both coordinates.");
  target = { lat, lon, task };
  el("nearStatus").textContent = "Watching while Mai is visible.";
  watch = navigator.geolocation.watchPosition(
    ({ coords }) => {
      if (!target || document.hidden) return;
      const rad = Math.PI / 180;
      const h =
        Math.sin(((coords.latitude - lat) * rad) / 2) ** 2 +
        Math.cos(lat * rad) *
          Math.cos(coords.latitude * rad) *
          Math.sin(((coords.longitude - lon) * rad) / 2) ** 2;
      if (coords.accuracy <= 250 && 12742000 * Math.asin(Math.sqrt(h)) <= 250) {
        clear();
        el("nearStatus").textContent = "Nearby: " + task;
        el("nearStatus").scrollIntoView({ block: "center" });
      }
    },
    () => {
      clear();
      el("nearStatus").textContent = "Location unavailable.";
    },
    { maximumAge: 30000 },
  );
}
function stop() {
  clear();
  el("nearStatus").textContent = "Reminder off.";
}
el("nearStart").onclick = start;
el("nearStop").onclick = stop;
document.addEventListener("visibilitychange", () => {
  if (document.hidden && target) stop();
});
window.addEventListener("pagehide", stop);

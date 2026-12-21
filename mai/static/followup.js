// Only a completed spoken answer opens another turn. Never use billed recording.
export function followups(submit) {
  const toggle = document.getElementById("follow");
  const status = document.getElementById("listening");
  const Recognition =
    window.SpeechRecognition || window.webkitSpeechRecognition;
  let active, timer;
  toggle.disabled = !Recognition || !window.speechSynthesis;
  function stop() {
    clearTimeout(timer);
    const old = active;
    active = null;
    old?.abort();
    if (old) status.textContent = "";
  }
  function listen() {
    if (
      !toggle.checked ||
      document.hidden ||
      document.getElementById("wake").checked
    )
      return;
    stop();
    const rec = new Recognition();
    active = rec;
    rec.lang = "en-US";
    rec.onresult = (e) => {
      if (active !== rec) return;
      const text = e.results[0][0].transcript.trim();
      stop();
      if (/^(stop|cancel|stop listening)[.!]?$/i.test(text)) {
        toggle.checked = false;
        return;
      }
      if (text) submit(text);
    };
    rec.onend = rec.onerror = () => {
      if (active === rec) stop();
    };
    status.textContent = "Listening for a follow-up…";
    timer = setTimeout(stop, 10000);
    try {
      rec.start();
    } catch {
      stop();
    }
  }
  toggle.onchange = stop;
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
      toggle.checked = false;
      stop();
    }
  });
  document.addEventListener("pointerdown", stop, true);
  window.addEventListener("pagehide", stop);
  return listen;
}

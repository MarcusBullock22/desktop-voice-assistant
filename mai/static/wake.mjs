// Ignore unrelated transcripts. A standalone wake phrase opens one short turn.
export function wakeTurn(raw, now, deadline = 0) {
  const match = raw.trim().match(/^hey[ ,]+mai\b[,.!?: ]*(.*)$/i);
  if (match && !match[1]) return { deadline: now + 7000 };
  if (match || now < deadline) return { text: match ? match[1] : raw.trim() };
  return {};
}

export function setupWake(submit) {
  const toggle = document.querySelector("#wake");
  const mic = document.querySelector("#mic");
  const label = document.querySelector("#listening");
  const Recognition =
    window.SpeechRecognition || window.webkitSpeechRecognition;
  toggle.disabled = !Recognition;
  let active = null,
    timer,
    deadline = 0;
  function stop(message = "") {
    clearTimeout(timer);
    const old = active;
    active = null;
    old?.abort();
    toggle.checked = false;
    label.textContent = message;
  }
  function listen() {
    if (!toggle.checked || document.hidden) return stop();
    if (window.speechSynthesis?.speaking || mic.disabled) {
      timer = setTimeout(listen, 500);
      return;
    }
    const rec = new Recognition();
    active = rec;
    rec.lang = "en-US";
    rec.continuous = true;
    rec.interimResults = false;
    label.textContent = "Listening for “Hey Mai”";
    rec.onresult = (e) => {
      if (active !== rec || window.speechSynthesis?.speaking || mic.disabled)
        return;
      for (let i = e.resultIndex; i < e.results.length; i++) {
        if (!e.results[i].isFinal) continue;
        const turn = wakeTurn(e.results[i][0].transcript, Date.now(), deadline);
        deadline = turn.deadline || 0;
        if (deadline) label.textContent = "Listening for a question…";
        if (turn.text) {
          stop();
          submit(turn.text);
          return;
        }
      }
    };
    rec.onerror = (e) => {
      if (active === rec && e.error !== "no-speech")
        stop("Wake listening stopped. Check microphone permissions.");
    };
    rec.onend = () => {
      if (active !== rec) return;
      active = null;
      timer = setTimeout(listen, 1000);
    };
    try {
      rec.start();
    } catch {
      stop("Wake listening unavailable.");
    }
  }
  toggle.onchange = () => {
    deadline = 0;
    if (toggle.checked) listen();
    else stop();
  };
  document.addEventListener("visibilitychange", () => {
    if (document.hidden && toggle.checked) stop();
  });
  window.addEventListener("pagehide", () => stop());
  for (const id of [
    "mic",
    "lock",
    "send",
    "read",
    "speak",
    "cloud",
    "preview",
  ]) {
    document.getElementById(id).addEventListener(
      "click",
      () => {
        if (toggle.checked) stop();
      },
      true,
    );
  }
}

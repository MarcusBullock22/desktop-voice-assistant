import { personalize } from "./personality.js";
const mic = document.getElementById("mic");
const output = document.getElementById("audio");
const state = document.getElementById("listening");
const cloud = document.getElementById("cloud");
const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
const synth = window.speechSynthesis;
let cancel = null;
const shortcut = document.getElementById("floatMic");
const stop = document.getElementById("silence");
let active;
function silence() {
  if (active) active.onend = null;
  active = null;
  stop.hidden = true;
  shortcut.classList.remove("active");
  synth?.cancel();
}
stop.onclick = silence;
shortcut.onclick = () => (active ? silence() : mic.click());
output.checked = !!synth && localStorage.getItem("voice") !== "off";
output.disabled = !synth;
output.onchange = () => {
  localStorage.setItem("voice", output.checked ? "on" : "off");
  if (!output.checked) silence();
};

export function speak(text, manual = false, finished) {
  if (!synth || (!manual && !output.checked)) return;
  if (synth.speaking) {
    silence();
    if (manual) return;
  }
  const line = new SpeechSynthesisUtterance(text);
  personalize(line);
  active = line;
  stop.hidden = false;
  shortcut.classList.add("active");
  function clear() {
    if (active !== line) return false;
    active = null;
    stop.hidden = true;
    shortcut.classList.remove("active");
    return true;
  }
  line.onend = () => {
    if (clear()) finished?.();
  };
  line.onerror = (e) => {
    if (clear() && !["interrupted", "canceled"].includes(e.error))
      state.textContent = "Tap Read answer to play audio.";
  };
  synth.speak(line);
}

function browserTurn() {
  return new Promise((resolve, reject) => {
    const rec = new Recognition();
    rec.lang = "en-US";
    rec.continuous = false;
    rec.interimResults = false;
    rec.onresult = (e) => resolve(e.results[0][0].transcript);
    rec.onerror = () =>
      reject(
        Error(
          "Speech unavailable. Try keyboard dictation or the optional API microphone.",
        ),
      );
    rec.onend = () => resolve("");
    cancel = () => rec.abort();
    rec.start();
  });
}

async function recordedTurn() {
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  const chunks = [];
  try {
    const mimeType = ["audio/mp4", "audio/webm"].find((type) =>
      MediaRecorder.isTypeSupported(type),
    );
    if (!mimeType) throw Error("Use keyboard dictation on this device.");
    const recorder = new MediaRecorder(stream, { mimeType });
    await new Promise((resolve, reject) => {
      const stop = () => {
        if (recorder.state === "recording") recorder.stop();
      };
      cancel = stop;
      const timer = setTimeout(stop, 20000);
      recorder.ondataavailable = (e) => chunks.push(e.data);
      recorder.onerror = () => {
        clearTimeout(timer);
        reject(Error("Recording failed."));
      };
      recorder.onstop = () => {
        clearTimeout(timer);
        resolve();
      };
      recorder.start();
      mic.textContent = "Finish recording";
    });
    stream.getTracks().forEach((t) => t.stop());
    cancel = null;
    state.textContent = "Transcribing…";
    const response = await fetch("/api/transcribe", {
      method: "POST",
      headers: { "X-Mai": "1" },
      body: new Blob(chunks, { type: mimeType }),
    });
    if (!response.ok)
      throw Error("Transcription failed. Check the API key or use dictation.");
    return (await response.json()).text;
  } finally {
    stream.getTracks().forEach((t) => t.stop());
  }
}

export function enableVoice(submit) {
  let busy = false;
  mic.onclick = async () => {
    if (busy) {
      cancel?.();
      return;
    }
    if (!cloud.checked && !Recognition) {
      state.textContent =
        "Use the keyboard microphone or enable API recording below.";
      document.getElementById("question").focus();
      return;
    }
    busy = true;
    silence();
    shortcut.classList.add("active");
    state.textContent = "Listening…";
    mic.textContent = "Stop listening";
    try {
      const text = await (cloud.checked ? recordedTurn() : browserTurn());
      state.textContent = "";
      if (text?.trim()) submit(text);
    } catch (err) {
      state.textContent = err.message;
    } finally {
      if (!active) shortcut.classList.remove("active");
      busy = false;
      cancel = null;
      mic.textContent = "Talk to Mai";
    }
  };
}

// The voice list comes from the device and can arrive after page load.
const voice = document.getElementById("speaker");
const tone = document.getElementById("tone");
const speed = document.getElementById("rate");
const engine = window.speechSynthesis;
function loadVoices() {
  const voices = engine.getVoices();
  voice.replaceChildren(new Option("Device default", ""));
  for (const item of voices)
    voice.add(new Option(item.name + " · " + item.lang, item.voiceURI));
  const saved = localStorage.getItem("speaker");
  const preferred = voices.find(
    (v) => /^en/i.test(v.lang) && /samantha|zira|aria|serena|ava/i.test(v.name),
  );
  voice.value = voices.some((v) => v.voiceURI === saved)
    ? saved
    : saved === null && preferred
      ? preferred.voiceURI
      : "";
}
if (engine) {
  loadVoices();
  engine.addEventListener("voiceschanged", loadVoices);
}
for (const field of [tone, speed, voice]) {
  if (field !== voice)
    field.value = localStorage.getItem(field.id) || field.value;
  field.onchange = () => localStorage.setItem(field.id, field.value);
}
export function personalize(line) {
  const selected = engine.getVoices().find((v) => v.voiceURI === voice.value);
  if (selected) line.voice = selected;
  line.lang = selected?.lang || "en-US";
  line.rate = Number(speed.value) || 1;
}

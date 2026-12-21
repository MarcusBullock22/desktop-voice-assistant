// Construct handoffs locally. No address lookup, tracking or geocoder request.
export function directions(provider, input) {
  const destination = input.trim();
  if (!destination) return "";
  const q = encodeURIComponent(destination);
  switch (provider) {
    case "Waze": {
      const parts = destination.split(",").map((v) => v.trim());
      const coords =
        parts.length === 2 &&
        parts.every((v) => /^-?\d+(\.\d+)?$/.test(v)) &&
        Math.abs(Number(parts[0])) <= 90 &&
        Math.abs(Number(parts[1])) <= 180;
      return (
        "https://waze.com/ul?" +
        (coords ? "ll=" + parts.join(",") : "q=" + q) +
        "&navigate=yes"
      );
    }
    case "Google Maps":
      return (
        "https://www.google.com/maps/dir/?api=1&travelmode=driving&dir_action=navigate&destination=" +
        q
      );
    case "Apple Maps":
      return "https://maps.apple.com/?dirflg=d&daddr=" + q;
    default:
      return "";
  }
}

export function messageLink(phone) {
  const number = phone.replace(/[()\s.-]/g, "");
  return /^\+?\d{7,15}$/.test(number) ? "sms:" + number : "";
}

export function contactShortcut(draft) {
  return draft.trim()
    ? "shortcuts://run-shortcut?name=Mai%20Message&input=text&text=" +
        encodeURIComponent(draft.trim())
    : "";
}

// Only the energy amount crosses into Shortcuts, never the meal or memo.
export function healthLink(kcal) {
  if (!Number.isSafeInteger(kcal) || kcal < 1 || kcal > 50000) return "";
  return "shortcuts://run-shortcut?name=Mai%20Calories&input=text&text=" + kcal;
}

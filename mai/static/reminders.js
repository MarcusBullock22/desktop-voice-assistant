// No background listener. A visible, paired device checks once per refresh.
const picker = document.getElementById("remind");
const notice = document.getElementById("notice");
picker.value = localStorage.getItem("reminder") || "";
export function updateReminder(planner, now) {
  const check = () => {
    const due =
      picker.value && Number(now.slice(11, 13)) >= Number(picker.value);
    const outstanding = planner.status === "ready" && planner.needsCheckIn;
    notice.hidden = !(due && outstanding);
    notice.textContent = notice.hidden
      ? ""
      : "Time for a Daybook check-in. " + planner.message;
  };
  picker.onchange = () => {
    localStorage.setItem("reminder", picker.value);
    check();
  };
  check();
}

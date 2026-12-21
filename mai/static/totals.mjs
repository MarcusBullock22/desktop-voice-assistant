export function mealReceipt(calories, { added, total, goal }) {
  const fmt = new Intl.NumberFormat("en-US", { maximumFractionDigits: 1 });
  const start = added
    ? "Added " + fmt.format(calories) + " calories."
    : "This meal was already counted.";
  const balance = goal
    ? " " +
      fmt.format(Math.abs(goal - total)) +
      " calories " +
      (total > goal ? "over your goal." : "remaining.")
    : "";
  return (
    start + " Today's total is " + fmt.format(total) + " calories." + balance
  );
}

# Mai on Windows and iPhone

The Windows service hosts the interface, connects to Daybook and runs reminders. Safari uses the same service over private HTTPS. The web version needs no Mac, native build or app signing.

1. Install Python 3.12 and run [Start-Mai.cmd](../scripts/Start-Mai.cmd) from the checkout. Use the address and pairing key printed on the PC.
2. For iPhone access, follow [private HTTPS setup](setup.md#iphone). On the iPhone, open the private URL in Safari and add it to the Home Screen. Keep the PC awake. A server restart requires pairing again.
3. For Daybook, set the database URL and read-only token described in [setup](setup.md#daybook). For optional writes, add a separate token with write access to the same dedicated Daybook database. Keep credentials outside the checkout and chat.

Run this from the repository root in PowerShell 7 if you prefer session-only credentials. Omit the write token line for preview-only use.

```powershell
$env:TURSO_DATABASE_URL = Read-Host "Daybook database URL"
$env:TURSO_AUTH_TOKEN = Read-Host "Daybook read token" -MaskInput
$env:MAI_DAYBOOK_WRITE_TOKEN = Read-Host "Daybook write token" -MaskInput
.\scripts\Start-Mai.cmd
```

Every paired client can save meals and update the daily goal when writes are enabled. Mai requires the existing Daybook schema and does not create the database. Remove the write token and restart to disable writes.

## Voice meal log

Say “Set my daily calorie goal to 1,900” and confirm the value, or enter a goal directly. The example is not a preset. Say “For breakfast I had two eggs and a slice of bacon and a coffee.” Review the portions, adjust the full meal total and optionally add an eating habits memo. Click **Confirm and add to Daybook** once. The calendar day follows Mai's configured time zone.

The small local catalog estimates one large egg without added fat at 72 kcal, a cooked slice of bacon at 43 and black coffee at 2 per 8 oz. Brand, weight, sweeteners and cooking fats change the result. For foods you frequently eat, add named portions using label values under a separate table in your PC settings.toml. These illustrative values are not nutrition recommendations.

```toml
[foods]
"my usual sandwich" = 350
"one protein shake" = 180
```

Use the exact portion name in lower case. Separate foods with commas or “and”. Unknown portions leave the total blank. Enter the full meal calories manually or explicitly request a billed OpenAI estimate if configured. The optional estimate sends the meal description without the memo or saved memory. Check the response and enter the reviewed total. Keyboard entry avoids microphone transcription. Use the meal field for sensitive input, since unrecognized general voice commands may be sent to OpenAI.

Mai adds to existing daily calories and appends a meal and memo to the journal. It stores a retry receipt in Daybook's additional fields and advances the revision so stale edits cannot overwrite the new total. Repeating the same pending save does not count twice. Starting a new estimate creates a new meal. If the connection drops, check the journal before re-entering. Refresh Daybook to see changes. Correct both the daily total and the journal if editing a previous meal manually.

## Optional Apple Health handoff

In Apple Shortcuts create **Mai Calories** on the iPhone. Accept text as Shortcut Input. Use **Get Numbers from Input** to extract the amount. Add **Show Alert** with the value and a cancel option, followed by **Log Health Sample** for Dietary Energy, in kcal, using that number and Current Date. Allow the requested Health permission. If the action or permission is unavailable, continue using Daybook alone.

After a new save on iPhone, tap **Send … kcal to Mai Calories**. Only the meal's number is passed in the shortcut URL. The link disappears after use. It does not verify that Health accepted the sample. Avoid duplicating entries made by other apps. This is a one-way handoff, with no step import or background Health sync in Safari.

## Other iPhone features

[Shortcut setup](iphone.md) covers Siri briefings and composing messages. Select Waze, Google Maps or Apple Maps before opening directions. Existing PC alerts use fixed lead times. The optional [native project](../ios/README.md) is separate from this workflow.

## Daily briefing and meal totals

“What's my day looking like?” reads today's remaining timed events (up to three titles), planner progress and calorie balance. All-day items and tomorrow's events remain on screen. The same summary is available through Mai Briefing in Shortcuts. If the next meeting today has a physical location, “Navigate to my next meeting” prepares the preferred maps link for review. Calendar and Daybook details stay out of the general question prompt for these commands.

“How many calories do I have left?” reads today's logged total and remaining amount, or the amount over your goal. After a confirmed meal the receipt uses the actual total returned by Daybook. With an empty day, 189 kcal for breakfast plus 510 for lunch gives 699 logged and 1,201 remaining against a 1,900 goal. Any earlier entries are included. Health handoffs contain only the new meal.

## Optional controls

- **Follow-up listening** opens a browser microphone turn for up to ten seconds after spoken responses. Say “stop listening” or hide the page to disable it. Surrounding speech may be processed by the browser's speech provider and unrecognized requests may use the paid OpenAI API. Use the existing conversation memory switch for context across general questions.
- **Lists** supports “Add milk to my shopping list”, “Read my shopping list” and “Add laundry to my household list”. Paired devices share a local lists.sqlite3 file next to the memory database. Tap an item to remove it. Clearing AI memory does not clear lists.
- **Nearby reminder** uses one coordinate pair and the browser's current location. It displays a reminder when accuracy is within 250 meters and the device is within 250 meters of the target. It ends when hidden or stopped. Coordinates are not sent to the Mai server. This feature requires browser location permission.
- **Desktop controls** are disabled by default. With Windows loopback-only hosting, set `desktop_controls = true` at the top level in settings.toml, above all tables. “Open Calculator” and “Open Notepad” require confirmation. This control is unavailable with private_host set. Other programs and shell commands are unsupported.

## Traffic checks

By default departure times use your configured fixed buffer. No routing API is called automatically. If you already have a Google Routes API key with billing enabled, supplying `MAI_ROUTES_KEY` on the PC enables a manual traffic check for the next in-person meeting today. Confirm the origin and destination before requesting an estimate. Google receives both addresses and charges may apply.

The estimate uses the current drive time plus ten minutes. It is shared by paired devices and PC reminders for that meeting for 15 minutes. It is a snapshot. Repeat the check when conditions change. Changes of origin require another confirmation, and the service limits new checks to one per minute. After expiry the fixed buffer applies again. Selecting Waze or Apple Maps for navigation does not change the optional traffic provider.

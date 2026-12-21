# Private device setup

## PC configuration

Mai reads optional settings from `%USERPROFILE%\.mai\settings.toml` on Windows or `~/.mai/settings.toml` elsewhere. Create this UTF-8 file outside the checkout. Only include settings you use. The default time zone is America/New_York.

```toml
timezone = "America/New_York"

[calendars]
Family = 'C:\Calendars\family.ics'
```

Each key under calendars is a label. Its value can be an absolute path to an exported .ics file, a direct HTTPS calendar subscription or a webcal URL. Repeat with a unique label per calendar. Use private, approved feeds only. Subscription links may act as passwords. Avoid public sharing and never commit them. A file is a snapshot until replaced. A feed must return iCalendar content directly without a login page or redirect. The reader limits each response to 5 MB. Provider OAuth and automatic iPhone Calendar access are outside this version.

Events are display-only. A matching UID and occurrence time collapse duplicate invitations. Events already over drop off the list. Each source failure is identified by its label. A failed source can make the next-event summary incomplete.

## iPhone

1. Connect the PC and iPhone to the same private Tailscale network. Restrict access to your own devices. Mai itself listens only on loopback.
2. On the PC run `tailscale serve --bg http://127.0.0.1:8765`. Follow Tailscale's HTTPS setup if prompted. Use private Serve, never public Funnel. See the [Serve reference](https://tailscale.com/docs/reference/tailscale-cli/serve).
3. Add `private_host = "your-pc.your-tailnet.ts.net"` above the calendars section in settings.toml. Substitute the hostname printed by Serve without scheme, port or path. Restart Mai. This setting enables secure session cookies. Use the private HTTPS address on both devices.
4. Open the HTTPS address in Safari, choose Share and Add to Home Screen. Open Mai from its icon and pair with the current terminal key. Allow microphone access when prompted. A separate browser session may require pairing again.

If the PC sleeps, disconnects or closes the process, the phone loses its connection. Lock signs out that browser. Restarting the PC service revokes all sessions. Do not forward port 8765 to the Internet.

## Optional OpenAI connection

Set `OPENAI_API_KEY` in the server process environment before starting Mai. The following PowerShell 7 session keeps the key out of command history. Run from the repository root.

```powershell
$env:OPENAI_API_KEY = Read-Host "OpenAI API key" -MaskInput
.\scripts\Start-Mai.cmd
```

The default answer model is gpt-4.1-mini. `OPENAI_MODEL` overrides it. API usage is billed independently from ChatGPT. Questions default to single-turn requests with provider response storage disabled. Optional memory adds prior context and can increase usage. There is no spending cap in the app.

Browser speech recognition may use your platform's online speech service. If unsupported, dictate with the keyboard or explicitly enable OpenAI recording. This fallback sends up to 20 seconds of audio (2 MB maximum) through your paired server to gpt-4o-mini-transcribe. Tap Finish recording to stop early. A general question can incur both transcription and answer charges. Mai keeps no recording archive. Playback uses device speech synthesis and may need a tap on iOS.

## Daybook

Provide the same database endpoint as [Daybook](https://github.com/MarcusBullock22/personal-performance-dashboard) through `TURSO_DATABASE_URL` and a dedicated read-only token through `TURSO_AUTH_TOKEN` in the PC environment. Restart Mai. It never initializes or modifies the schema. One query reads whether a daily log exists, workout minutes, study hours, calories and their targets. Optional writes are configured separately in the [Windows guide](windows.md). Missing goals are skipped.

Choose noon, 5 PM or 8 PM in the Daybook card. Times use the configured calendar zone. A visible reminder appears after the selected time when a check-in or target is outstanding. This is an in-app reminder without push notifications. The schedule and map preference stay in that browser.

## PC reminders

Add this independent table to settings.toml and restart Mai. Omit any individual timing setting to disable that reminder.

```toml
[reminders]
enabled = true
meeting_minutes = 10
departure_minutes = 35
daybook_hour = 18
```

The service checks every minute and shares the five-minute snapshot with the browser. This enables periodic requests to configured feeds and Daybook even when no browser is open. It does not poll OpenAI. The departure window is a fixed buffer in minutes before the meeting. It should be longer than the meeting alert. Events without a location and common online meeting links skip this alert. No live traffic or location tracking is used.

Windows runs [notify.ps1](../mai/notify.ps1) with the current PowerShell policy. Notifications require an interactive desktop and may be suppressed by system settings. Other platforms print to the server console. Alerts omit meeting titles. Restarting the service may repeat an alert. No reminders are delivered while the PC sleeps. The browser's Daybook selector is independent.

## Voice and memory

Wake listening starts only when enabled and is separate from API recording. Browser recognition can send ambient audio to its speech provider. Turn it off in sensitive settings. Recognition varies by browser and pronunciation. The device voice list depends on locally available speech engines. Mai prefers a supported English voice when available. Voice and speed persist per browser.

Memory starts unchecked. Saving a preference writes it locally. Enabling memory sends the shared preference and up to four previous saved exchanges with each new general question. The file `~/.mai/memory.sqlite3` stores plaintext outside the repository. All paired devices share it. Disabling memory stops using and saving exchanges without deleting previous ones. **Clear all memory** removes saved entries from the database. The app cannot delete backups or already processed API requests.

[Set up Siri and contact selection](iphone.md).

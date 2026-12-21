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

The default answer model is gpt-4.1-mini. `OPENAI_MODEL` overrides it. API usage is billed independently from ChatGPT. Questions are single-turn requests with storage disabled. There is no spending cap in the app.

Browser speech recognition may use your platform's online speech service. If unsupported, dictate with the keyboard or explicitly enable OpenAI recording. This fallback sends up to 20 seconds of audio (2 MB maximum) through your paired server to gpt-4o-mini-transcribe. Tap Finish recording to stop early. A general question can incur both transcription and answer charges. Mai keeps no recording archive. Playback uses device speech synthesis and may need a tap on iOS.

## Daybook

Provide the same database endpoint as [Daybook](https://github.com/MarcusBullock22/personal-performance-dashboard) through `TURSO_DATABASE_URL` and a dedicated read-only token through `TURSO_AUTH_TOKEN` in the PC environment. Restart Mai. It never initializes or modifies the schema. One query reads whether a daily log exists, workout minutes, study hours and the two matching goal values. Missing goals are skipped.

Choose noon, 5 PM or 8 PM in the Daybook card. Times use the configured calendar zone. A visible reminder appears after the selected time when a check-in or target is outstanding. This is an in-app reminder without push notifications. The schedule and map preference stay in that browser.

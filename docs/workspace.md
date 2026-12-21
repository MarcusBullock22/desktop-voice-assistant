# Mai on Windows and iPhone

Start [the Windows server](../scripts/Start-Mai.cmd) and pair at the address printed in its terminal. The [private phone setup](setup.md) connects Safari to that same PC. Personal tools appear below Ask Mai. The PC must be running and reachable. These features are in the browser workspace, separate from the native iOS source and legacy terminal client.

## My day

Add a dated priority or a routine. “Plan my day” fits tasks into free time between 8 a.m. and 9 p.m. around timed calendar events. It leaves the calendar feeds unchanged. “Evening debrief” reviews recorded wins and tomorrow's priorities. The form can add a 30-minute priority for tomorrow. Accountability controls the planning nudge. The seven-day summary counts logged accomplishments and active days.

Memory and archive are separate opt-ins under Ask Mai. The archive holds up to 100 turns. Clearing it leaves workspace records intact.

## Health

“Log 16 ounces of water” immediately adds about 473 ml. Remove incorrect entries from history. “Weekly health report” summarizes hydration and compares activity and focus on days above and below your average sleep. These are local observations. The projection uses the first and last of at least three logged weights spanning seven days within the past four weeks. It assumes an unchanged pace.

Save a favorite name and calories per serving, then use that name in a meal description. Confirmed meals add to Daybook's existing daily calories. The report includes today's calorie balance. Health entries are manual or dictated. The existing Apple Health shortcut is a separate handoff.

## Money

“I spent $12.50 at Target” opens a purchase draft. Add a category and submit a positive purchase price. The ledger records it as an expense. “Monthly spending” reviews the current month. Set category limits, enter subscription amounts separately, update debt balances and project savings using constant monthly contributions. Reuse the same account or goal name to update a balance. Subscriptions do not generate synthetic transactions.

Use Preview CSV, then choose the reviewed file again under Import. Use UTF-8, ISO dates, signed USD amounts, up to 5,000 rows and 1.2 MB. Expenses are negative. Category and id are optional.

```csv
date,description,amount,category,id
2026-12-01,Grocer,-42.50,Food,checking-123
2026-12-02,Refund,5.00,Food,checking-124
```

Use stable IDs unique across accounts. Without IDs, matching uses date, description, amount and occurrence within the file. Overlapping exports can be ambiguous. Manual purchases are separate from CSV IDs. Positive credits count as inflows. No bank login is needed.

## Engineering

“Weekly accomplishments” summarizes logged outcomes and metrics. Enter an exam date and comma-separated topics to distribute study sessions before the exam. “Draft a Jira ticket for delayed refreshes” starts a draft. Add observed and expected behavior to generate acceptance criteria. Publishing remains manual.

Code review and interview prompts support SQL, Python, Go and C#. Document search extracts matching text locally from up to 40 PDF pages or a UTF-8 file. Use trusted files under 1.2 MB. Scans require OCR. Review code or excerpts in Ask Mai before sending to the selected model. Do not submit secrets or restricted material.

GitHub Actions checks the latest ten runs per repository and caches results for 15 minutes. Only explicitly listed repositories can use MAI_GITHUB_TOKEN. Use read-only Actions access. With reminders enabled the PC monitors those repositories for failures and timeouts. It never starts a workflow.

## Family

“Family agenda” lists annual occasions, appointments, home and vehicle maintenance, menus and trips. Add itinerary notes and comma-separated packing items. Mark packed using the displayed destination and item. These entries stay on the PC.

To share only the shopping list, set MAI_GROCERY_TOKEN to a separate random secret of at least 32 characters and restart. Open /groceries on the private address in the other person's browser. Share only that grocery key. Rotating it and restarting invalidates previous sessions.

## Voice and desktop

The floating Mai control starts listening or interrupts a spoken response. The animated bars indicate activity. A supported English voice is preferred when installed. Voice and speed remain adjustable. The AI personality is fixed. Recognized text commands run without a language model. Dictation may use online services and unmatched voice requests can reach the configured model.

Run these optional PowerShell commands from the repository root. Save stores entered secrets as Windows user-bound SecureStrings in ~/.mai/credentials.xml. Existing environment variables take precedence on restart. Clear removes the stored file. The tray opens a compact Edge window or the default browser. Exiting the tray leaves the server running. For private HTTPS, pass -Address followed by the private URL to the tray script.

```powershell
.\scripts\credentials.ps1 -Action Save
.\scripts\Mai-Tray.ps1
```

## Settings and costs

Merge the sections you need into %USERPROFILE%\.mai\settings.toml. Put github_repos before any table headers. Restart after changes. All modules default to enabled. The reminder worker is opt-in. It checks local schedules every minute while awake, including study and household reminders, Sunday evening health and nightly debrief prompts.

```toml
github_repos = ["MarcusBullock22/desktop-voice-assistant"]

[modules]
planning = true
health = true
finance = true
engineering = true
family = true

[reminders]
enabled = true

[budget]
monthly_calls = 0
```

This example blocks metered web requests. The default is 100 attempts per calendar month across OpenAI answers, API transcription and Google traffic requests. Optional monthly_cents requires positive answer_cents, audio_cents or route_cents for the corresponding service. Reservations count even on provider errors. These are user estimates, not provider billing limits. Other clients and services are outside this meter.

For local inference, set MAI_LOCAL_MODEL to an installed Ollama chat model. MAI_EMBED_MODEL independently enables archive similarity search. Both use 127.0.0.1 port 11434. Chat failures do not fall back to paid answers. Search falls back to literal matches.

## Maintenance

With Mai stopped, run these from the project root. Replace the timestamp with a snapshot directory. Restore takes a fresh snapshot first and retains higher local usage counters.

```powershell
.\.venv\Scripts\python.exe -m mai.platform.backup
.\.venv\Scripts\python.exe -m mai.platform.backup --restore "$HOME\.mai\backups\TIMESTAMP"
```

Snapshots cover the default local memory, workspace and lists SQLite files. They exclude Daybook, credentials, environment variables and settings. Protect the PC and backups. The databases themselves are unencrypted.

[Platform](../mai/platform) handles storage migrations, usage and request timing. [Modules](../mai/plugins) define forms, actions and reports. Register trusted modules in [server.py](../mai/server.py). [Browser tools](../mai/static/tools) render the forms and route local commands. Request timing logs contain endpoint names, status and elapsed time.

# Mai

A personal voice assistant for a Windows desktop and an iPhone Home Screen. One Python process runs on your PC. The browser handles speech, displays the next two calendar days and prepares navigation and Messages handoffs.

[Windows and iPhone guide](docs/windows.md) · [Siri shortcuts](docs/iphone.md) · [Native development source](ios/README.md)

## Personal tools

[Workspace guide](docs/workspace.md) · [Feature modules](mai/plugins) · [Local storage and integrations](mai/platform)

Plan around meetings, review health trends, import spending, prepare engineering work and manage household plans. Try “Plan my day”, “Log 16 ounces of water” or “Draft a Jira ticket for slow queries”. Personal tools store entries on the PC. Daybook remains the destination for confirmed meal totals.

## Meal logging

Speak a meal, review portions and calories, and add an eating habits memo. A confirmed save adds calories to the Daybook total without replacing prior entries. The local catalog includes eggs, bacon, black coffee and user-defined portions. Other foods require a manual total or a separately confirmed AI estimate. The optional Mai Calories shortcut hands the reviewed amount to Apple Health.

## Start on Windows

With Python 3.12 installed, double-click [Start-Mai.cmd](scripts/Start-Mai.cmd). It creates a local virtual environment and installs dependencies on first use or when the dependency list changes. Open [Mai on this PC](http://127.0.0.1:8765) and paste the private pairing key printed in the terminal. Keep the process running. A restart invalidates every pairing.

From an activated Python 3.12 environment the same server runs with

```sh
python -m pip install -r dependencies/web.txt
python -m mai
```

[Connect an iPhone, calendars, Daybook and OpenAI](docs/setup.md). Each integration is optional. The app starts with empty connections and no sample personal data.

## Talk to Mai

Tap **Talk to Mai**, speak once and wait for a response. Voice automatically submits the recognized text. **Speak replies** starts enabled on supported devices. Tap **Read answer** to replay or interrupt speech. Keyboard dictation and typing also work.

| Example | Result |
| --- | --- |
| “What’s my day looking like?” | Upcoming events today, departure guidance, Daybook and daily calorie totals |
| “How many calories do I have left?” | Daily calories and remaining goal, including confirmed meals |
| “Add eggs to my shopping list” | Save to the local shared checklist |
| “How is my planner?” | Remaining workout and study goals from Daybook |
| “Navigate to my next meeting” | The meeting location appears for review in the travel panel |
| “Directions to Union Station” | A link opens Waze, Google Maps or Apple Maps, using this device's preference |
| “Text 202 555 0123 I am running late” | An editable draft. Check the number, copy the text, open Messages and paste before sending |
| “Explain a broadcast join” | An answer from the configured model |

Set up a route before moving. Use Siri or CarPlay for hands-free messaging while driving. Mai has no background wake word, contact access, automatic sending or independent turn-by-turn navigation. The browser's own reminder appears only while the app is visible. The PC must remain awake and reachable.

## Personal assistant controls

| Feature | Behavior |
| --- | --- |
| [Hey Mai](mai/static/wake.mjs) | Arm once on a visible page. Say “Hey Mai, read my briefing” or speak within seven seconds of the phrase. Browser recognition may process ambient speech online. Stops after a request or when hidden. |
| [Conversation memory](mai/memory.py) | Opt in under Ask Mai to share the last four saved question and answer pairs plus a saved preference with the configured model. The separate opt-in archive retains up to 100 saved turns for local search. Search results stay out of prompts. Clear all memory deletes all three for paired devices. |
| [PC reminders](mai/reminders.py) | Optional Windows alerts for Daybook, meetings and fixed departure buffers run while the server is open. [Configuration](docs/setup.md#pc-reminders) |
| [Siri and Messages](docs/iphone.md) | Create two iPhone shortcuts for spoken briefings and contact selection. Review every message before sending. |
| [Voice and personality](mai/static/personality.js) | Select a device voice and speed. Mai uses dry humor and encouragement, with a straightforward tone for sensitive questions. |

## Data boundaries

Calendar and Daybook reads share a five-minute cache across devices. Local commands use the current snapshot. Unrecognized questions go to the configured model, so check dictated text using keyboard input for sensitive requests. Calendar data and planner records are never automatically added to the prompt. Speech providers can receive audio. General questions and optional API recordings can incur charges. When memory is off, no saved conversations are sent. Each API operation has a five-second cooldown and no automatic retries. The app does not read ChatGPT conversations or account memory.

## Code map

| Area | Responsibility |
| --- | --- |
| [Server](mai/server.py) | Pairing, session guard, shared cache and question endpoint |
| [Agenda](mai/agenda.py) and [Daybook](mai/daybook.py) | Recurring events, time zones and read-only daily totals |
| [Speech](mai/static/speech.js) and [audio](mai/audio.py) | Microphone lifecycle, optional transcription and spoken playback |
| [Commands](mai/static/commands.mjs) and [routes](mai/static/routes.mjs) | Local intent matching and encoded device links |
| [Briefing](mai/static/briefing.js) and [reminders](mai/static/reminders.js) | Calendar rendering, goals and visible reminders |
| [Voice client](voice/) | Separate one-question terminal mode and shared model adapter |

The original terminal workflow runs with `python -m pip install -r dependencies/requirements.txt` followed by `python -m voice`. It requires microphone support, an OpenAI API key, Google speech recognition and a working local speech engine.

## Tests

From the repository root, run `python -m unittest discover` and `node --test tests/routes.test.mjs`. The browser suite uses Playwright with mocked speech and API responses. Install it with `python -m pip install playwright` and `python -m playwright install chromium`, then run `python -m tests.browser` and `python -m tests.browser_meals`. The suite uses temporary localhost sessions without contacting real accounts.

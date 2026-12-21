# iPhone shortcuts

Start with [private HTTPS and pairing](setup.md). Shortcuts are created on your iPhone and require your permission. No contact list is uploaded to Mai.

## Mai Briefing

Generate a separate token in PowerShell before launching the server. Keep the terminal private.

```powershell
$env:MAI_SHORTCUT_TOKEN = py -3.12 -c "import secrets; print(secrets.token_urlsafe(32))"
$env:MAI_SHORTCUT_TOKEN
.\scripts\Start-Mai.cmd
```

Create a shortcut named **Mai Briefing** in Apple Shortcuts.

1. Add **Get Contents of URL** with GET and the private HTTPS address ending in `/shortcuts/briefing`.
2. Set the Authorization header to `Bearer ` followed by the generated token. Keep this shortcut private. Anyone with this credential and network access can read the summary.
3. Add **Get Dictionary Value** with the key `briefing`, then **Speak Text** using that value.
4. Invoke it with “Siri, Mai Briefing.” The response contains the next timed meeting and Daybook status. It has no permission to ask billed questions or read conversation memory.

The token remains valid until replaced or removed from the service environment and the service restarted. Generating a new token requires updating the shortcut. Removing it disables this endpoint.

## Mai Message

Create **Mai Message** with that exact name. Accept text input. Add **Select Contact**, then **Get Phone Numbers from Input** using that contact. Use **Choose from List** for a number. Add **Send Message** with the message set to the original **Shortcut Input** and the recipient set to the chosen number. Keep **Show When Run** enabled so Messages displays a compose sheet for review. Do not configure unattended sending.

Type a draft in Mai and tap **Choose contact with Mai Message**. The draft passes to the local shortcut as URL text. Check the number and content before sending. Avoid sensitive text in URLs. If Shortcuts isn't configured, use Copy draft and Open Messages. For a fully hands-free message on the road use Siri directly.

[Apple URL input reference](https://support.apple.com/guide/shortcuts/apd624386f42/ios) · [Apple HTTP actions](https://support.apple.com/guide/shortcuts/apd58d46713f/ios)

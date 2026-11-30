# Mosaed: an AI assistant that lives in your terminal

<img src="assets/waheed.png" width="90" align="left" alt="Waheed Adel Gharib">

**By [Waheed Adel Gharib](https://github.com/waheed-adel-gharib)**

Type what you want in plain English. Mosaed opens your apps, finds your files, tidies your messy folders, keeps your notes and reminders, transcribes your voice notes, and answers open questions with AI. It also includes WhatsApp and Telegram bots that use the official APIs, with a safety guard so only you can trigger actions. Those bots are written and tested locally with simulated messages; no Meta app or bot token is connected yet, so nothing is live on either channel.

Pure Python, **zero external packages to install**, and **no keys or secrets in the code**.

<br clear="left">

## Screenshots

The graphical window (`python -m mosaed gui`). The glowing head, particle field and wave lines are drawn with plain tkinter canvas calls - no images, no extra packages:

![Graphical window](screenshots/window.png)

Chatting with the assistant in the terminal:

![Chat demo](screenshots/demo-chat.png)

Organizing a folder and searching files:

![Files demo](screenshots/demo-files.png)

The WhatsApp bot handling a voice note, refusing a stranger, and confirming a risky command (all simulated locally):

![WhatsApp demo](screenshots/demo-whatsapp.png)

## Run it (Windows)

1. Install Python from [python.org](https://www.python.org/downloads/) (check **"Add python.exe to PATH"** during setup).
2. Download the code: click **Code > Download ZIP** on this page and extract it (or `git clone https://github.com/waheed-adel-gharib/mosaed.git`).
3. Open a terminal inside the folder (right-click > "Open in Terminal") and run:

```
python -m mosaed                    # chat mode (terminal)
python -m mosaed gui                # graphical chat window
python -m mosaed "open calculator"  # one command
python -m mosaed whatsapp           # run the WhatsApp bot
python -m mosaed telegram           # run the Telegram bot
python -m mosaed config             # show settings status
```

## Commands

| Command | Example |
|---|---|
| Open an app | `open calculator` / `open notepad` / `open terminal` |
| Open a website | `open google.com` / `open youtube` |
| Find files | `find file report` / `find photos in downloads` |
| Organize a folder | `organize downloads folder` (or `... preview` - no moving) |
| Time and date | `what time is it` / `what's today` |
| System info | `system info` |
| Notes | `add note ...` / `show notes` / `clear notes` |
| Reminders | `remind me ...` / `show reminders` |
| Voice notes | `transcribe voice-note.ogg` (needs `MOSAED_API_KEY`) |
| Anything else | answered by AI (if a key is configured) |

Arabic aliases work too (`افتح الحاسبة`), but English is the interface.

## AI replies (optional)

Mosaed works fully offline without any keys. To answer open questions with AI, set these variables (any OpenAI-compatible service):

```
set MOSAED_API_KEY=your-key
set MOSAED_BASE_URL=https://api.openai.com/v1
set MOSAED_MODEL=gpt-4o-mini
```

## Voice notes

The graphical window (`python -m mosaed gui`) mirrors the design mockup: dark theme, sidebar, chat bubbles, and a voice-file button that picks an audio file to transcribe (it does not record from the microphone). tkinter ships with Python on Windows and macOS; on Linux install python3-tk.

`transcribe <audio file>` turns a recording into text through any OpenAI-compatible speech API (`MOSAED_API_KEY`, model from `MOSAED_VOICE_MODEL`, default whisper-1). Voice notes sent to the WhatsApp or Telegram bot are downloaded and transcribed the same way, then handled like typed commands. Live microphone recording is not included: the Python standard library cannot capture a mic portably.

## Chat bots with a safety guard (WhatsApp + Telegram)

Both bots run your commands from chat, with two safety layers always on:

1. **Allow-list:** only owner IDs in `MOSAED_OWNER_IDS` (your WhatsApp number and/or Telegram user ID) can trigger anything. Everyone else gets a polite refusal. If the variable is not set, remote commands are disabled entirely.
2. **Confirmation:** risky commands (opening apps or websites, organizing or modifying files, clearing notes) must be confirmed: the bot asks first, and only a YES runs them.

### WhatsApp (official Cloud API)

The bot receives messages on a webhook and replies through the Graph API. No unofficial WhatsApp libraries (account ban risk).

Setup from [Meta for Developers](https://developers.facebook.com/):

1. Create a new Business app and add the WhatsApp product.
2. Meta gives you a **free test number** for development; add your own number as a test recipient (a real launch needs a dedicated number).
3. Copy the temporary access token and the Phone Number ID.
4. Set the variables (see `.env.example`):

```
set WHATSAPP_VERIFY_TOKEN=a-password-you-choose
set WHATSAPP_ACCESS_TOKEN=token-from-meta
set WHATSAPP_PHONE_NUMBER_ID=phone-number-id-from-meta
python -m mosaed whatsapp
```

5. For testing from your phone, expose the server with `ngrok http 8000` and paste the URL in the webhook settings in the Meta dashboard.

**Status today: not connected.** No Meta app exists for this project yet, so nothing is live on WhatsApp. What is done: the webhook, the Graph API replies, the owner allowlist and the tests, all exercised with simulated payloads (see the screenshot). What is left: the Meta Business setup above, a token, and a public HTTPS URL for the webhook. Live delivery has not been tested.

### Telegram (official Bot API)

1. Create a bot with [@BotFather](https://t.me/BotFather) and copy its token.
2. Set the variables:

```
set TELEGRAM_BOT_TOKEN=token-from-botfather
set MOSAED_OWNER_IDS=your-telegram-user-id
python -m mosaed telegram
```

3. Expose the server (`ngrok http 8001`) and register the webhook:
   `curl -F url=https://YOUR-URL/webhook https://api.telegram.org/bot$TELEGRAM_BOT_TOKEN/setWebhook`

**Honesty note:** same as WhatsApp, tested locally with simulated payloads only.

## Tests

```
python -m unittest discover -s tests -v
```

55 tests cover: command parsing, file search and organizing, notes, API request shapes (AI, speech, WhatsApp, Telegram), the channel safety guard, both webhooks with simulated payloads including voice notes, and the GUI logic that does not need a display.

## Current limits (honest list)

- Tested on Linux. The Windows/macOS app-opening map is written but not yet tested on real machines.
- Reminders are saved to a list; there's no background alarm yet.
- Voice input is file-based (or voice notes via the bots); no live microphone recording.
- The WhatsApp and Telegram bots were tested with simulated payloads only, not live accounts.
- The GUI was run and captured on Linux (see the screenshot at the top); it has not been run on Windows or macOS yet. Its display-free logic is covered by the tests.

## Roadmap

- Live microphone voice commands (needs a recording library)
- A real background alarm for reminders
- Publishing the bots on dedicated numbers

## Contributing and license

Suggestions and pull requests are welcome. MIT license - see [LICENSE](LICENSE).

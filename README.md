# Mosaed — your English-speaking desktop assistant

<img src="assets/waheed.png" width="90" align="left" alt="Waheed Adel Gharib">

**By [Waheed Adel Gharib](https://github.com/waheed-adel-gharib)**

Mosaed is a personal assistant that lives in your terminal: it opens apps and websites, searches your files, organizes your folders, keeps your notes and reminders, and answers open questions with AI. It also ships with an official WhatsApp bot (Meta WhatsApp Business Cloud API) so it can reply to you in chat.

Built with pure Python - **no external packages to install**, and **no keys or secrets in the code**.

<br clear="left">

## Screenshots

Chatting with the assistant:

![Chat demo](screenshots/demo-chat.png)

Organizing a folder and searching files:

![Files demo](screenshots/demo-files.png)

The WhatsApp bot handling a simulated incoming message locally:

![WhatsApp demo](screenshots/demo-whatsapp.png)

## Run it (Windows)

1. Install Python from [python.org](https://www.python.org/downloads/) (check **"Add python.exe to PATH"** during setup).
2. Download the code: click **Code > Download ZIP** on this page and extract it (or `git clone https://github.com/waheed-adel-gharib/mosaed.git`).
3. Open a terminal inside the folder (right-click > "Open in Terminal") and run:

```
python -m mosaed                    # chat mode
python -m mosaed "open calculator"  # one command
python -m mosaed whatsapp           # run the WhatsApp bot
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
| Anything else | answered by AI (if a key is configured) |

Arabic aliases work too (`افتح الحاسبة`), but English is the interface.

## AI replies (optional)

Mosaed works fully offline without any keys. To answer open questions with AI, set these variables (any OpenAI-compatible service):

```
set MOSAED_API_KEY=your-key
set MOSAED_BASE_URL=https://api.openai.com/v1
set MOSAED_MODEL=gpt-4o-mini
```

## WhatsApp bot (official Cloud API)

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

**Honesty note:** the bot was tested locally with simulated payloads (see the screenshot and the tests). Real delivery on WhatsApp needs the Meta Business setup above and hasn't been tested live yet.

## Tests

```
python -m unittest discover -s tests -v
```

32 tests cover: command parsing, file search and organizing, notes, API request shapes, and the webhook with simulated payloads.

## Current limits (honest list)

- Tested on Linux. The Windows/macOS app-opening map is written but not yet tested on real machines.
- Reminders are saved to a list; there's no background alarm yet.
- No voice commands yet (on the roadmap).
- The WhatsApp bot was tested with simulated payloads only, not a live number.

## Roadmap

- Voice commands (microphone + spoken replies)
- A simple graphical interface
- A real background alarm for reminders
- Publishing the bot on a dedicated WhatsApp number

## Contributing and license

Suggestions and pull requests are welcome. MIT license - see [LICENSE](LICENSE).

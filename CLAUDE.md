# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A Telegram bot that takes a song name or YouTube URL from the user, downloads the audio via `yt-dlp`, converts it to MP3 with ffmpeg, and sends the file directly to the Telegram chat. No persistent storage — everything happens in a `tempfile.TemporaryDirectory` that is cleaned up after each request.

## Setup

```bash
# 1. Install system dependency (macOS)
brew install ffmpeg

# 2. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 3. Install Python dependencies
pip install -r requirements.txt

# 4. Configure token
cp .env.example .env
# Edit .env and set BOT_TOKEN to the token from @BotFather
```

## Running the bot

```bash
python bot.py
```

## Architecture

Everything lives in `bot.py` — there is intentionally no module split:

- **`main()`** — builds the `Application`, registers two handlers, starts long-polling.
- **`start` handler** — replies with a usage hint.
- **`handle_message` handler** — the core flow:
  1. Detects whether the input is a YouTube URL or a freetext query.
  2. Passes `ytsearch1:<query>` (or the URL directly) to `yt-dlp`.
  3. `yt-dlp` downloads and ffmpeg post-processes to MP3 inside a `tempfile.TemporaryDirectory`.
  4. The MP3 is sent via `reply_audio`; the temp dir is deleted automatically on context exit.
- **`build_ydl_opts()`** — centralises all yt-dlp config (format, quality, postprocessor).

## Key constraints

- `MAX_FILE_SIZE_MB = 50` — Telegram Bot API rejects audio uploads larger than 50 MB via `sendAudio`. Files above this limit are rejected with an explanatory message before attempting the upload.
- The bot uses `python-telegram-bot` v21 (async). All handlers must be `async def` and use `await`.
- yt-dlp search syntax: `ytsearch1:` returns exactly one result. Change the number to allow more candidates.

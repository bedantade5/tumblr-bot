# Automated Tumblr Bot

An automated Tumblr posting bot that generates short, character-driven text posts using [Groq](https://groq.com/) inference and publishes them to a configured blog on a human-like schedule. The bot is designed to run unattended: a background scheduler picks random posting times each day, generates fresh content through an LLM, and pushes the result to Tumblr via the official API.

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Project Structure](#project-structure)
- [How It Works](#how-it-works)
- [Customization](#customization)
- [Logging and Troubleshooting](#logging-and-troubleshooting)
- [Security Notes](#security-notes)

---

## Overview

Tumblr Bot combines three concerns into a small, maintainable Python codebase:

1. **Content generation** — Groq's OpenAI-compatible API produces post text guided by a detailed system prompt and randomized topic seeds.
2. **Publishing** — Posts are sent to Tumblr as published text posts using OAuth-authenticated API credentials.
3. **Scheduling** — A long-running scheduler generates a daily posting plan with randomized times, minimum spacing between posts, and grace-period handling for late starts.

The bot can also be run manually for a single post, or in dry-run mode to preview generated content without publishing.

---

## Features

- **LLM-powered post generation** via Groq (`llama-3.3-70b-versatile` by default) using the standard OpenAI Python SDK
- **Configurable persona** — voice, tone, and content rules live in `persona.py` and can be edited without touching the rest of the pipeline
- **Topic diversity** — random topic seeds plus recent-post deduplication reduce repetitive output
- **Automated daily scheduling** — configurable post count, active hours, and minimum gap between posts
- **Missed-slot protection** — if the scheduler starts late, stale time slots are skipped instead of flooding the blog
- **Dry-run mode** — generate and preview posts locally before going live
- **Structured logging** — console and file output via `sunny_bot.log`
- **Post history tracking** — local JSON history feeds back into generation prompts to avoid repeating recent topics

---

## Architecture

```
┌─────────────────┐     ┌──────────────┐      ┌─────────────────┐
│   scheduler.py  │────▶│    bot.py    │────▶│ tumblr_client.py│
│  (daily loop)   │     │ (single run) │      │  (Tumblr API)   │
└────────┬────────┘     └──────┬───────┘      └─────────────────┘
         │                     │
         │              ┌──────▼───────┐
         │              │  persona.py  │
         │              │ (Groq / LLM) │
         │              └──────┬───────┘
         │                     │
         └──────────────┬──────┘
                        │
                 ┌──────▼───────┐
                 │   config.py  │
                 │  (.env vars) │
                 └──────────────┘
```

| Module | Responsibility |
|--------|----------------|
| `config.py` | Loads environment variables, validates required secrets, exposes shared settings and logging |
| `persona.py` | Defines the writing persona, topic seeds, and Groq chat completion call |
| `bot.py` | Orchestrates one full run: generate → (optionally) publish → save history |
| `tumblr_client.py` | Wraps `pytumblr2` for credential verification and post creation |
| `scheduler.py` | Long-running process that plans daily post times and triggers `bot.run()` |

---

## Prerequisites

- **Python 3.10+** (3.12 recommended)
- A **[Groq API key](https://console.groq.com/keys)** with access to chat completions
- A **[Tumblr OAuth application](https://www.tumblr.com/oauth/apps)** with consumer key/secret and user access tokens
- A Tumblr blog you are authorized to post to

---

## Installation

1. **Clone or download the project** and open a terminal in the project directory:

   ```powershell
   cd path\to\sunny-tumblr-bot
   ```

2. **Create and activate a virtual environment** (recommended):

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

3. **Install dependencies**:

   ```powershell
   pip install -r requirements.txt
   ```

4. **Create your environment file**:

   Copy the example below into a new `.env` file in the project root. See [Configuration](#configuration) for full details.

---

## Configuration

All secrets and tunable settings are loaded from `.env` via `python-dotenv`. Required variables must be set to real values; placeholder strings containing `your_` are rejected at startup.

### Required variables

| Variable | Description |
|----------|-------------|
| `GROQ_API_KEY` | Your Groq API key from [console.groq.com/keys](https://console.groq.com/keys) |
| `TUMBLR_CONSUMER_KEY` | Tumblr app consumer key |
| `TUMBLR_CONSUMER_SECRET` | Tumblr app consumer secret |
| `TUMBLR_OAUTH_TOKEN` | OAuth token for the posting account |
| `TUMBLR_OAUTH_TOKEN_SECRET` | OAuth token secret for the posting account |

### Optional variables

| Variable | Default | Description |
|----------|---------|-------------|
| `GROQ_MODEL` | `llama-3.3-70b-versatile` | Groq model ID for text generation |
| `GROQ_BASE_URL` | `https://api.groq.com/openai/v1` | Groq OpenAI-compatible API base URL |
| `TUMBLR_BLOG_NAME` | `visiblyfrustrated` | Target blog identifier (without `.tumblr.com`) |
| `LOG_LEVEL` | `INFO` | Python logging level (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |
| `POSTS_PER_DAY_MIN` | `4` | Minimum posts scheduled per day |
| `POSTS_PER_DAY_MAX` | `5` | Maximum posts scheduled per day |
| `ACTIVE_HOUR_START` | `9` | Start of daily posting window (24-hour, inclusive) |
| `ACTIVE_HOUR_END` | `23` | End of daily posting window (24-hour, inclusive) |
| `MIN_GAP_MINUTES` | `45` | Minimum minutes between consecutive scheduled posts |

### Example `.env`

```env
# Groq API
GROQ_API_KEY=your_groq_api_key_here

# Optional Groq overrides
# GROQ_MODEL=llama-3.3-70b-versatile
# GROQ_BASE_URL=https://api.groq.com/openai/v1

# Tumblr API (from https://www.tumblr.com/oauth/apps)
TUMBLR_CONSUMER_KEY=your_consumer_key
TUMBLR_CONSUMER_SECRET=your_consumer_secret
TUMBLR_OAUTH_TOKEN=your_oauth_token
TUMBLR_OAUTH_TOKEN_SECRET=your_oauth_token_secret

# Tumblr blog to post to (without .tumblr.com)
TUMBLR_BLOG_NAME=your-blog-name

# Optional
LOG_LEVEL=INFO

# Scheduler settings
POSTS_PER_DAY_MIN=4
POSTS_PER_DAY_MAX=5
ACTIVE_HOUR_START=9
ACTIVE_HOUR_END=23
MIN_GAP_MINUTES=45
```

### Obtaining Tumblr credentials

1. Register an application at [tumblr.com/oauth/apps](https://www.tumblr.com/oauth/apps).
2. Note the **Consumer Key** and **Consumer Secret**.
3. Complete the OAuth flow for your account to obtain **OAuth Token** and **OAuth Token Secret**. The `pytumblr2` library expects user-level tokens with posting permissions for the target blog.

---

## Usage

### Generate a single post (publish to Tumblr)

```powershell
python bot.py
```

This will:

1. Call Groq to generate post text
2. Print the result to the console
3. Verify Tumblr credentials
4. Publish the post
5. Append an excerpt to `post_history.json`

### Preview without publishing (dry run)

```powershell
python bot.py --dry-run
```

Generates and prints the post but skips Tumblr publishing and history updates. Useful for testing persona changes or API connectivity.

### Run the automated scheduler

**Foreground (with console output):**

```powershell
python scheduler.py
```

**Background on Windows (no console window):**

```powershell
run_scheduler.bat
```

**Foreground with pause on exit (debugging):**

```powershell
run_scheduler_debug.bat
```

The scheduler:

- Generates a new set of random post times each calendar day
- Polls every 30 seconds for due slots
- Triggers `bot.run()` when a slot falls within a 2-minute grace window
- Skips slots that were missed because the scheduler started too late

Stop the scheduler with `Ctrl+C`.

---

## Project Structure

```
sunny-tumblr-bot/
├── bot.py                  # Single-run entry point
├── config.py               # Environment loading and shared settings
├── persona.py              # LLM persona, prompts, and generation logic
├── scheduler.py            # Daily scheduling loop
├── tumblr_client.py        # Tumblr API wrapper
├── requirements.txt        # Python dependencies
├── run_scheduler.bat       # Launch scheduler in background (Windows)
├── run_scheduler_debug.bat # Launch scheduler in foreground (Windows)
├── .env                    # Secrets and config (not committed)
├── .gitignore
├── post_history.json       # Generated at runtime — recent post excerpts
├── schedule_state.json     # Generated at runtime — today's schedule state
└── sunny_bot.log           # Generated at runtime — application log
```

Runtime files (`post_history.json`, `schedule_state.json`, `sunny_bot.log`) are listed in `.gitignore` and created automatically on first run.

---

## How It Works

### Post generation

1. `persona.generate_post()` builds a user prompt from a random topic seed in `TOPIC_SEEDS`.
2. If `post_history.json` exists, the last 10 post excerpts are included so the model avoids repeating recent topics.
3. An OpenAI-compatible client is pointed at Groq's endpoint with your API key.
4. A chat completion is requested with:
   - **System message** — the full persona prompt from `SYSTEM_PROMPT`
   - **User message** — the dynamically built generation request
   - **Temperature** — `1.0` for varied output
   - **Max tokens** — `600`

### Publishing

1. `TumblrClient.verify_credentials()` calls the Tumblr `/user/info` endpoint.
2. `TumblrClient.publish_post()` creates a published text post on the configured blog.
3. `bot.py` saves a 140-character excerpt, timestamp, and post ID to `post_history.json` (capped at 30 entries).

### Scheduling

Each day, the scheduler:

1. Randomly picks a post count between `POSTS_PER_DAY_MIN` and `POSTS_PER_DAY_MAX`.
2. Generates time slots within `[ACTIVE_HOUR_START, ACTIVE_HOUR_END]` respecting `MIN_GAP_MINUTES`.
3. Persists the plan to `schedule_state.json` with a `fired` list to track completed slots.
4. At each due slot (within a 2-minute grace period), invokes the full bot pipeline.

If the active window and gap settings cannot fit the requested number of posts, the scheduler automatically reduces the count and logs a warning.

---

## Customization

### Editing the persona

Open `persona.py` and modify `SYSTEM_PROMPT` to change voice, tone, length constraints, and content rules. This is the primary lever for shaping what the bot posts.

### Adding topic variety

Extend the `TOPIC_SEEDS` list in `persona.py` with new scenario prompts. Each run randomly selects one seed to steer the generation.

### Changing the LLM model

Set `GROQ_MODEL` in `.env` to any Groq model that supports chat completions. The default `llama-3.3-70b-versatile` offers a strong balance of quality and speed for short-form text.

### Adjusting posting frequency

Tune `POSTS_PER_DAY_MIN`, `POSTS_PER_DAY_MAX`, `ACTIVE_HOUR_START`, `ACTIVE_HOUR_END`, and `MIN_GAP_MINUTES` in `.env`. Ensure the window is large enough to accommodate the gap between posts; the scheduler will clamp the daily count if the configuration is impossible.

---

## Logging and Troubleshooting

Logs are written to both the console and `sunny_bot.log` with timestamps, levels, and module names.

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| `Missing or unconfigured environment variable: GROQ_API_KEY` | Placeholder or missing key in `.env` | Set a valid Groq API key |
| `Model not found` | Invalid `GROQ_MODEL` value | Check available models in the Groq console |
| `Tumblr credential check failed` | Invalid or expired OAuth tokens | Re-run OAuth and update `.env` |
| `Generation returned empty content` | Model returned no text | Retry; consider lowering temperature or changing model |
| Scheduler skips all slots | Started after the grace window | Normal behavior; wait for the next day's schedule or delete `schedule_state.json` to regenerate |
| Posts feel repetitive | History file empty or persona too narrow | Run a few posts to populate history; expand `TOPIC_SEEDS` |

Enable verbose output for debugging:

```env
LOG_LEVEL=DEBUG
```

---

## Security Notes

- **Never commit `.env`** — it is excluded via `.gitignore` and contains API keys and OAuth secrets.
- **Rotate credentials** if they are ever exposed in logs, screenshots, or version control.
- **Use a dedicated Tumblr app** with only the permissions required for posting.
- **Review generated content** with `--dry-run` after persona changes before enabling the scheduler.

---

## Dependencies

| Package | Purpose |
|---------|---------|
| `openai` | OpenAI-compatible client for Groq chat completions |
| `pytumblr2` | Tumblr REST API client |
| `python-dotenv` | Load `.env` configuration at startup |

---

## License

This project is provided as-is for personal use. Add a license file here if you plan to distribute or open-source the codebase.

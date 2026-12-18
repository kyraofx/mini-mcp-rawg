# RAWG Game Lookup

A read-only MCP server that lets an AI assistant look up video games in the [RAWG](https://rawg.io) database, built to learn how to wrap a real external API as an MCP tool safely.

*Part of [Workshop](https://github.com/kyraofx/workshop) — a collection of hands-on technical learning projects.*

**Category:** AI Integrations  
**Learning Focus:** Model Context Protocol (MCP): wrapping an external API safely  
**Created:** December 2026  
**Status:** Completed  
**Availability:** Local Only

## Overview

RAWG Game Lookup is a small MCP server with two tools. Any MCP client (Claude Code, MCP Inspector, or your own) can ask it to find games by name and get the details of one game: release date, ratings, genres, platforms, developers and a description.

The server sits between the AI and RAWG's API. The AI only sees two narrow tools; the server checks every input, holds the API key, talks to RAWG, and turns every failure into a clear message.

```
AI app (Claude Code)  ⇄  MCP (stdio)  ⇄  server.py  ⇄  HTTPS  ⇄  RAWG API
```

The project started as a NASA Astronomy Picture of the Day server. NASA archived that API on 2026-12-01, and its replacement needs no key and silently ignores date filters, so the project switched to RAWG (see Testing & Results).

> Game data and descriptions come from [RAWG](https://rawg.io). Not affiliated with or endorsed by RAWG.

## Features

- **2 read-only tools:**
  - `search_games(query)` — up to 5 matches with id, name, release date, rating and platforms
  - `get_game(game_id)` — one game's description, ratings (players' and Metacritic), genres, platforms, developers and website
- **Input validation before any API call:** search text 1–100 characters; game ids limited to lowercase letters, digits and hyphens, which also blocks path tricks like `../../users`
- **The API key stays on the server:** read from `.env`, never sent to the model, never in an error message (RAWG puts the key in the request URL, and raw HTTP errors print that URL)
- **Clear errors for every failure:** missing or wrong key, unknown game, rate limit, timeout, RAWG outage, no network
- **Useful search results:** RAWG's own order puts unknown games first, so the server takes the 10 most relevant matches and sorts them by popularity
- **Source credit in every result**, as RAWG's terms require
- Tools marked read-only (`read_only_hint`) so clients know they change nothing

## Technologies

- Python
- MCP Python SDK 2.x (`MCPServer`)
- httpx (async HTTP client)
- python-dotenv
- RAWG Video Games Database API
- Claude Code

## How It Works

1. An MCP client starts `server.py` as a local process and talks to it over stdio. You don't run the server yourself; the client does.
2. The client discovers the two tools. The model decides when to call them.
3. Each tool call goes through three guards: validate the input, call RAWG with the key from `.env`, and turn any failure into a written-by-hand `ToolError`.
4. The server returns only the fields the model needs, with descriptions shortened, plus a source line crediting RAWG.
5. A typical flow: *"Who made The Witcher 3?"* → `search_games("witcher 3")` → id `the-witcher-3-wild-hunt` → `get_game(...)` → answer.

## Project Structure

- `server.py` — The MCP server: validation, the RAWG call with error handling, and the two tools
- `requirements.txt` — Project dependencies
- `.env.example` — The environment variable the server needs (no value)
- `.gitignore` — Excluded local and sensitive files, including `.env`
- `README.md` — Project documentation

## How to Run

Get a free API key at [rawg.io/apidocs](https://rawg.io/apidocs), then put it in a `.env` file in this folder:

```bash
RAWG_API_KEY=your-key-here
```

Create a virtual environment and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Connect to Claude Code** (available in every folder):

```bash
claude mcp add rawg -s user -- "$(pwd)/.venv/bin/python" "$(pwd)/server.py"
```

Then open a new Claude Code session and ask things like *"Who made The Witcher 3 and what's its Metacritic score?"*

**Test in MCP Inspector:**

```bash
npx @modelcontextprotocol/inspector .venv/bin/python server.py
```

> Tip: if the project lives in an iCloud-synced folder (like Desktop on macOS), name the virtual environment `.venv.nosync` and symlink it as `.venv` so iCloud doesn't sync or evict its files.

## Testing & Results

Both tools were exercised through a Python MCP client over stdio, and every result was checked for the API key:

| Test | Expected | Result |
|---|---|---|
| `search_games("witcher")` | The Witcher 3 first, with ids | ✅ |
| Same search for dune, elden ring, zelda, hades, stardew | The well-known game near the top | ✅ |
| `get_game("the-witcher-3-wild-hunt")` | 2015-05-18, Metacritic 92, CD PROJEKT RED | ✅ |
| `get_game("no-such-game-zzzz-123")` | "RAWG has no game with that id" | ✅ |
| Empty or 150-character search | Rejected before calling RAWG | ✅ |
| `get_game("../../users")`, `get_game("witcher 3!")` | Rejected as not a game id | ✅ |
| No key / wrong key | Clear message pointing to `.env` | ✅ |
| Key appears in any output | Never | ✅ |

**Lessons learned:**

- **Check the API before writing the tool.** The first target, NASA's APOD API, returned 503s that looked like an outage; it had been archived. Its replacement answered every date filter, even `date=garbage`, with today's pictures and HTTP 200. A tool built on it would have given wrong answers with no error.
- **Passing every error test isn't enough; check the answers are right.** RAWG's search for "witcher" returned a web game rated 0 first. Nothing failed, but the model would have described the wrong game. Re-sorting the top matches by popularity fixed it.
- **Never forward raw HTTP errors to the model.** httpx's error message includes the full request URL, and RAWG's URL contains the API key. Every error message here is written by hand.

---

### About Workshop

Workshop is my personal collection of small technical projects created to explore technologies through hands-on learning and experimentation.

Projects are intentionally limited in scope. They may be deployed, run locally, remain experimental, or be unfinished. They are not intended for production use or active maintenance.

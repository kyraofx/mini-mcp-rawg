# RAWG Game Lookup

A read-only MCP server that lets an AI assistant look up video games in the RAWG database.

*Part of [Workshop](https://github.com/kyraofx/workshop) — a collection of hands-on technical learning projects.*

**Category:** AI Integrations  
**Learning Focus:** MCP Server Development, External API Integration  
**Created:** December 2026  
**Status:** Completed  
**Availability:** Local Only

## Overview

RAWG Game Lookup was created to explore how an MCP server can wrap a real external API safely, so an AI assistant can use it without seeing the API key or sending unchecked input.

AI assistants such as Claude Code can search for games by name and retrieve a game's release date, ratings, genres, platforms, developers, and description.

## Features

- Game search by name
- Game details by ID
- Read-only MCP tools
- Input validation before every API request
- Server-side API key management
- Error handling for invalid keys, unknown games, rate limits, timeouts, and outages
- Search results sorted by popularity
- Source attribution in every result

## Technologies

- Python
- MCP Python SDK
- HTTPX
- python-dotenv
- RAWG API
- HTTP and JSON
- Claude Code

## How It Works

1. An MCP client, such as Claude Code, starts the server and discovers its tools.
2. The AI model decides when to call a tool.
3. The server validates the input.
4. The server sends an HTTP request to the RAWG API with the API key stored in `.env`.
5. Failed requests are converted into clear error messages that never include the API key.
6. The server returns only the required fields to the AI model.

## MCP Tools

| Tool | Input | Description |
|---|---|---|
| `search_games` | `query` | Search games by name and return up to 5 matches |
| `get_game` | `game_id` | Retrieve the details of a single game |

## Example Response

`get_game("the-witcher-3-wild-hunt")`, description shortened:

```json
{
    "id": "the-witcher-3-wild-hunt",
    "name": "The Witcher 3: Wild Hunt",
    "released": "2015-05-18",
    "rating": 4.64,
    "metacritic": 92,
    "genres": ["Action", "RPG"],
    "developers": ["CD PROJEKT RED"],
    "description": "The third game in a series, it holds nothing back from the player...",
    "source": "Data from RAWG (https://rawg.io)"
}
```

## Project Structure

- `server.py` — MCP server, input validation, and RAWG API integration
- `requirements.txt` — Project dependencies
- `.env.example` — Required environment variable
- `.gitignore` — Excluded local and sensitive files
- `README.md` — Project documentation

## How to Run

Clone the repository:

```bash
git clone https://github.com/kyraofx/mini-mcp-rawg.git
cd mini-mcp-rawg
```

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file with a free API key from [rawg.io/apidocs](https://rawg.io/apidocs):

```bash
RAWG_API_KEY=your-key-here
```

### Claude Code

```bash
claude mcp add rawg -s user -- "$(pwd)/.venv/bin/python" "$(pwd)/server.py"
```

Open a new Claude Code session and ask, for example, "Who made The Witcher 3?"

### MCP Inspector

```bash
npx @modelcontextprotocol/inspector .venv/bin/python server.py
```

## Testing & Results

| Test Scenario | Result |
|---|---|
| Search for "witcher" | The Witcher 3 returned first |
| Valid game ID | Game details returned |
| Unknown game ID | Not-found error |
| Empty or too-long search | Rejected before the API request |
| Invalid game ID (`../../users`) | Rejected before the API request |
| Missing or invalid API key | Clear configuration error |
| API key in any response | Never included |

All scenarios were tested with a Python MCP client over stdio against the live RAWG API.

Game data comes from [RAWG](https://rawg.io). This project is not affiliated with RAWG.

---

### About Workshop

Workshop is my personal collection of small technical projects created to explore technologies through hands-on learning and experimentation.

Projects are intentionally limited in scope. They may be deployed, run locally, remain experimental, or be unfinished. They are not intended for production use or active maintenance.

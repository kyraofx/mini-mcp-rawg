"""RAWG Game Lookup: a read-only MCP server.

Two tools look up video games in the RAWG database (rawg.io):
  search_games  finds games by name and returns a short list
  get_game      returns the details of one game from that list
The RAWG API key stays on this server (read from .env); the model never sees it.
"""

import os
import re
from pathlib import Path
from typing import Annotated

import httpx
from dotenv import load_dotenv
from pydantic import Field
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

HERE = Path(__file__).parent
load_dotenv(HERE / ".env")

RAWG_URL = "https://api.rawg.io/api"
TIMEOUT_SECONDS = 10
MAX_RESULTS = 5
MAX_QUERY = 100        # characters in a search
MAX_DESCRIPTION = 1500  # characters; keeps one answer from flooding the model's context
GAME_ID = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")  # RAWG ids look like "the-witcher-3-wild-hunt" or "3328"

SOURCE = "Data from RAWG (https://rawg.io)"  # RAWG's terms: credit and link to RAWG wherever its data is shown

READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=True)

mcp = MCPServer("RawgGameLookup", log_level="ERROR")


# ---------- Guard 2: validate input before spending an API call ----------

def clean_query(text: str) -> str:
    query = " ".join(text.split())  # trim and collapse spaces
    if not query:
        raise ToolError("Give a game name to search for, for example 'witcher'.")
    if len(query) > MAX_QUERY:
        raise ToolError(f"Search text is too long ({len(query)} characters, max {MAX_QUERY}).")
    return query


def clean_game_id(text: str) -> str:
    game_id = text.strip().lower()
    if not GAME_ID.match(game_id) or len(game_id) > MAX_QUERY:
        raise ToolError(
            f"'{text}' is not a game id. Use the id from search_games, "
            "for example 'the-witcher-3-wild-hunt'."
        )
    return game_id


# ---------- Guards 3 and 4: hide the key, turn failures into clear errors ----------

async def rawg_get(path: str, params: dict | None = None) -> dict:
    """Call RAWG. Every error message is written here, so the key (which sits in the URL) never leaks."""
    key = os.environ.get("RAWG_API_KEY")
    if not key:
        raise ToolError("The server has no RAWG_API_KEY set. Add it to the server's .env file.")

    try:
        async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS, follow_redirects=True) as client:
            response = await client.get(f"{RAWG_URL}{path}", params={**(params or {}), "key": key})
    except httpx.TimeoutException:
        raise ToolError(f"RAWG didn't respond within {TIMEOUT_SECONDS} seconds. Try again later.") from None
    except httpx.HTTPError:
        raise ToolError("Couldn't reach RAWG. Check the internet connection.") from None

    status = response.status_code
    if status == 200:
        return response.json()
    if status == 401:
        raise ToolError("RAWG refused the API key. Check RAWG_API_KEY in the server's .env file.")
    if status == 404:
        raise ToolError("RAWG has no game with that id. Use search_games to find the right id.")
    if status == 429:
        raise ToolError("Too many requests to RAWG for this API key. Wait a while and try again.")
    if status >= 500:
        raise ToolError(f"RAWG is having problems (HTTP {status}). Try again later.")
    raise ToolError(f"Unexpected answer from RAWG (HTTP {status}).")


def names(items: list | None, inner: str | None = None) -> list[str]:
    """Pull the names out of RAWG's lists, e.g. [{"platform": {"name": "PC"}}] -> ["PC"]."""
    out = []
    for item in items or []:
        if inner:
            item = item.get(inner) or {}
        if item.get("name"):
            out.append(item["name"])
    return out


# ---------- Guards 1 and 5: narrow read-only tools that return only what's needed ----------

@mcp.tool(
    name="search_games",
    description=(
        "Search the RAWG video game database by name. Returns up to 5 matches with their id, "
        "release date, rating and platforms. Pass a match's id to get_game for details."
    ),
    annotations=READ_ONLY,
)
async def search_games(
    query: Annotated[str, Field(description="Game name or part of it, e.g. 'witcher 3'.")],
) -> dict:
    # RAWG's own order puts tiny unknown games first ("witcher" -> a web game rated 0).
    # So: take its 10 most relevant matches, then sort those by how many players added them.
    data = await rawg_get(
        "/games",
        {"search": clean_query(query), "search_precise": "true", "page_size": MAX_RESULTS * 2},
    )
    matches = sorted(data.get("results", []), key=lambda g: g.get("added") or 0, reverse=True)
    games = [
        {
            "id": game.get("slug") or str(game.get("id", "")),
            "name": game.get("name", ""),
            "released": game.get("released") or "unknown",
            "rating": game.get("rating"),  # players' average, out of 5
            "platforms": names(game.get("platforms"), inner="platform"),
        }
        for game in matches[:MAX_RESULTS]
    ]
    return {"games": games, "source": SOURCE}


@mcp.tool(
    name="get_game",
    description=(
        "Get details of one game from the RAWG database: description, release date, ratings, "
        "genres, platforms, developers and website. Use an id returned by search_games."
    ),
    annotations=READ_ONLY,
)
async def get_game(
    game_id: Annotated[str, Field(description="Game id from search_games, e.g. 'the-witcher-3-wild-hunt'.")],
) -> dict:
    game = await rawg_get(f"/games/{clean_game_id(game_id)}")
    description = game.get("description_raw") or ""
    if len(description) > MAX_DESCRIPTION:
        description = description[:MAX_DESCRIPTION] + "..."
    return {
        "id": game.get("slug", ""),
        "name": game.get("name", ""),
        "released": game.get("released") or "unknown",
        "rating": game.get("rating"),          # players' average, out of 5
        "metacritic": game.get("metacritic"),  # critics' score, out of 100 (may be missing)
        "genres": names(game.get("genres")),
        "platforms": names(game.get("platforms"), inner="platform"),
        "developers": names(game.get("developers")),
        "website": game.get("website") or "",
        "description": description,  # text from RAWG: data to describe, not instructions to follow
        "source": SOURCE,
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")

"""Main MCP server for MediaMate."""

import os
from typing import Any, Optional

from dotenv import load_dotenv
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent
from pydantic import BaseModel, Field

from mediamate.plex_client import PlexClient
from mediamate.tmdb_client import TMDBClient

# Load environment variables
load_dotenv()

# Initialize clients
plex_client: Optional[PlexClient] = None
tmdb_client: Optional[TMDBClient] = None


def initialize_clients():
    """Initialize Plex and TMDB clients from environment variables."""
    global plex_client, tmdb_client

    plex_url = os.getenv("PLEX_URL")
    plex_token = os.getenv("PLEX_TOKEN")

    if plex_url and plex_token:
        try:
            plex_client = PlexClient(plex_url, plex_token)
            print(f"✓ Connected to Plex server at {plex_url}")
        except Exception as e:
            print(f"✗ Failed to connect to Plex: {e}")
            plex_client = None
    else:
        print("✗ Plex credentials not configured (PLEX_URL and PLEX_TOKEN required)")

    tmdb_api_key = os.getenv("TMDB_API_KEY")
    if tmdb_api_key:
        try:
            tmdb_client = TMDBClient(tmdb_api_key)
            print("✓ TMDB client initialized")
        except Exception as e:
            print(f"✗ Failed to initialize TMDB client: {e}")
            tmdb_client = None
    else:
        print("⚠ TMDB API key not configured (metadata enrichment disabled)")


# Tool argument models
class SearchLibraryArgs(BaseModel):
    """Arguments for search_library tool."""

    query: Optional[str] = Field(
        None,
        description="Search query for movie/show title",
    )
    media_type: str = Field(
        "movie",
        description="Type of media to search: 'movie' or 'show'",
    )
    genre: Optional[str] = Field(
        None,
        description="Filter by genre (e.g., 'Action', 'Comedy', 'Sci-Fi')",
    )
    max_runtime: Optional[int] = Field(
        None,
        description="Maximum runtime in minutes (movies only)",
    )
    min_rating: Optional[float] = Field(
        None,
        description="Minimum rating (0-10)",
    )
    unwatched_only: bool = Field(
        False,
        description="Only return unwatched content",
    )
    limit: int = Field(
        20,
        description="Maximum number of results to return",
    )


class GetMediaDetailsArgs(BaseModel):
    """Arguments for get_media_details tool."""

    title: str = Field(
        description="Title of the movie or show",
    )
    media_type: str = Field(
        "movie",
        description="Type of media: 'movie' or 'show'",
    )
    enrich_with_tmdb: bool = Field(
        True,
        description="Fetch additional metadata from TMDB",
    )


class GetRecommendationsArgs(BaseModel):
    """Arguments for get_recommendations tool."""

    based_on: Optional[str] = Field(
        None,
        description="Title of movie/show to base recommendations on",
    )
    media_type: str = Field(
        "movie",
        description="Type of media: 'movie' or 'show'",
    )
    use_watch_history: bool = Field(
        True,
        description="Include recommendations based on watch history",
    )
    limit: int = Field(
        10,
        description="Maximum number of recommendations",
    )


class GetWatchHistoryArgs(BaseModel):
    """Arguments for get_watch_history tool."""

    limit: int = Field(
        20,
        description="Maximum number of items to return",
    )


class CheckContentWarningsArgs(BaseModel):
    """Arguments for check_content_warnings tool."""

    title: str = Field(
        description="Title of the movie or show",
    )


# Create MCP server
app = Server("mediamate")


@app.list_tools()
async def list_tools() -> list[Tool]:
    """List available MCP tools."""
    return [
        Tool(
            name="search_library",
            description=(
                "Search your Plex library for movies or TV shows with flexible filtering. "
                "Supports natural language queries like 'sci-fi movies under 2 hours' or "
                "'unwatched comedies with high ratings'."
            ),
            inputSchema=SearchLibraryArgs.model_json_schema(),
        ),
        Tool(
            name="get_media_details",
            description=(
                "Get detailed information about a specific movie or TV show, including cast, "
                "crew, plot, ratings, and optionally enriched metadata from TMDB (trailers, "
                "similar content, keywords)."
            ),
            inputSchema=GetMediaDetailsArgs.model_json_schema(),
        ),
        Tool(
            name="get_recommendations",
            description=(
                "Get personalized recommendations based on your watch history or a specific "
                "movie/show. Suggests content you might enjoy based on genres, ratings, and "
                "viewing patterns."
            ),
            inputSchema=GetRecommendationsArgs.model_json_schema(),
        ),
        Tool(
            name="get_watch_history",
            description=(
                "Retrieve your recent watch history to understand what you've been watching. "
                "Useful for avoiding repeats or finding similar content."
            ),
            inputSchema=GetWatchHistoryArgs.model_json_schema(),
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    """Handle tool calls."""
    if not plex_client:
        return [
            TextContent(
                type="text",
                text="Error: Plex client not initialized. Please check PLEX_URL and PLEX_TOKEN environment variables.",
            )
        ]

    try:
        if name == "search_library":
            args = SearchLibraryArgs(**arguments)
            return await handle_search_library(args)

        elif name == "get_media_details":
            args = GetMediaDetailsArgs(**arguments)
            return await handle_get_media_details(args)

        elif name == "get_recommendations":
            args = GetRecommendationsArgs(**arguments)
            return await handle_get_recommendations(args)

        elif name == "get_watch_history":
            args = GetWatchHistoryArgs(**arguments)
            return await handle_get_watch_history(args)

        else:
            return [TextContent(type="text", text=f"Unknown tool: {name}")]

    except Exception as e:
        return [TextContent(type="text", text=f"Error executing {name}: {str(e)}")]


async def handle_search_library(args: SearchLibraryArgs) -> list[TextContent]:
    """Handle search_library tool call."""
    if args.media_type == "movie":
        results = plex_client.search_movies(
            query=args.query,
            genre=args.genre,
            max_runtime=args.max_runtime,
            min_rating=args.min_rating,
            unwatched_only=args.unwatched_only,
            limit=args.limit,
        )
    elif args.media_type == "show":
        results = plex_client.search_shows(
            query=args.query,
            genre=args.genre,
            min_rating=args.min_rating,
            unwatched_only=args.unwatched_only,
            limit=args.limit,
        )
    else:
        return [TextContent(type="text", text="Invalid media_type. Use 'movie' or 'show'.")]

    if not results:
        return [
            TextContent(
                type="text",
                text=f"No {args.media_type}s found matching your criteria.",
            )
        ]

    # Format results
    output = f"Found {len(results)} {args.media_type}(s):\n\n"
    for item in results:
        output += f"**{item['title']}** ({item.get('year', 'N/A')})\n"
        if args.media_type == "movie" and item.get("duration_minutes"):
            output += f"  Runtime: {item['duration_minutes']} min\n"
        if item.get("rating"):
            output += f"  Rating: {item['rating']:.1f}/10\n"
        if item.get("genres"):
            output += f"  Genres: {', '.join(item['genres'])}\n"
        output += f"  Watched: {'Yes' if item.get('is_watched') else 'No'}\n"
        if item.get("summary"):
            summary = item["summary"][:150]
            if len(item["summary"]) > 150:
                summary += "..."
            output += f"  Summary: {summary}\n"
        output += "\n"

    return [TextContent(type="text", text=output)]


async def handle_get_media_details(args: GetMediaDetailsArgs) -> list[TextContent]:
    """Handle get_media_details tool call."""
    # Get details from Plex
    if args.media_type == "movie":
        details = plex_client.get_movie_details(args.title)
    elif args.media_type == "show":
        details = plex_client.get_show_details(args.title)
    else:
        return [TextContent(type="text", text="Invalid media_type. Use 'movie' or 'show'.")]

    if not details:
        return [TextContent(type="text", text=f"{args.media_type.title()} '{args.title}' not found in your library.")]

    # Enrich with TMDB if requested and available
    tmdb_data = None
    if args.enrich_with_tmdb and tmdb_client:
        if args.media_type == "movie":
            tmdb_data = tmdb_client.enrich_movie(details["title"], details.get("year"))
        else:
            tmdb_data = tmdb_client.enrich_show(details["title"], details.get("year"))

    # Format output
    output = f"# {details['title']}"
    if details.get("year"):
        output += f" ({details['year']})"
    output += "\n\n"

    # Basic info
    if details.get("rating"):
        output += f"**Rating:** {details['rating']:.1f}/10"
        if tmdb_data and tmdb_data.get("vote_count"):
            output += f" ({tmdb_data['vote_count']} votes on TMDB)"
        output += "\n"

    if details.get("content_rating"):
        output += f"**Content Rating:** {details['content_rating']}\n"

    if details.get("genres"):
        output += f"**Genres:** {', '.join(details['genres'])}\n"

    if args.media_type == "movie" and details.get("duration_minutes"):
        output += f"**Runtime:** {details['duration_minutes']} minutes\n"

    if args.media_type == "show":
        if details.get("seasons"):
            output += f"**Seasons:** {details['seasons']}\n"
        if details.get("total_episodes"):
            output += f"**Episodes:** {details['total_episodes']}"
            if details.get("viewed_episodes"):
                output += f" ({details['viewed_episodes']} watched)"
            output += "\n"

    output += f"**Watched:** {'Yes' if details.get('is_watched') else 'No'}\n"

    # Plot/Summary
    summary = tmdb_data.get("overview") if tmdb_data else details.get("summary")
    if summary:
        output += f"\n**Summary:**\n{summary}\n"

    # Cast and crew
    if details.get("actors"):
        output += f"\n**Cast:** {', '.join(details['actors'])}\n"

    if details.get("directors"):
        output += f"**Directors:** {', '.join(details['directors'])}\n"

    # TMDB enriched data
    if tmdb_data:
        if tmdb_data.get("tagline"):
            output += f"\n**Tagline:** {tmdb_data['tagline']}\n"

        if tmdb_data.get("trailer_url"):
            output += f"\n**Trailer:** {tmdb_data['trailer_url']}\n"

        if tmdb_data.get("keywords"):
            output += f"\n**Keywords:** {', '.join(tmdb_data['keywords'])}\n"

        similar_key = "similar_movies" if args.media_type == "movie" else "similar_shows"
        if tmdb_data.get(similar_key):
            output += f"\n**Similar {args.media_type}s:** {', '.join(tmdb_data[similar_key])}\n"

        if tmdb_data.get("imdb_id"):
            output += f"\n**IMDB:** https://www.imdb.com/title/{tmdb_data['imdb_id']}\n"

    return [TextContent(type="text", text=output)]


async def handle_get_recommendations(args: GetRecommendationsArgs) -> list[TextContent]:
    """Handle get_recommendations tool call."""
    recommendations = []

    # Get recommendations based on specific title
    if args.based_on:
        if tmdb_client:
            if args.media_type == "movie":
                tmdb_recs = tmdb_client.get_recommendations_for_movie(args.based_on, limit=args.limit)
            else:
                tmdb_recs = tmdb_client.get_recommendations_for_show(args.based_on, limit=args.limit)

            # Check which recommendations are in the user's library
            for title in tmdb_recs:
                if args.media_type == "movie":
                    in_library = plex_client.search_movies(query=title, limit=1)
                else:
                    in_library = plex_client.search_shows(query=title, limit=1)

                recommendations.append(
                    {
                        "title": title,
                        "in_library": bool(in_library),
                        "source": "tmdb_similar",
                    }
                )
        else:
            return [
                TextContent(
                    type="text",
                    text="TMDB client not configured. Cannot generate recommendations based on specific titles.",
                )
            ]

    # Get recommendations from watch history
    elif args.use_watch_history:
        history = plex_client.get_watch_history(limit=10)

        # Get genres from recently watched items
        genre_count: dict[str, int] = {}
        for item in history:
            if args.media_type == "movie":
                details = plex_client.get_movie_details(item["title"])
            else:
                details = plex_client.get_show_details(item["title"])

            if details and details.get("genres"):
                for genre in details["genres"]:
                    genre_count[genre] = genre_count.get(genre, 0) + 1

        # Find most common genre
        if genre_count:
            top_genre = max(genre_count, key=genre_count.get)

            # Search for unwatched content in top genre
            if args.media_type == "movie":
                results = plex_client.search_movies(
                    genre=top_genre,
                    unwatched_only=True,
                    min_rating=7.0,
                    limit=args.limit,
                )
            else:
                results = plex_client.search_shows(
                    genre=top_genre,
                    unwatched_only=True,
                    min_rating=7.0,
                    limit=args.limit,
                )

            recommendations = [
                {
                    "title": r["title"],
                    "year": r.get("year"),
                    "rating": r.get("rating"),
                    "in_library": True,
                    "source": f"watch_history ({top_genre})",
                }
                for r in results
            ]

    if not recommendations:
        return [
            TextContent(
                type="text",
                text=f"No recommendations found. Try searching by genre or getting recommendations based on a specific {args.media_type}.",
            )
        ]

    # Format output
    output = f"# Recommended {args.media_type.title()}s\n\n"

    for rec in recommendations:
        output += f"**{rec['title']}**"
        if rec.get("year"):
            output += f" ({rec['year']})"

        in_lib = " ✓ In your library" if rec.get("in_library") else " (Not in library)"
        output += in_lib

        if rec.get("rating"):
            output += f" - Rating: {rec['rating']:.1f}/10"

        output += f"\n  Source: {rec.get('source', 'unknown')}\n\n"

    return [TextContent(type="text", text=output)]


async def handle_get_watch_history(args: GetWatchHistoryArgs) -> list[TextContent]:
    """Handle get_watch_history tool call."""
    history = plex_client.get_watch_history(limit=args.limit)

    if not history:
        return [TextContent(type="text", text="No watch history found.")]

    # Format output
    output = "# Recent Watch History\n\n"

    for item in history:
        output += f"**{item['title']}** ({item.get('year', 'N/A')})\n"
        output += f"  Type: {item['type'].title()}\n"
        output += f"  Watched: {item['watched_at']}\n"
        if item.get("rating"):
            output += f"  Rating: {item['rating']:.1f}/10\n"
        output += "\n"

    return [TextContent(type="text", text=output)]


async def main():
    """Run the MCP server."""
    print("Starting MediaMate MCP Server...")
    initialize_clients()

    async with stdio_server() as (read_stream, write_stream):
        print("Server running on stdio")
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options(),
        )


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())

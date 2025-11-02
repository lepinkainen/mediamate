# MediaMate 🎬

A Model Context Protocol (MCP) server that enables conversational, preference-based media discovery from your Plex library.

Unlike existing Plex MCP servers that just expose APIs, MediaMate acts as an intelligent recommendation engine powered by LLM conversations. Describe what you want to watch naturally, and let the AI help you find the perfect movie or show from your personal library.

## ✨ Features

- **Conversational Search** - Natural language queries like "something sci-fi but not too intense, around 90 minutes"
- **Smart Filtering** - Filter by genre, runtime, rating, watch status, and more
- **Rich Metadata** - Enriched with TMDB data including trailers, similar content, and keywords
- **Watch History** - Track what you've watched recently to avoid repeats
- **Intelligent Recommendations** - Based on your viewing patterns and preferences
- **Seamless Integration** - Works with any MCP-compatible LLM client (Claude Desktop, etc.)

## 🚀 Quick Start

### Prerequisites

- Python 3.10 or higher
- [uv](https://github.com/astral-sh/uv) package manager
- A Plex Media Server with content
- (Optional) TMDB API key for enriched metadata

### Installation

1. **Clone the repository:**

```bash
git clone https://github.com/yourusername/mediamate.git
cd mediamate
```

2. **Install dependencies with uv:**

```bash
uv pip install -e .
```

3. **Configure environment variables:**

```bash
cp .env.example .env
```

Edit `.env` and add your credentials:

```env
PLEX_URL=http://your-plex-server:32400
PLEX_TOKEN=your_plex_token_here
TMDB_API_KEY=your_tmdb_api_key_here  # Optional but recommended
```

**Finding your Plex token:** Follow [this guide](https://support.plex.tv/articles/204059436-finding-an-authentication-token-x-plex-token/)

**Getting a TMDB API key:** Sign up at [TMDB](https://www.themoviedb.org/settings/api)

### Running the Server

```bash
python -m mediamate.server
```

The server runs on stdio and communicates via the MCP protocol.

## 🔧 Configuration with Claude Desktop

Add MediaMate to your Claude Desktop configuration:

**macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`

**Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "mediamate": {
      "command": "uv",
      "args": [
        "run",
        "--directory",
        "/absolute/path/to/mediamate",
        "python",
        "-m",
        "mediamate.server"
      ],
      "env": {
        "PLEX_URL": "http://your-plex-server:32400",
        "PLEX_TOKEN": "your_plex_token_here",
        "TMDB_API_KEY": "your_tmdb_api_key_here"
      }
    }
  }
}
```

Restart Claude Desktop after updating the configuration.

## 🛠️ Available Tools

### `search_library`

Search your Plex library with flexible filtering.

**Parameters:**
- `query` (optional): Search query for title
- `media_type`: "movie" or "show" (default: "movie")
- `genre` (optional): Filter by genre
- `max_runtime` (optional): Maximum runtime in minutes (movies only)
- `min_rating` (optional): Minimum rating (0-10)
- `unwatched_only`: Only show unwatched content (default: false)
- `limit`: Maximum results (default: 20)

**Example queries:**
- "Find sci-fi movies under 2 hours that I haven't watched"
- "Show me highly-rated comedies"
- "Search for action movies with a rating above 7"

### `get_media_details`

Get comprehensive information about a specific movie or show.

**Parameters:**
- `title`: Movie or show title
- `media_type`: "movie" or "show" (default: "movie")
- `enrich_with_tmdb`: Fetch additional TMDB data (default: true)

**Returns:**
- Plot summary, cast, crew, ratings
- Trailers, similar content, keywords (if TMDB enabled)
- Watch status and metadata

**Example queries:**
- "Tell me about Inception"
- "Get details for Breaking Bad"

### `get_recommendations`

Get personalized recommendations.

**Parameters:**
- `based_on` (optional): Title to base recommendations on
- `media_type`: "movie" or "show" (default: "movie")
- `use_watch_history`: Use viewing patterns (default: true)
- `limit`: Maximum recommendations (default: 10)

**Example queries:**
- "Recommend movies similar to The Matrix"
- "What should I watch based on my history?"

### `get_watch_history`

Retrieve recent viewing history.

**Parameters:**
- `limit`: Maximum items to return (default: 20)

**Example queries:**
- "What have I watched recently?"
- "Show my watch history"

## 💬 Example Conversations

### Finding Something to Watch

**You:** *I want something funny but not a rom-com, under 2 hours*

**Claude:** Let me search for comedies under 2 hours that aren't romantic comedies...

*(Uses `search_library` with genre filtering and runtime constraints)*

**Claude:** I found several great options! Here are some highly-rated comedies:
- **The Grand Budapest Hotel** (2014) - 99 min, 8.1/10
- **Superbad** (2007) - 113 min, 7.6/10
- ...

---

### Getting Recommendations

**You:** *I just finished watching Blade Runner 2049, what else might I like?*

**Claude:** Let me find recommendations based on Blade Runner 2049...

*(Uses `get_recommendations` with TMDB similar movies and checks your library)*

**Claude:** Based on Blade Runner 2049, here are some similar sci-fi films in your library:
- **Arrival** ✓ In your library
- **Ex Machina** ✓ In your library
- ...

---

### Detailed Information

**You:** *Tell me about Dune and whether I've watched it*

**Claude:** Let me get the details for Dune...

*(Uses `get_media_details` with TMDB enrichment)*

**Claude:**
# Dune (2021)

**Rating:** 8.0/10 (520,000 votes on TMDB)
**Runtime:** 155 minutes
**Genres:** Science Fiction, Adventure

**Summary:** Paul Atreides, a brilliant young man, must travel to the most dangerous planet...

**Watched:** No

**Trailer:** [YouTube link]

**Similar movies:** Blade Runner 2049, Arrival, Interstellar...

---

## 🗂️ Project Structure

```
mediamate/
├── pyproject.toml          # uv dependency management
├── src/
│   └── mediamate/
│       ├── __init__.py
│       ├── server.py       # Main MCP server
│       ├── plex_client.py  # Plex API wrapper
│       ├── tmdb_client.py  # TMDB API wrapper
│       └── tools/          # MCP tool definitions
│           └── __init__.py
├── .env.example            # Configuration template
├── .gitignore
├── LICENSE
└── README.md
```

## 🛣️ Roadmap

### Phase 1 (Current - MVP)
- ✅ Plex integration
- ✅ Basic search and filtering
- ✅ TMDB metadata enrichment
- ✅ Simple recommendations

### Phase 2 (Planned)
- [ ] Jellyfin support
- [ ] DoesTheDogDie.com integration for content warnings
- [ ] Advanced mood-based filtering
- [ ] Multi-library deduplication
- [ ] Enhanced recommendation algorithms
- [ ] Watch time suggestions (e.g., "short shows for bedtime")

## 🤝 Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.

### Development Setup

```bash
# Clone the repo
git clone https://github.com/yourusername/mediamate.git
cd mediamate

# Install with dev dependencies
uv pip install -e ".[dev]"

# Run tests
pytest

# Format code
ruff format .
```

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Built with [FastMCP](https://github.com/jlowin/fastmcp)
- Plex integration via [python-plexapi](https://github.com/pkkid/python-plexapi)
- TMDB data from [The Movie Database](https://www.themoviedb.org/)
- Inspired by the Model Context Protocol by Anthropic

## ⚠️ Disclaimer

MediaMate is not affiliated with Plex Inc. or TMDB. You must have legal access to the media in your Plex library.

---

**Happy watching! 🍿**

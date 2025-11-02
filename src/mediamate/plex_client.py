"""Plex API client wrapper for MediaMate."""

from datetime import datetime
from typing import Any, Optional

from plexapi.server import PlexServer
from plexapi.video import Movie, Show


class PlexClient:
    """Client for interacting with Plex Media Server."""

    def __init__(self, base_url: str, token: str):
        """
        Initialize Plex client.

        Args:
            base_url: Plex server URL (e.g., "http://localhost:32400")
            token: Plex authentication token
        """
        self.plex = PlexServer(base_url, token)

    def search_movies(
        self,
        query: Optional[str] = None,
        genre: Optional[str] = None,
        max_runtime: Optional[int] = None,
        min_rating: Optional[float] = None,
        unwatched_only: bool = False,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """
        Search for movies in Plex library.

        Args:
            query: Search query string
            genre: Filter by genre
            max_runtime: Maximum runtime in minutes
            min_rating: Minimum rating (0-10)
            unwatched_only: Only return unwatched movies
            limit: Maximum number of results

        Returns:
            List of movie dictionaries with metadata
        """
        try:
            movies_section = self._get_movie_section()
            if not movies_section:
                return []

            # Start with all movies or search results
            if query:
                movies = movies_section.search(title=query, libtype="movie")
            else:
                movies = movies_section.all()

            # Apply filters
            filtered_movies = []
            for movie in movies:
                # Skip watched movies if requested
                if unwatched_only and movie.isWatched:
                    continue

                # Filter by genre
                if genre and not any(
                    genre.lower() in g.tag.lower() for g in movie.genres
                ):
                    continue

                # Filter by runtime
                if max_runtime and movie.duration:
                    runtime_minutes = movie.duration / 60000  # Convert ms to minutes
                    if runtime_minutes > max_runtime:
                        continue

                # Filter by rating
                if min_rating and movie.rating:
                    if movie.rating < min_rating:
                        continue

                filtered_movies.append(self._movie_to_dict(movie))

                if len(filtered_movies) >= limit:
                    break

            return filtered_movies

        except Exception as e:
            raise RuntimeError(f"Failed to search Plex movies: {e}")

    def search_shows(
        self,
        query: Optional[str] = None,
        genre: Optional[str] = None,
        min_rating: Optional[float] = None,
        unwatched_only: bool = False,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """
        Search for TV shows in Plex library.

        Args:
            query: Search query string
            genre: Filter by genre
            min_rating: Minimum rating (0-10)
            unwatched_only: Only return shows with unwatched episodes
            limit: Maximum number of results

        Returns:
            List of show dictionaries with metadata
        """
        try:
            shows_section = self._get_show_section()
            if not shows_section:
                return []

            # Start with all shows or search results
            if query:
                shows = shows_section.search(title=query, libtype="show")
            else:
                shows = shows_section.all()

            # Apply filters
            filtered_shows = []
            for show in shows:
                # Skip fully watched shows if requested
                if unwatched_only and show.isWatched:
                    continue

                # Filter by genre
                if genre and not any(
                    genre.lower() in g.tag.lower() for g in show.genres
                ):
                    continue

                # Filter by rating
                if min_rating and show.rating:
                    if show.rating < min_rating:
                        continue

                filtered_shows.append(self._show_to_dict(show))

                if len(filtered_shows) >= limit:
                    break

            return filtered_shows

        except Exception as e:
            raise RuntimeError(f"Failed to search Plex shows: {e}")

    def get_movie_details(self, title: str) -> Optional[dict[str, Any]]:
        """
        Get detailed information about a specific movie.

        Args:
            title: Movie title

        Returns:
            Movie details dictionary or None if not found
        """
        try:
            movies_section = self._get_movie_section()
            if not movies_section:
                return None

            results = movies_section.search(title=title, libtype="movie")
            if not results:
                return None

            # Return the first match with full details
            movie = results[0]
            return self._movie_to_dict(movie, include_full_details=True)

        except Exception as e:
            raise RuntimeError(f"Failed to get movie details: {e}")

    def get_show_details(self, title: str) -> Optional[dict[str, Any]]:
        """
        Get detailed information about a specific TV show.

        Args:
            title: Show title

        Returns:
            Show details dictionary or None if not found
        """
        try:
            shows_section = self._get_show_section()
            if not shows_section:
                return None

            results = shows_section.search(title=title, libtype="show")
            if not results:
                return None

            # Return the first match with full details
            show = results[0]
            return self._show_to_dict(show, include_full_details=True)

        except Exception as e:
            raise RuntimeError(f"Failed to get show details: {e}")

    def get_watch_history(self, limit: int = 20) -> list[dict[str, Any]]:
        """
        Get recently watched media.

        Args:
            limit: Maximum number of items to return

        Returns:
            List of recently watched items
        """
        try:
            history = []

            # Get watched movies
            movies_section = self._get_movie_section()
            if movies_section:
                watched_movies = movies_section.search(
                    filters={"unwatched": False}, sort="lastViewedAt:desc"
                )
                for movie in watched_movies[:limit]:
                    if movie.lastViewedAt:
                        history.append(
                            {
                                "title": movie.title,
                                "type": "movie",
                                "watched_at": movie.lastViewedAt.isoformat(),
                                "rating": movie.rating,
                                "year": movie.year,
                            }
                        )

            # Get watched shows
            shows_section = self._get_show_section()
            if shows_section:
                watched_shows = shows_section.search(
                    filters={"unwatched": False}, sort="lastViewedAt:desc"
                )
                for show in watched_shows[:limit]:
                    if show.lastViewedAt:
                        history.append(
                            {
                                "title": show.title,
                                "type": "show",
                                "watched_at": show.lastViewedAt.isoformat(),
                                "rating": show.rating,
                                "year": show.year,
                            }
                        )

            # Sort by watched date and limit
            history.sort(key=lambda x: x["watched_at"], reverse=True)
            return history[:limit]

        except Exception as e:
            raise RuntimeError(f"Failed to get watch history: {e}")

    def get_all_genres(self) -> list[str]:
        """
        Get all available genres from the library.

        Returns:
            List of genre names
        """
        genres = set()

        try:
            movies_section = self._get_movie_section()
            if movies_section:
                for genre in movies_section.search(libtype="genre"):
                    genres.add(genre.tag)

            shows_section = self._get_show_section()
            if shows_section:
                for genre in shows_section.search(libtype="genre"):
                    genres.add(genre.tag)

        except Exception:
            pass

        return sorted(list(genres))

    def _get_movie_section(self):
        """Get the movies library section."""
        try:
            return self.plex.library.section("Movies")
        except Exception:
            # Try to find any movie section
            for section in self.plex.library.sections():
                if section.type == "movie":
                    return section
            return None

    def _get_show_section(self):
        """Get the TV shows library section."""
        try:
            return self.plex.library.section("TV Shows")
        except Exception:
            # Try to find any show section
            for section in self.plex.library.sections():
                if section.type == "show":
                    return section
            return None

    def _movie_to_dict(
        self, movie: Movie, include_full_details: bool = False
    ) -> dict[str, Any]:
        """Convert Plex Movie object to dictionary."""
        data = {
            "title": movie.title,
            "year": movie.year,
            "rating": movie.rating,
            "summary": movie.summary,
            "duration_minutes": (
                round(movie.duration / 60000) if movie.duration else None
            ),
            "genres": [g.tag for g in movie.genres],
            "content_rating": movie.contentRating,
            "studio": movie.studio,
            "is_watched": movie.isWatched,
            "guid": movie.guid,
        }

        if include_full_details:
            data.update(
                {
                    "directors": [d.tag for d in movie.directors],
                    "writers": [w.tag for w in movie.writers],
                    "actors": [a.tag for a in movie.roles[:5]],  # Top 5 actors
                    "tagline": movie.tagline,
                    "originally_available_at": (
                        movie.originallyAvailableAt.isoformat()
                        if movie.originallyAvailableAt
                        else None
                    ),
                    "added_at": movie.addedAt.isoformat() if movie.addedAt else None,
                    "view_count": movie.viewCount,
                }
            )

        return data

    def _show_to_dict(
        self, show: Show, include_full_details: bool = False
    ) -> dict[str, Any]:
        """Convert Plex Show object to dictionary."""
        data = {
            "title": show.title,
            "year": show.year,
            "rating": show.rating,
            "summary": show.summary,
            "genres": [g.tag for g in show.genres],
            "content_rating": show.contentRating,
            "studio": show.studio,
            "is_watched": show.isWatched,
            "guid": show.guid,
            "seasons": show.childCount,
        }

        if include_full_details:
            data.update(
                {
                    "actors": [a.tag for a in show.roles[:5]],  # Top 5 actors
                    "originally_available_at": (
                        show.originallyAvailableAt.isoformat()
                        if show.originallyAvailableAt
                        else None
                    ),
                    "added_at": show.addedAt.isoformat() if show.addedAt else None,
                    "total_episodes": show.leafCount,
                    "viewed_episodes": show.viewedLeafCount,
                }
            )

        return data

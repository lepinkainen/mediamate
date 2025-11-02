"""TMDB API client wrapper for MediaMate."""

from typing import Any, Optional

from tmdbv3api import Movie as TMDBMovie
from tmdbv3api import TMDb
from tmdbv3api import TV as TMDBTV


class TMDBClient:
    """Client for interacting with The Movie Database (TMDB) API."""

    def __init__(self, api_key: str):
        """
        Initialize TMDB client.

        Args:
            api_key: TMDB API key
        """
        self.tmdb = TMDb()
        self.tmdb.api_key = api_key
        self.tmdb.language = "en"
        self.movie = TMDBMovie()
        self.tv = TMDBTV()

    def enrich_movie(self, title: str, year: Optional[int] = None) -> Optional[dict[str, Any]]:
        """
        Get enriched metadata for a movie from TMDB.

        Args:
            title: Movie title
            year: Release year (optional, helps with accuracy)

        Returns:
            Dictionary with enriched metadata or None if not found
        """
        try:
            # Search for the movie
            search_results = self.movie.search(title)

            if not search_results:
                return None

            # Find best match (by year if provided)
            best_match = None
            if year:
                for result in search_results:
                    if result.release_date and str(year) in result.release_date:
                        best_match = result
                        break

            if not best_match and search_results:
                best_match = search_results[0]

            if not best_match:
                return None

            # Get detailed information
            details = self.movie.details(best_match.id)

            # Get videos (trailers, etc.)
            videos = self.movie.videos(best_match.id)
            trailer_url = None
            if videos and videos.get("results"):
                # Find YouTube trailer
                for video in videos["results"]:
                    if video["type"] == "Trailer" and video["site"] == "YouTube":
                        trailer_url = f"https://www.youtube.com/watch?v={video['key']}"
                        break

            # Get similar movies
            similar = self.movie.similar(best_match.id)
            similar_titles = [m.title for m in similar[:5]] if similar else []

            return {
                "tmdb_id": details.id,
                "imdb_id": details.imdb_id,
                "overview": details.overview,
                "tagline": details.tagline,
                "popularity": details.popularity,
                "vote_average": details.vote_average,
                "vote_count": details.vote_count,
                "backdrop_path": (
                    f"https://image.tmdb.org/t/p/original{details.backdrop_path}"
                    if details.backdrop_path
                    else None
                ),
                "poster_path": (
                    f"https://image.tmdb.org/t/p/w500{details.poster_path}"
                    if details.poster_path
                    else None
                ),
                "trailer_url": trailer_url,
                "similar_movies": similar_titles,
                "keywords": [kw["name"] for kw in details.keywords.get("keywords", [])[:10]],
            }

        except Exception as e:
            # Return None if enrichment fails - don't break the main flow
            print(f"TMDB enrichment failed for {title}: {e}")
            return None

    def enrich_show(self, title: str, year: Optional[int] = None) -> Optional[dict[str, Any]]:
        """
        Get enriched metadata for a TV show from TMDB.

        Args:
            title: Show title
            year: First air year (optional, helps with accuracy)

        Returns:
            Dictionary with enriched metadata or None if not found
        """
        try:
            # Search for the show
            search_results = self.tv.search(title)

            if not search_results:
                return None

            # Find best match (by year if provided)
            best_match = None
            if year:
                for result in search_results:
                    if result.first_air_date and str(year) in result.first_air_date:
                        best_match = result
                        break

            if not best_match and search_results:
                best_match = search_results[0]

            if not best_match:
                return None

            # Get detailed information
            details = self.tv.details(best_match.id)

            # Get videos (trailers, etc.)
            videos = self.tv.videos(best_match.id)
            trailer_url = None
            if videos and videos.get("results"):
                # Find YouTube trailer
                for video in videos["results"]:
                    if video["type"] == "Trailer" and video["site"] == "YouTube":
                        trailer_url = f"https://www.youtube.com/watch?v={video['key']}"
                        break

            # Get similar shows
            similar = self.tv.similar(best_match.id)
            similar_titles = [s.name for s in similar[:5]] if similar else []

            return {
                "tmdb_id": details.id,
                "overview": details.overview,
                "popularity": details.popularity,
                "vote_average": details.vote_average,
                "vote_count": details.vote_count,
                "backdrop_path": (
                    f"https://image.tmdb.org/t/p/original{details.backdrop_path}"
                    if details.backdrop_path
                    else None
                ),
                "poster_path": (
                    f"https://image.tmdb.org/t/p/w500{details.poster_path}"
                    if details.poster_path
                    else None
                ),
                "trailer_url": trailer_url,
                "similar_shows": similar_titles,
                "keywords": [kw["name"] for kw in details.keywords.get("results", [])[:10]],
                "status": details.status,
                "number_of_seasons": details.number_of_seasons,
                "number_of_episodes": details.number_of_episodes,
            }

        except Exception as e:
            # Return None if enrichment fails - don't break the main flow
            print(f"TMDB enrichment failed for {title}: {e}")
            return None

    def get_trending_movies(self, time_window: str = "week", limit: int = 10) -> list[dict[str, Any]]:
        """
        Get trending movies from TMDB.

        Args:
            time_window: "day" or "week"
            limit: Maximum number of results

        Returns:
            List of trending movie dictionaries
        """
        try:
            trending = self.movie.popular()[:limit]
            return [
                {
                    "title": m.title,
                    "year": m.release_date[:4] if m.release_date else None,
                    "overview": m.overview,
                    "rating": m.vote_average,
                }
                for m in trending
            ]
        except Exception as e:
            print(f"Failed to get trending movies: {e}")
            return []

    def discover_movies_by_genre(self, genre_id: int, limit: int = 10) -> list[dict[str, Any]]:
        """
        Discover movies by genre.

        Args:
            genre_id: TMDB genre ID
            limit: Maximum number of results

        Returns:
            List of movie dictionaries
        """
        try:
            results = self.movie.discover(with_genres=genre_id)[:limit]
            return [
                {
                    "title": m.title,
                    "year": m.release_date[:4] if m.release_date else None,
                    "overview": m.overview,
                    "rating": m.vote_average,
                }
                for m in results
            ]
        except Exception as e:
            print(f"Failed to discover movies by genre: {e}")
            return []

    def get_recommendations_for_movie(self, movie_title: str, limit: int = 5) -> list[str]:
        """
        Get movie recommendations based on a specific movie.

        Args:
            movie_title: Title of the movie to base recommendations on
            limit: Maximum number of recommendations

        Returns:
            List of recommended movie titles
        """
        try:
            # Search for the movie
            search_results = self.movie.search(movie_title)
            if not search_results:
                return []

            movie_id = search_results[0].id

            # Get recommendations
            recommendations = self.movie.recommendations(movie_id)
            return [m.title for m in recommendations[:limit]]

        except Exception as e:
            print(f"Failed to get recommendations for {movie_title}: {e}")
            return []

    def get_recommendations_for_show(self, show_title: str, limit: int = 5) -> list[str]:
        """
        Get TV show recommendations based on a specific show.

        Args:
            show_title: Title of the show to base recommendations on
            limit: Maximum number of recommendations

        Returns:
            List of recommended show titles
        """
        try:
            # Search for the show
            search_results = self.tv.search(show_title)
            if not search_results:
                return []

            show_id = search_results[0].id

            # Get recommendations
            recommendations = self.tv.recommendations(show_id)
            return [s.name for s in recommendations[:limit]]

        except Exception as e:
            print(f"Failed to get recommendations for {show_title}: {e}")
            return []

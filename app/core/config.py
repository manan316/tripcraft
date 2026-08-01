"""
Application configuration loaded from environment variables.
All rate-limit params, cache TTLs, and external API URLs are centralized here.
"""

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """
    TripCraft configuration.
    All values are read from environment variables or a .env file.
    """

    # --- Database ---
    database_url: str = Field(
        default="sqlite+aiosqlite:///./tripcraft.db",
        description="Async SQLAlchemy database URL",
    )

    # --- Cache ---
    cache_ttl_seconds: int = Field(
        default=604800,  # 7 days
        description="Default TTL for cached API responses",
    )

    # --- CORS ---
    cors_origin: str = Field(
        default="http://localhost:5173",
        description="Allowed CORS origin (frontend URL)",
    )

    # --- User-Agent (REQUIRED by Nominatim/Overpass/OSRM usage policies) ---
    app_name: str = Field(
        default="TripCraft",
        description="Application name for User-Agent header",
    )
    contact_email: str = Field(
        default="tripcraft@example.com",
        description="Contact email included in User-Agent header per API usage policies",
    )

    @property
    def user_agent(self) -> str:
        return f"{self.app_name}/1.0 ({self.contact_email})"

    # --- External API URLs ---
    nominatim_url: str = Field(
        default="https://nominatim.openstreetmap.org",
        description="Nominatim geocoding API base URL",
    )
    overpass_url: str = Field(
        default="https://overpass-api.de/api/interpreter",
        description="Primary Overpass API endpoint",
    )
    overpass_fallback_url: str = Field(
        default="https://overpass.kumi.systems/api/interpreter",
        description="Fallback Overpass mirror URL (used if primary fails)",
    )
    osrm_url: str = Field(
        default="https://router.project-osrm.org",
        description="OSRM routing API base URL (public demo server)",
    )
    wikipedia_api_url: str = Field(
        default="https://en.wikipedia.org/api/rest_v1",
        description="Wikipedia REST API base URL",
    )

    # --- Rate Limiting (tokens per second, bucket size) ---
    # Nominatim: strictly 1 req/sec globally (per their usage policy)
    nominatim_rate_limit: float = Field(
        default=1.0,
        description="Nominatim max requests per second (global, not per-user)",
    )
    nominatim_bucket_size: int = Field(
        default=1,
        description="Nominatim token bucket capacity",
    )
    # Overpass: more lenient but still respect public server
    overpass_rate_limit: float = Field(
        default=2.0,
        description="Overpass max requests per second",
    )
    overpass_bucket_size: int = Field(
        default=2,
        description="Overpass token bucket capacity",
    )
    # OSRM: public demo, be respectful
    osrm_rate_limit: float = Field(
        default=5.0,
        description="OSRM max requests per second",
    )
    osrm_bucket_size: int = Field(
        default=5,
        description="OSRM token bucket capacity",
    )
    # Wikipedia: generous but still rate-limit
    wikipedia_rate_limit: float = Field(
        default=10.0,
        description="Wikipedia API max requests per second",
    )
    wikipedia_bucket_size: int = Field(
        default=10,
        description="Wikipedia token bucket capacity",
    )

    # --- Overpass query ---
    max_bbox_radius_km: float = Field(
        default=15.0,
        description="Maximum bounding box radius in km for Overpass queries",
    )

    # --- Retry ---
    max_retries: int = Field(
        default=3,
        description="Max retry attempts for external API calls",
    )

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
    }


# Singleton instance
settings = Settings()

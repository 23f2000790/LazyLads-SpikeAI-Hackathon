"""
Configuration settings for Spike AI Backend.
"""
import os
from pathlib import Path
from pydantic_settings import BaseSettings
from functools import lru_cache

# Get the project root directory
PROJECT_ROOT = Path(__file__).parent.resolve()


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # LiteLLM Configuration
    litellm_api_key: str = "sk-ECbSHiLF6K48yd0BIKjUxg"
    litellm_base_url: str = "http://3.110.18.218"
    litellm_model: str = "gemini-2.5-flash"
    
    # Google Analytics Credentials
    google_application_credentials: str = "credentials.json"
    
    # SEO Data Source
    seo_spreadsheet_url: str = "https://docs.google.com/spreadsheets/d/1zzf4ax_H2WiTBVrJigGjF2Q3Yz-qy2qMCbAMKvl6VEE/export?format=csv&gid=1438203274"
    
    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8080
    
    # Retry Configuration
    max_retries: int = 5
    base_delay: float = 1.0
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    settings = Settings()
    
    # Set Google Application Credentials environment variable with absolute path
    creds_path = PROJECT_ROOT / settings.google_application_credentials
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(creds_path)
    
    return settings

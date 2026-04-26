from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import SecretStr

class Settings(BaseSettings):
    openai_api_key: Optional[SecretStr] = None
    openrouter_api_key: Optional[SecretStr] = None
    brave_search_api_key: Optional[SecretStr] = None
    
    orchestrator_model: str = "openai/gpt-4o"
    extractor_model: str = "openai/gpt-4o-mini"
    
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

settings = Settings()

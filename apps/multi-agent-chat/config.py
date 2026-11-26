"""Environment-based settings for the multi-agent chat app."""
import os
from dataclasses import dataclass
from dotenv import load_dotenv

@dataclass(frozen=True)
class Settings:
    ollama_base_url: str
    local_model: str
    heavy_model: str
    openrouter_api_key: str
    openrouter_base_url: str

def load_settings() -> Settings:
    load_dotenv()
    return Settings(
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        local_model=os.getenv("LOCAL_MODEL", "qwen3:8b"),
        heavy_model=os.getenv("HEAVY_MODEL", "nvidia/nemotron-3-ultra-550b-a55b:free"),
        openrouter_api_key=os.getenv("OPENROUTER_API_KEY", ""),
        openrouter_base_url=os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"),
    )

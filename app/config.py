from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql://tts:tts@localhost:5432/tts"
    redis_url: str = "redis://localhost:6379/0"
    audio_dir: str = "/data/audio"
    kokoro_repo_id: str = "hexgrad/Kokoro-82M-v1.1-zh"
    kokoro_lang_code: str = "z"
    max_text_chars: int = 20000
    default_voice: str = "zf_001"
    sample_rate: int = 24000


settings = Settings()

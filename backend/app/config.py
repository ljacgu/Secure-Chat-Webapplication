from functools import lru_cache
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, PydanticBaseSettingsSource, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        # .env file takes priority over system environment variables
        return init_settings, dotenv_settings, env_settings, file_secret_settings

    app_name: str = 'Secure AI Chat Backend'
    app_env: str = 'development'
    debug: bool = False
    host: str = '127.0.0.1'
    port: int = 8000

    database_url: str = 'sqlite+aiosqlite:///./secure_chat.db'
    cors_origins: List[str] | str = ['http://localhost:3000', 'http://127.0.0.1:3000']

    # OIDC / ZITADEL
    oidc_issuer: str = ''
    oidc_audience: str = ''
    oidc_jwks_url: str = ''
    oidc_algorithms: str = 'RS256'
    allow_dev_auth: bool = True
    dev_bearer_token: str = 'dev-token'

    # OpenAI / ChatGPT
    openai_api_key: str = ''
    openai_model: str = 'gpt-4o'
    openai_max_tokens: int = 1024

    # API protection
    rate_limit_window_seconds: int = 60
    rate_limit_chat_requests: int = 10
    max_message_length: int = 4000
    max_concurrent_streams_per_user: int = 2

    @field_validator('cors_origins', mode='before')
    @classmethod
    def split_cors_origins(cls, value):
        if isinstance(value, str):
            return [item.strip() for item in value.split(',') if item.strip()]
        return value

@lru_cache
def get_settings() -> Settings:
    return Settings()
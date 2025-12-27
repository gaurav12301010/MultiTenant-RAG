from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class BaseConfig(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


class GlobalConfig(BaseConfig):
    DATABASE_URL: Optional[str] = None
    DB_FORCE_ROLL_BACK: Optional[bool] = False
    LLM_MODEL: Optional[str] = None
    EMBEDDING_MODEL_PATH: Optional[str] = None
    SECRET_KEY : Optional[str] = None
    ALGORITHM : Optional[str] = None

config = GlobalConfig()

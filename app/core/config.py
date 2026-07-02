import os
from dotenv import load_dotenv

load_dotenv()


def _resolve_database_url() -> str | None:
    url = os.getenv("SQLALCHEMY_DATABASE_URI") or os.getenv("DATABASE_URL")
    if not url:
        return None
    if url.startswith("${") and "}" in url:
        ref = url[2:url.index("}")]
        return os.getenv(ref)
    return url


class Settings:
    PROJECT_NAME: str = "Sportify"
    API_V1_STR: str = "/api/v1"
    DATABASE_URL: str = _resolve_database_url()
    DB_ECHO: bool = os.getenv("DB_ECHO", "false").lower() in ("1", "true", "yes")


settings = Settings()

import os
from dataclasses import dataclass

MAX_MESSAGE_CHARS = 4000


@dataclass(frozen=True)
class Settings:
    colab_api_url: str
    colab_api_key: str
    access_password: str
    secret_key: str
    cookie_secure: bool


def get_settings() -> Settings:
    e = os.environ.get
    return Settings(
        colab_api_url=e("COLAB_API_URL", "").strip().rstrip("/"),
        colab_api_key=e("COLAB_API_KEY", ""),
        access_password=e("NEXUS_ACCESS_PASSWORD", ""),
        secret_key=e("SECRET_KEY", ""),
        cookie_secure=e("COOKIE_SECURE", "true").lower() != "false",
    )

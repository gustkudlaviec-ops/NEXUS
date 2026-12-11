from functools import lru_cache

from ..config import get_settings
from .base import Provider
from .colab import ColabProvider


@lru_cache
def get_provider() -> Provider:
    s = get_settings()
    return ColabProvider(s.colab_api_url, s.colab_api_key)

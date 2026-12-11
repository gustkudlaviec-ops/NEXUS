from abc import ABC, abstractmethod


class ProviderError(Exception):
    def __init__(self, message: str, status: int = 502, code: str = "error"):
        super().__init__(message)
        self.message, self.status, self.code = message, status, code


class Provider(ABC):
    """Contrato que todo provedor de IA deve cumprir. O frontend só conhece /api/*."""

    name: str

    @abstractmethod
    async def health(self) -> dict: ...

    @abstractmethod
    async def chat(self, message: str, session_id: str) -> str: ...

    @abstractmethod
    async def start(self) -> dict: ...

    @abstractmethod
    async def stop(self) -> dict: ...

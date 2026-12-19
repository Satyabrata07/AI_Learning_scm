
from abc import ABC, abstractmethod


class BaseAIProvider(ABC):
    """
    Common interface for all AI providers.

    Every provider (NVIDIA, OpenRouter, OpenAI, etc.)
    must implement the same method.
    """

    @abstractmethod
    def generate_response(self, messages: list) -> str:
        """
        Send conversation messages to the AI model
        and return its text response.
        """
        pass

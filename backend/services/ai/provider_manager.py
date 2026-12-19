
import os

from services.ai.providers.nvidia_provider import NVIDIAProvider
from services.ai.providers.openrouter_provider import OpenRouterProvider


class AIProviderManager:

    def __init__(self):
        self.providers = {
            "nvidia": NVIDIAProvider,
            "openrouter": OpenRouterProvider
        }

    def get_provider(self, provider_name=None):

        provider_name = (
            provider_name or os.getenv("AI_PROVIDER", "nvidia")
        ).lower()

        provider_class = self.providers.get(provider_name)

        if not provider_class:
            raise ValueError(
                f"Unsupported AI provider: {provider_name}"
            )

        return provider_class()


import os
from openai import OpenAI
from dotenv import load_dotenv

from services.ai.provider_base import BaseAIProvider

load_dotenv("backend/.env")


class OpenRouterProvider(BaseAIProvider):

    def __init__(self):
        api_key = os.getenv("OPENROUTER_API_KEY")

        if not api_key:
            raise ValueError("OPENROUTER_API_KEY not found in backend/.env")

        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=api_key
        )

        self.model = "openrouter/free"

    def generate_response(self, messages: list) -> str:

        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=1000
        )

        return response.choices[0].message.content

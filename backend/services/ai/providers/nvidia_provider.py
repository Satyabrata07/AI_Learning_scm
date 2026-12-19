
import os
from openai import OpenAI
from dotenv import load_dotenv

from services.ai.provider_base import BaseAIProvider

load_dotenv("backend/.env")


class NVIDIAProvider(BaseAIProvider):

    def __init__(self):
        api_key = os.getenv("NVIDIA_API_KEY")

        if not api_key:
            raise ValueError("NVIDIA_API_KEY not found in backend/.env")

        self.client = OpenAI(
            base_url="https://integrate.api.nvidia.com/v1",
            api_key=api_key
        )

        self.model = "nvidia/nemotron-3-ultra-550b-a55b"

    def generate_response(self, messages: list) -> str:

        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.6,
            max_tokens=1000
        )

        return response.choices[0].message.content

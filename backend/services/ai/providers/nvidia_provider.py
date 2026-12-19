
import os
import json

from openai import OpenAI
from dotenv import load_dotenv

from services.ai.provider_base import BaseAIProvider

load_dotenv("backend/.env")


class NVIDIAProvider(BaseAIProvider):

    supports_tool_calling = True

    def __init__(self):

        api_key = os.getenv("NVIDIA_API_KEY")

        if not api_key:
            raise ValueError(
                "NVIDIA_API_KEY not found in backend/.env"
            )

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

        return response.choices[0].message.content or ""

    def generate_with_tools(
        self,
        messages: list,
        tools: list
    ) -> dict:
        """
        Send messages and registered tool definitions
        to NVIDIA and normalize its response.
        """

        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            tools=tools,
            tool_choice="auto",
            temperature=0.2,
            max_tokens=2000
        )

        message = response.choices[0].message

        normalized_tool_calls = []

        if message.tool_calls:

            for tool_call in message.tool_calls:

                try:
                    arguments = json.loads(
                        tool_call.function.arguments or "{}"
                    )
                except json.JSONDecodeError as error:
                    raise ValueError(
                        "NVIDIA returned invalid tool arguments."
                    ) from error

                if not isinstance(arguments, dict):
                    raise ValueError(
                        "NVIDIA tool arguments must be a JSON object."
                    )

                normalized_tool_calls.append({
                    "id": tool_call.id,
                    "name": tool_call.function.name,
                    "arguments": arguments
                })

        return {
            "content": message.content or "",
            "tool_calls": normalized_tool_calls
        }

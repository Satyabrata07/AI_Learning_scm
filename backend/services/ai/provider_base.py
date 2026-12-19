
from abc import ABC, abstractmethod


class BaseAIProvider(ABC):
    """
    Common interface for all AI providers.

    Providers must support standard text generation.
    Tool calling is an optional capability.
    """

    supports_tool_calling = False

    @abstractmethod
    def generate_response(self, messages: list) -> str:
        """
        Generate a normal text response.
        """
        pass

    def generate_with_tools(
        self,
        messages: list,
        tools: list
    ) -> dict:
        """
        Generate a response that may contain tool calls.

        All providers that support tool calling must return
        the same normalized structure:

        {
            "content": "Optional text response",
            "tool_calls": [
                {
                    "id": "call_123",
                    "name": "get_supplier_performance",
                    "arguments": {
                        "supplier_id": "SUP-0001"
                    }
                }
            ]
        }
        """

        raise NotImplementedError(
            f"{self.__class__.__name__} "
            "does not support tool calling."
        )

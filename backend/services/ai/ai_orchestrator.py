
import json

from services.ai.tool_registry import (
    get_tool_definitions,
    execute_tool
)


class AIOrchestrator:
    """
    Coordinates communication between the AI provider,
    SupplyIQ business tools, and the database.

    Supports:
    1. Tool-capable AI providers.
    2. Text-only AI providers.
    """

    MAX_TOOL_ROUNDS = 5

    def run(self, provider, db, messages):

        # -------------------------------------------------
        # 1. TEXT-ONLY PROVIDER
        # -------------------------------------------------

        if not getattr(provider, "supports_tool_calling", False):

            return provider.generate_response(messages)

        # -------------------------------------------------
        # 2. TOOL-CAPABLE PROVIDER
        # -------------------------------------------------

        tools = get_tool_definitions()

        for round_number in range(self.MAX_TOOL_ROUNDS):

            response = provider.generate_with_tools(
                messages=messages,
                tools=tools
            )

            if not isinstance(response, dict):
                raise ValueError(
                    "AI provider returned an invalid response."
                )

            content = response.get("content") or ""
            tool_calls = response.get("tool_calls") or []

            # No tool calls: return the AI's normal response.
            if not tool_calls:
                return content

            # -------------------------------------------------
            # 3. ADD AI TOOL-CALL MESSAGE TO CONVERSATION
            # -------------------------------------------------

            formatted_tool_calls = []

            for call in tool_calls:

                if not isinstance(call, dict):
                    raise ValueError("Invalid tool call format.")

                call_id = call.get("id")
                tool_name = call.get("name")
                arguments = call.get("arguments")

                if not call_id or not tool_name:
                    raise ValueError(
                        "Tool call is missing its ID or name."
                    )

                if not isinstance(arguments, dict):
                    raise ValueError(
                        "Tool arguments must be a dictionary."
                    )

                formatted_tool_calls.append({
                    "id": call_id,
                    "type": "function",
                    "function": {
                        "name": tool_name,
                        "arguments": json.dumps(arguments)
                    }
                })

            messages.append({
                "role": "assistant",
                "content": content or None,
                "tool_calls": formatted_tool_calls
            })

            # -------------------------------------------------
            # 4. EXECUTE REGISTERED BUSINESS FUNCTIONS
            # -------------------------------------------------

            for call in tool_calls:

                call_id = call["id"]
                tool_name = call["name"]
                arguments = call["arguments"]

                try:
                    result = execute_tool(
                        db=db,
                        tool_name=tool_name,
                        arguments=arguments
                    )

                    tool_result = {
                        "success": True,
                        "data": result
                    }

                except Exception as error:

                    tool_result = {
                        "success": False,
                        "error": str(error)
                    }

                # Send the result back in OpenAI-compatible format.
                messages.append({
                    "role": "tool",
                    "tool_call_id": call_id,
                    "content": json.dumps(
                        tool_result,
                        default=str
                    )
                })

        # -------------------------------------------------
        # 5. MAXIMUM TOOL ROUNDS REACHED
        # -------------------------------------------------

        # All five rounds have been used.
        # Ask the provider for a final answer without
        # allowing additional tool execution.

        messages.append({
            "role": "system",
            "content": (
                "The maximum number of tool-calling rounds has "
                "been reached. Do not request or execute more tools. "
                "Provide your best final answer using the information "
                "already retrieved. Clearly mention any limitations."
            )
        })

        return provider.generate_response(messages)

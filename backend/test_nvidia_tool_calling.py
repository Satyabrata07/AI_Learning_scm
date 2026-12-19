
from services.ai.providers.nvidia_provider import NVIDIAProvider
from services.ai.tool_registry import get_tool_definitions, get_registry_summary


def main():

    print("\n========== NVIDIA TOOL CALLING TEST ==========")

    provider = NVIDIAProvider()

    print("Provider:", provider.__class__.__name__)
    print("Tool calling supported:", provider.supports_tool_calling)

    tools = get_tool_definitions()

    print("Registered tool definitions:", len(tools))

    messages = [
        {
            "role": "system",
            "content": (
                "You are SupplyIQ, a supply chain management assistant. "
                "Use the available function tools to retrieve business data. "
                "For this test, call get_supplier_performance with "
                "supplier_id SUP-0001. Do not answer from memory."
            )
        },
        {
            "role": "user",
            "content": "Analyse supplier SUP-0001 using its performance data."
        }
    ]

    result = provider.generate_with_tools(messages, tools)

    print("\n========== MODEL RESPONSE ==========")
    print("Content:", result["content"])

    print("\n========== TOOL CALLS ==========")

    if not result["tool_calls"]:
        print("No tool call returned by the model.")
    else:
        for call in result["tool_calls"]:
            print("Tool name:", call["name"])
            print("Arguments:", call["arguments"])
            print("Call ID:", call["id"])

        print("\n========== REGISTRY CHECK ==========")

    registered_names = [
        tool["function"]["name"]
        for tool in tools
    ]

    print("Registered functions:", len(registered_names))

    for call in result["tool_calls"]:
        print(
            call["name"],
            "REGISTERED" if call["name"] in registered_names else "NOT REGISTERED"
        )

    print("\n========== TEST COMPLETED ==========")


if __name__ == "__main__":
    main()

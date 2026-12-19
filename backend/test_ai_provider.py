
from services.ai.provider_manager import AIProviderManager


# Initialize provider manager
manager = AIProviderManager()

# Select NVIDIA (default provider)
provider = manager.get_provider("openrouter")

# Send a test message
messages = [
    {
        "role": "system",
        "content": "You are SupplyIQ, an expert supply chain AI assistant."
    },
    {
        "role": "user",
        "content": "What is the purpose of inventory management? Answer in two sentences."
    }
]

response = provider.generate_response(messages)

print("\nSUPPLYIQ AI PROVIDER TEST")
print("------------------------")
print("Selected provider: OpenRouter")
print("AI Response:")
print(response)
print("\nProvider architecture working successfully!")

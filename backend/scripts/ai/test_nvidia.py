
import os
from dotenv import load_dotenv
from openai import OpenAI

# Load API keys from backend/.env
load_dotenv("backend/.env")

api_key = os.getenv("NVIDIA_API_KEY")

if not api_key:
    raise ValueError("NVIDIA_API_KEY not found. Check backend/.env")

# Connect to NVIDIA hosted API
client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=api_key
)

# Send a test message
response = client.chat.completions.create(
    model="nvidia/nemotron-3-ultra-550b-a55b",
    messages=[
        {
            "role": "system",
            "content": "You are SupplyIQ, an expert supply chain AI assistant."
        },
        {
            "role": "user",
            "content": "Explain how AI can help identify delayed shipments in two sentences."
        }
    ],
    temperature=0.6,
    max_tokens=300
)

print("\nSUPPLYIQ NVIDIA TEST")
print("--------------------")
print(response.choices[0].message.content)
print("\nNVIDIA connection successful!")

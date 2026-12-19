
import os
from dotenv import load_dotenv
from openai import OpenAI

# Load API key from backend/.env
load_dotenv("backend/.env")

api_key = os.getenv("OPENROUTER_API_KEY")

if not api_key:
    raise ValueError("OpenRouter API key not found. Check backend/.env")

# Connect to OpenRouter
client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=api_key
)

# Send a test message
response = client.chat.completions.create(
    model="openrouter/free",
    messages=[
        {
            "role": "system",
            "content": "You are a helpful supply chain AI assistant."
        },
        {
            "role": "user",
            "content": "Explain supply chain management in two sentences."
        }
    ]
)

# Display the response
print("\nSUPPLYIQ OPENROUTER TEST")
print("-----------------------")
print(response.choices[0].message.content)
print("\nConnection successful!")

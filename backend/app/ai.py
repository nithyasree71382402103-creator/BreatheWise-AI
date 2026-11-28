import os
import httpx

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

def generate_ai_text(prompt: str) -> str:
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not configured.")

    response = httpx.post(
        GROQ_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        },
        json={
            "model": os.getenv(
                "GROQ_MODEL", "llama-3.1-8b-instant"
            ),
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are BreatheWise AI, an air quality "
                        "and sustainability assistant. "
                        "Give accurate, concise, practical advice. "
                        "Never invent AQI values. "
                        "Avoid medical diagnoses."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.3,
            "max_tokens": 500
        },
        timeout=60.0
    )

    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]
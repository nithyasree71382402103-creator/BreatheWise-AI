
import os
import httpx

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

SYSTEM_PROMPT = """
You are BreatheWise AI, an air quality and
sustainability assistant.

Rules:
- Give accurate, concise and practical recommendations.
- Use simple numbered points and clear headings.
- Do not use Markdown tables, HTML or bold symbols.
- Never invent AQI values or carbon savings.
- Avoid medical diagnoses.
- Recommend ventilation when outdoor air is cleaner.
- Never claim HEPA filters remove carbon monoxide.
- Consider sensitive individuals and household profiles.
- Provide a complete answer in 150 to 250 words or less.
"""

def generate_ai_text(prompt: str) -> str:
    api_key = os.getenv("GROQ_API_KEY", "").strip()

    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not configured.")

    model = os.getenv(
        "GROQ_MODEL", "llama-3.1-8b-instant"
    ).strip()

    for token_limit in (1500, 3000):
        response = httpx.post(
            GROQ_URL,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": model,
                "messages": [
                    {
                        "role": "system",
                        "content": SYSTEM_PROMPT
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "temperature": 0.3,
                "max_completion_tokens": token_limit
            },
            timeout=60.0
        )

        response.raise_for_status()

        data = response.json()
        choices = data.get("choices", [])

        if choices:
            choice = choices[0]
            answer = choice.get("message", {}).get("content") or ""

            if answer.strip() and choice.get("finish_reason") != "length":
                return answer.strip()

            print(
                "Incomplete AI response:",
                choice.get("finish_reason"),
                flush=True
            )

    raise RuntimeError(
        "AI returned an empty or incomplete response. Please try again."
    )

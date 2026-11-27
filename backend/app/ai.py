
import httpx

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
OLLAMA_MODEL = "qwen2.5:0.5b"

SYSTEM_RULES = (
    "You are BreatheWise AI, an air quality assistant. "
    "Answer directly in 3 short bullet points. "
    "Use simple professional English. "
    "Avoid introductions and unnecessary explanations. "
    "Do not repeat all pollutant readings. "
    "Never invent AQI values or carbon savings. "
    "Do not describe AQI as an average of pollutants. "
    "Do not recommend essential oils or plants as air purifiers. "
    "Do not diagnose medical conditions. "
    "Recommend ventilation only when outdoor air is cleaner. "
    "Finish your answer within 80 words."
)

client = httpx.Client(timeout=120.0)


def generate_ai_text(prompt: str) -> str:
    try:
        response = client.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "system": SYSTEM_RULES,
                "stream": False,
                "keep_alive": "60m",
                "options": {
                    "temperature": 0.1,
                    "num_predict": 180,
                    "num_ctx": 2048
                }
            }
        )

        response.raise_for_status()

        return response.json().get(
            "response", "No response received."
        )

    except httpx.ConnectError:
        return "Please start Ollama."

    except httpx.TimeoutException:
        return "Response timed out. Please try again."

    except Exception as e:
        return f"AI error: {str(e)}"

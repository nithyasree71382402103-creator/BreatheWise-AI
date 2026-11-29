
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from starlette.concurrency import run_in_threadpool

from .schemas import ChatRequest, RoutineRequest
from .services import geocode_city, get_air_quality, aqi_label
from .ai import generate_ai_text


app = FastAPI(
    title="BreatheWise AI API",
    version="2.0.0",
    description="Urban air-quality assistant API"
)


# Allow local and deployed frontend connections
FRONTEND_ORIGINS = [
    "http://localhost:5173",
    "http://localhost:5174",
    "http://localhost:5175",
    "http://localhost:5176",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:5174",
    "http://127.0.0.1:5175",
    "http://127.0.0.1:5176",
    "https://breathe-wise-ai-gamma.vercel.app"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


@app.get("/")
async def root():
    return {
        "message": "BreatheWise AI Backend is running",
        "status": "online"
    }


@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "service": "BreatheWise AI API"
    }


@app.get("/api/locations")
async def locations(q: str):
    if len(q.strip()) < 2:
        raise HTTPException(
            400, "Enter at least two characters."
        )

    try:
        return {
            "results": await geocode_city(q.strip())
        }

    except ValueError as e:
        raise HTTPException(404, str(e))

    except Exception as e:
        raise HTTPException(502, f"Location service error: {e}")


@app.get("/api/air-quality")
async def air_quality(city: str):
    try:
        places = await geocode_city(city)

        if not places:
            raise ValueError("City not found.")

        place = places[0]

        data = await get_air_quality(
            place["latitude"],
            place["longitude"],
            place.get("timezone", "auto")
        )

        value = data["readings"].get("us_aqi")
        label, category = aqi_label(value)

        return {
            "location": place,
            "air_quality": data,
            "summary": {
                "value": value,
                "label": label,
                "category": category
            }
        }

    except ValueError as e:
        raise HTTPException(404, str(e))

    except Exception as e:
        raise HTTPException(
            502, f"Air-quality service error: {e}"
        )


def make_prompt(task, city, profile, air):
    return (
        f"{task}\n"
        f"City: {city}\n"
        f"Household profile: {profile}\n"
        f"Available air-quality data: {air}\n"
        "Use only supplied readings. "
        "Never invent AQI values or emission savings. "
        "Give short, accurate and practical advice. "
        "Do not provide medical diagnoses."
    )


async def get_ai_response(prompt):
    try:
        answer = await run_in_threadpool(
            generate_ai_text, prompt
        )

        if not answer or not answer.strip():
            raise HTTPException(502, "Empty AI response.")

        if answer.startswith((
            "AI error:",
            "Please start Ollama",
            "Response timed out",
            "AI response timed out"
        )):
            raise HTTPException(503, answer)

        return answer

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(502, f"AI service error: {e}")


@app.post("/api/chat")
async def chat(p: ChatRequest):
    prompt = make_prompt(
        "Answer in 3 short practical points. "
        "If air data is unavailable, say so. "
        "Question: " + p.message,
        p.city,
        p.profile,
        p.air_quality
    )

    return {
        "answer": await get_ai_response(prompt),
        "provider": "Groq"
    }


@app.post("/api/routine")
async def routine(p: RoutineRequest):
    prompt = make_prompt(
        "Create a pollution-aware daily routine "
        "organized by Morning, Afternoon and Evening. "
        "Suggest outdoor activities only when suitable.",
        p.city,
        p.profile,
        p.air_quality
    )

    return {
        "routine": await get_ai_response(prompt),
        "provider": "Groq"
    }


@app.post("/api/indoor-tips")
async def indoor_tips(p: RoutineRequest):
    prompt = make_prompt(
        "Give practical indoor air quality tips covering "
        "smoke, dust, ventilation and filtration. "
        "Recommend ventilation only when outdoor air is cleaner.",
        p.city,
        p.profile,
        p.air_quality
    )

    return {
        "tips": await get_ai_response(prompt),
        "provider": "Groq"
    }


@app.post("/api/sustainable")
async def sustainable(p: RoutineRequest):
    prompt = make_prompt(
        "Suggest sustainable alternatives for transport, "
        "energy, waste and purchasing. "
        "Consider air quality and route safety.",
        p.city,
        p.profile,
        p.air_quality
    )

    return {
        "alternatives": await get_ai_response(prompt),
        "provider": "Groq"
    }


@app.post("/api/impact")
async def impact(p: RoutineRequest):
    prompt = make_prompt(
        "Create a concise environmental impact report. "
        "Explain benefits of public transport, energy "
        "efficiency, reusable items and pollution reduction. "
        "Do not invent numerical carbon savings.",
        p.city,
        p.profile,
        p.air_quality
    )

    return {
        "report": await get_ai_response(prompt),
        "provider": "Groq"
    }


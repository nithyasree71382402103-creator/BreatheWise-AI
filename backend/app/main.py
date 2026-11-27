from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from .config import FRONTEND_ORIGINS
from .schemas import ChatRequest, RoutineRequest
from .services import geocode_city, get_air_quality, aqi_label
from .ai import generate_ai_text

app = FastAPI(title="BreatheWise AI API", version="1.0.0",
              description="Urban air-quality assistant API")
app.add_middleware(CORSMiddleware, allow_origins=FRONTEND_ORIGINS,
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "BreatheWise AI API"}

@app.get("/api/locations")
async def locations(q: str):
    if len(q.strip()) < 2: raise HTTPException(400, "Enter at least two characters.")
    try: return {"results": await geocode_city(q.strip())}
    except ValueError as e: raise HTTPException(404, str(e))
    except Exception as e: raise HTTPException(502, f"Location service error: {e}")

@app.get("/api/air-quality")
async def air_quality(city: str):
    try:
        place = (await geocode_city(city))[0]
        data = await get_air_quality(place["latitude"], place["longitude"], place.get("timezone", "auto"))
        label, category = aqi_label(data["readings"].get("us_aqi"))
        return {"location": place, "air_quality": data,
                "summary": {"value": data["readings"].get("us_aqi"), "label": label, "category": category}}
    except ValueError as e: raise HTTPException(404, str(e))
    except Exception as e: raise HTTPException(502, f"Air-quality service error: {e}")

def make_prompt(task, city, profile, air):
    return f"{task}\nCity: {city}\nHousehold profile: {profile}\nAvailable air-quality data: {air}\nUse only supplied readings; never invent current values or exact emission savings. Give practical, clear advice."

@app.post("/api/chat")
async def chat(p: ChatRequest):
    prompt = make_prompt("Answer the user's question with 3-5 practical steps and explain why each helps. If air data is empty, say current conditions are unavailable. Question: " + p.message, p.city, p.profile, p.air_quality)
    try: return {"answer": generate_ai_text(prompt), "provider": "Gemini"}
    except Exception as e: raise HTTPException(502, f"AI service error: {e}")

@app.post("/api/routine")
async def routine(p: RoutineRequest):
    prompt = make_prompt("Create a one-day pollution-aware, low-emission routine organized by Morning, Afternoon and Evening. Give 2-3 actions per period. Suggest outdoor activity only when conditions are suitable and remind users to check official alerts.", p.city, p.profile, p.air_quality)
    try: return {"routine": generate_ai_text(prompt), "provider": "Gemini"}
    except Exception as e: raise HTTPException(502, f"AI service error: {e}")

@app.post("/api/indoor-tips")
async def indoor_tips(p: RoutineRequest):
    prompt = make_prompt("Give six household indoor-air tips covering smoke, dust, ventilation when outdoor air is cleaner, filtration and filter maintenance. Do not promise houseplants remove meaningful pollution. Avoid medical diagnosis.", p.city, p.profile, p.air_quality)
    try: return {"tips": generate_ai_text(prompt), "provider": "Gemini"}
    except Exception as e: raise HTTPException(502, f"AI service error: {e}")

@app.post("/api/sustainable")
async def sustainable(p: RoutineRequest):
    prompt = make_prompt("Suggest five realistic sustainable alternatives covering transport, energy, waste and purchasing. Format each as usual choice -> alternative -> why it can help. Walking/cycling only when air and route safety permit.", p.city, p.profile, p.air_quality)
    try: return {"alternatives": generate_ai_text(prompt), "provider": "Gemini"}
    except Exception as e: raise HTTPException(502, f"AI service error: {e}")

@app.post("/api/impact")
async def impact(p: RoutineRequest):
    prompt = make_prompt("Create a concise impact report for public transport/carpooling, avoiding unnecessary trips, energy efficiency, reusable items and reducing indoor smoke/dust. Separate qualitative benefits from quantified estimates. Do not invent CO2 savings; state required assumptions.", p.city, p.profile, p.air_quality)
    try: return {"report": generate_ai_text(prompt), "provider": "Gemini"}
    except Exception as e: raise HTTPException(502, f"AI service error: {e}")

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="BreatheWise AI",
    description="Urban Air Quality Assistant",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

@app.get("/")
def home():
    return {
        "message": "Welcome to BreatheWise AI",
        "status": "Backend running successfully"
    }

@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "project": "BreatheWise AI"
    }

@app.get("/api/recommendations")
def recommendations(aqi: int = 50):
    if aqi < 0:
        return {"error": "AQI cannot be negative"}

    if aqi <= 50:
        category = "Good"
        advice = "Enjoy outdoor activities and maintain healthy routines."
    elif aqi <= 100:
        category = "Moderate"
        advice = "Sensitive individuals should consider reducing prolonged outdoor activity."
    elif aqi <= 150:
        category = "Unhealthy for Sensitive Groups"
        advice = "Sensitive individuals should reduce prolonged outdoor activity."
    elif aqi <= 200:
        category = "Unhealthy"
        advice = "Reduce outdoor activity and consider wearing a suitable mask."
    elif aqi <= 300:
        category = "Very Unhealthy"
        advice = "Avoid outdoor exercise and keep windows closed when outdoor air is polluted."
    else:
        category = "Hazardous"
        advice = "Avoid outdoor exposure and follow local health advisories."

    return {
        "aqi": aqi,
        "category": category,
        "recommendation": advice,
        "source": "User-provided AQI; not a live measurement"
    }

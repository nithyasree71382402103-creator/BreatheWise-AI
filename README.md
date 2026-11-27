# BreatheWise AI
React + Vite frontend and Python FastAPI backend for an AI-powered urban air-quality assistant.

## Requirements
Windows 10/11, Python 3.10+, Node.js 20+, npm, VS Code (recommended).

## Backend (PowerShell terminal 1)
```powershell
cd BreatheWise_AI\backend
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```
Edit `backend\.env` and add your Gemini API key. Leave it blank if you only want to test the AQI dashboard.
```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
Check http://127.0.0.1:8000/api/health and http://127.0.0.1:8000/docs.

## Frontend (PowerShell terminal 2)
```powershell
cd BreatheWise_AI\frontend
npm install
npm run dev
```
Open http://localhost:5173.

Search Coimbatore, review AQI, update the household profile, then try AI Assistant, Daily Routine, Indoor Air, Green Choices and Impact Report.

## Notes
Open-Meteo provides model-based CAMS forecasts for a regional grid cell, not street-level sensor readings. Missing values are shown as unavailable. US AQI and European AQI use different scales. Follow local official alerts; this educational app is not medical advice.
Open-Meteo attribution: https://open-meteo.com/en/docs/air-quality-api

## Deployment
Deploy backend to Render or another ASGI host and frontend to Vercel/Netlify. Set backend `GEMINI_API_KEY`, `GEMINI_MODEL`, `FRONTEND_ORIGINS`; set frontend `VITE_API_BASE_URL` to the deployed backend URL. Never commit `.env` or API keys.

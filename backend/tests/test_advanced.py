
import pytest
import httpx

from unittest.mock import AsyncMock, Mock, patch
from fastapi.testclient import TestClient

from app.main import app, make_prompt
from app.ai import generate_ai_text
from app.services import (
    aqi_label,
    geocode_city,
    get_air_quality
)

client = TestClient(app)

LOCATION = {
    "name": "Coimbatore",
    "admin1": "Tamil Nadu",
    "country": "India",
    "latitude": 11.0168,
    "longitude": 76.9558,
    "timezone": "Asia/Kolkata"
}

AIR_DATA = {
    "readings": {
        "us_aqi": 45,
        "pm2_5": 10,
        "pm10": 20
    },
    "timezone": "Asia/Kolkata",
    "current_time": "2026-11-29T10:00",
    "trend": []
}

PAYLOAD = {
    "city": "Coimbatore",
    "profile": {
        "age_group": "Adults",
        "household": "Family"
    },
    "air_quality": AIR_DATA
}


# =====================================
# AQI CLASSIFICATION TESTS
# =====================================

@pytest.mark.parametrize(
    "value,label,category",
    [
        (None, "Unavailable", "unknown"),
        (0, "Good", "good"),
        (50, "Good", "good"),
        (51, "Moderate", "moderate"),
        (100, "Moderate", "moderate"),
        (101, "Unhealthy for sensitive groups", "sensitive"),
        (150, "Unhealthy for sensitive groups", "sensitive"),
        (151, "Unhealthy", "unhealthy"),
        (200, "Unhealthy", "unhealthy"),
        (201, "Very unhealthy", "very"),
        (300, "Very unhealthy", "very"),
        (301, "Hazardous", "hazardous"),
        (500, "Hazardous", "hazardous")
    ]
)
def test_aqi_classification(value, label, category):
    assert aqi_label(value) == (label, category)


# =====================================
# LOCATION ENDPOINT TESTS
# =====================================

def test_location_success():
    with patch(
        "app.main.geocode_city",
        new_callable=AsyncMock
    ) as mock_geo:

        mock_geo.return_value = [LOCATION]

        response = client.get(
            "/api/locations?q=Coimbatore"
        )

        assert response.status_code == 200
        assert response.json()["results"][0]["name"] == "Coimbatore"

        mock_geo.assert_awaited_once_with("Coimbatore")


def test_location_not_found():
    with patch(
        "app.main.geocode_city",
        new_callable=AsyncMock
    ) as mock_geo:

        mock_geo.side_effect = ValueError(
            "City not found"
        )

        response = client.get(
            "/api/locations?q=UnknownCity"
        )

        assert response.status_code == 404


def test_location_service_failure():
    with patch(
        "app.main.geocode_city",
        new_callable=AsyncMock
    ) as mock_geo:

        mock_geo.side_effect = RuntimeError(
            "Service unavailable"
        )

        response = client.get(
            "/api/locations?q=Coimbatore"
        )

        assert response.status_code == 502


# =====================================
# AIR QUALITY ENDPOINT TESTS
# =====================================

def test_air_quality_success():
    with patch(
        "app.main.geocode_city",
        new_callable=AsyncMock
    ) as mock_geo, patch(
        "app.main.get_air_quality",
        new_callable=AsyncMock
    ) as mock_air:

        mock_geo.return_value = [LOCATION]
        mock_air.return_value = AIR_DATA

        response = client.get(
            "/api/air-quality?city=Coimbatore"
        )

        assert response.status_code == 200

        result = response.json()

        assert result["summary"]["value"] == 45
        assert result["summary"]["label"] == "Good"
        assert result["summary"]["category"] == "good"

        mock_air.assert_awaited_once_with(
            11.0168,
            76.9558,
            "Asia/Kolkata"
        )


def test_air_quality_city_not_found():
    with patch(
        "app.main.geocode_city",
        new_callable=AsyncMock
    ) as mock_geo:

        mock_geo.return_value = []

        response = client.get(
            "/api/air-quality?city=UnknownCity"
        )

        assert response.status_code == 404


def test_air_quality_service_failure():
    with patch(
        "app.main.geocode_city",
        new_callable=AsyncMock
    ) as mock_geo, patch(
        "app.main.get_air_quality",
        new_callable=AsyncMock
    ) as mock_air:

        mock_geo.return_value = [LOCATION]
        mock_air.side_effect = RuntimeError(
            "Air quality API unavailable"
        )

        response = client.get(
            "/api/air-quality?city=Coimbatore"
        )

        assert response.status_code == 502


# =====================================
# ALL FIVE AI MODULE TESTS
# =====================================

@pytest.mark.parametrize(
    "endpoint,response_key",
    [
        ("/api/chat", "answer"),
        ("/api/routine", "routine"),
        ("/api/indoor-tips", "tips"),
        ("/api/sustainable", "alternatives"),
        ("/api/impact", "report")
    ]
)
def test_ai_modules(endpoint, response_key):

    payload = dict(PAYLOAD)

    if endpoint == "/api/chat":
        payload["message"] = "How is the air quality?"

    with patch(
        "app.main.generate_ai_text",
        return_value="Check local air-quality advisories."
    ) as mock_ai:

        response = client.post(
            endpoint,
            json=payload
        )

        assert response.status_code == 200

        result = response.json()

        assert result[response_key] == (
            "Check local air-quality advisories."
        )

        assert result["provider"] == "Groq"

        mock_ai.assert_called_once()

        prompt = mock_ai.call_args.args[0]

        assert "Coimbatore" in prompt
        assert "us_aqi" in prompt


@pytest.mark.parametrize(
    "answer",
    ["", "   ", None]
)
def test_empty_ai_response(answer):

    with patch(
        "app.main.generate_ai_text",
        return_value=answer
    ):

        response = client.post(
            "/api/routine",
            json=PAYLOAD
        )

        assert response.status_code == 502


@pytest.mark.parametrize(
    "answer",
    [
        "AI error: unavailable",
        "Please start Ollama",
        "Response timed out",
        "AI response timed out"
    ]
)
def test_ai_unavailable(answer):

    with patch(
        "app.main.generate_ai_text",
        return_value=answer
    ):

        response = client.post(
            "/api/routine",
            json=PAYLOAD
        )

        assert response.status_code == 503


def test_ai_exception():

    with patch(
        "app.main.generate_ai_text",
        side_effect=RuntimeError("AI unavailable")
    ):

        response = client.post(
            "/api/routine",
            json=PAYLOAD
        )

        assert response.status_code == 502


# =====================================
# INPUT VALIDATION TESTS
# =====================================

@pytest.mark.parametrize(
    "message",
    ["", "a", "x" * 2001]
)
def test_invalid_message_length(message):

    response = client.post(
        "/api/chat",
        json={"message": message}
    )

    assert response.status_code == 422


def test_invalid_profile():

    response = client.post(
        "/api/routine",
        json={"profile": "invalid"}
    )

    assert response.status_code == 422


def test_invalid_air_quality():

    response = client.post(
        "/api/routine",
        json={"air_quality": "invalid"}
    )

    assert response.status_code == 422


# =====================================
# PROMPT GENERATION TEST
# =====================================

def test_prompt_generation():

    prompt = make_prompt(
        "Generate recommendations",
        "Coimbatore",
        {"household": "Family"},
        {"us_aqi": 45}
    )

    assert "Generate recommendations" in prompt
    assert "Coimbatore" in prompt
    assert "Family" in prompt
    assert "45" in prompt
    assert "Never invent AQI values" in prompt
    assert "Do not provide medical diagnoses" in prompt


# =====================================
# GROQ API TESTS
# =====================================

def mock_groq_response(
    content,
    finish_reason="stop"
):

    response = Mock()

    response.json.return_value = {
        "choices": [
            {
                "message": {
                    "content": content
                },
                "finish_reason": finish_reason
            }
        ]
    }

    return response


def test_missing_groq_key(monkeypatch):

    monkeypatch.delenv(
        "GROQ_API_KEY",
        raising=False
    )

    with pytest.raises(
        RuntimeError,
        match="GROQ_API_KEY"
    ):
        generate_ai_text("Test prompt")


def test_groq_success(monkeypatch):

    monkeypatch.setenv(
        "GROQ_API_KEY",
        "test-key"
    )

    monkeypatch.setenv(
        "GROQ_MODEL",
        "test-model"
    )

    with patch(
        "app.ai.httpx.post"
    ) as mock_post:

        mock_post.return_value = mock_groq_response(
            "  Test recommendation  "
        )

        result = generate_ai_text(
            "Test prompt"
        )

        assert result == "Test recommendation"

        mock_post.assert_called_once()

        request = mock_post.call_args.kwargs

        assert request["json"]["model"] == "test-model"
        assert request["json"]["max_completion_tokens"] == 1500

        assert request["headers"]["Authorization"] == (
            "Bearer test-key"
        )


def test_groq_retry(monkeypatch):

    monkeypatch.setenv(
        "GROQ_API_KEY",
        "test-key"
    )

    with patch(
        "app.ai.httpx.post"
    ) as mock_post:

        mock_post.side_effect = [
            mock_groq_response(
                "Incomplete",
                "length"
            ),
            mock_groq_response(
                "Complete recommendation"
            )
        ]

        result = generate_ai_text(
            "Test prompt"
        )

        assert result == "Complete recommendation"
        assert mock_post.call_count == 2

        assert (
            mock_post.call_args_list[1]
            .kwargs["json"]["max_completion_tokens"]
            == 3000
        )


def test_groq_empty_response(monkeypatch):

    monkeypatch.setenv(
        "GROQ_API_KEY",
        "test-key"
    )

    with patch(
        "app.ai.httpx.post"
    ) as mock_post:

        mock_post.return_value = mock_groq_response("")

        with pytest.raises(
            RuntimeError,
            match="empty or incomplete"
        ):
            generate_ai_text("Test prompt")

        assert mock_post.call_count == 2


def test_groq_no_choices(monkeypatch):

    monkeypatch.setenv(
        "GROQ_API_KEY",
        "test-key"
    )

    response = Mock()

    response.json.return_value = {
        "choices": []
    }

    with patch(
        "app.ai.httpx.post",
        return_value=response
    ):

        with pytest.raises(RuntimeError):
            generate_ai_text("Test prompt")


def test_groq_http_error(monkeypatch):

    monkeypatch.setenv(
        "GROQ_API_KEY",
        "test-key"
    )

    response = httpx.Response(
        503,
        request=httpx.Request(
            "POST",
            "https://example.com"
        )
    )

    with patch(
        "app.ai.httpx.post",
        return_value=response
    ):

        with pytest.raises(httpx.HTTPStatusError):
            generate_ai_text("Test prompt")


# =====================================
# OPEN-METEO SERVICE TESTS
# =====================================

def mock_async_client(mock_client, data):

    response = Mock()

    response.json.return_value = data

    instance = mock_client.return_value

    instance.__aenter__.return_value.get = AsyncMock(
        return_value=response
    )

    return instance.__aenter__.return_value


@pytest.mark.anyio
async def test_geocode_service(anyio_backend):

    with patch(
        "app.services.httpx.AsyncClient"
    ) as mock_client:

        session = mock_async_client(
            mock_client,
            {"results": [LOCATION]}
        )

        result = await geocode_city(
            "Coimbatore"
        )

        assert result == [LOCATION]

        session.get.assert_awaited_once()


@pytest.mark.anyio
async def test_geocode_no_results(anyio_backend):

    with patch(
        "app.services.httpx.AsyncClient"
    ) as mock_client:

        mock_async_client(
            mock_client,
            {"results": []}
        )

        with pytest.raises(ValueError):
            await geocode_city("UnknownCity")


@pytest.mark.anyio
async def test_air_quality_service(anyio_backend):

    sample = {
        "latitude": 11.0168,
        "longitude": 76.9558,
        "timezone": "Asia/Kolkata",
        "current": {
            "time": "2026-11-29T10:00",
            "us_aqi": 45,
            "pm2_5": 10
        },
        "hourly": {
            "time": ["2026-11-29T10:00", "2026-11-29T11:00", "2026-11-29T12:00"],
            "us_aqi": [45, None, 50]
        },
        "current_units": {
            "pm2_5": "ug/m3"
        }
    }

    with patch(
        "app.services.httpx.AsyncClient"
    ) as mock_client:

        mock_async_client(
            mock_client,
            sample
        )

        result = await get_air_quality(
            11.0168,
            76.9558,
            "Asia/Kolkata"
        )

        assert result["readings"]["us_aqi"] == 45
        assert result["readings"]["pm2_5"] == 10
        assert len(result["trend"]) == 2

        assert result["trend"][1]["value"] == 50


@pytest.mark.anyio
async def test_missing_air_data(anyio_backend):

    with patch(
        "app.services.httpx.AsyncClient"
    ) as mock_client:

        mock_async_client(
            mock_client,
            {}
        )

        result = await get_air_quality(
            11.0168,
            76.9558
        )

        assert result["readings"]["us_aqi"] is None
        assert result["trend"] == []


@pytest.fixture
def anyio_backend():
    return "asyncio"


# =====================================
# CORS SECURITY TEST
# =====================================

def test_allowed_frontend_origin():

    origin = (
        "https://breathe-wise-ai-gamma.vercel.app"
    )

    response = client.options(
        "/api/chat",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST"
        }
    )

    assert response.status_code == 200

    assert (
        response.headers["access-control-allow-origin"]
        == origin
    )


def test_disallowed_frontend_origin():

    response = client.options(
        "/api/chat",
        headers={
            "Origin": "https://unknown.example",
            "Access-Control-Request-Method": "POST"
        }
    )

    assert response.status_code == 400

    assert (
        "access-control-allow-origin"
        not in response.headers
    )


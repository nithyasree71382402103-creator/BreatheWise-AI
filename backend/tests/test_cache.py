
import pytest

from collections import OrderedDict
from unittest.mock import AsyncMock, Mock, patch

from app import services


@pytest.fixture(autouse=True)
def reset_cache():
    services.clear_cache()
    yield
    services.clear_cache()


@pytest.fixture
def anyio_backend():
    return "asyncio"


# 1. Cache miss
def test_cache_miss():
    cache = OrderedDict()

    assert services.get_cached(
        cache, "missing"
    ) is None


# 2. Cache hit
def test_cache_hit():
    cache = OrderedDict()

    services.set_cached(
        cache, "city", {"aqi": 45}, 300
    )

    assert services.get_cached(
        cache, "city"
    ) == {"aqi": 45}


# 3. Cache expiration
def test_cache_expiration():
    cache = OrderedDict()

    services.set_cached(
        cache, "expired", {"aqi": 45}, -1
    )

    assert services.get_cached(
        cache, "expired"
    ) is None

    assert "expired" not in cache


# 4. Maximum cache size
def test_cache_size_limit():
    cache = OrderedDict()

    for i in range(
        services.MAX_CACHE_SIZE + 10
    ):
        services.set_cached(
            cache, str(i), {"value": i}, 300
        )

    assert len(cache) == services.MAX_CACHE_SIZE
    assert "0" not in cache


# 5. Cache data protection
def test_cache_data_protection():
    cache = OrderedDict()

    services.set_cached(
        cache, "city", {"aqi": 45}, 300
    )

    result = services.get_cached(
        cache, "city"
    )

    result["aqi"] = 999

    assert services.get_cached(
        cache, "city"
    )["aqi"] == 45


# 6. Clear cache
def test_clear_cache():

    services.set_cached(
        services.geocoding_cache,
        "city",
        {"name": "Coimbatore"},
        300
    )

    services.set_cached(
        services.air_quality_cache,
        "air",
        {"aqi": 45},
        300
    )

    services.clear_cache()

    assert not services.geocoding_cache
    assert not services.air_quality_cache


# 7. Empty city validation
@pytest.mark.anyio
async def test_empty_city():

    with pytest.raises(ValueError):
        await services.geocode_city("   ")


# 8. City cache reduces API calls
@pytest.mark.anyio
async def test_geocoding_cache():

    location = {
        "name": "Coimbatore",
        "admin1": "Tamil Nadu",
        "country": "India",
        "latitude": 11.0168,
        "longitude": 76.9558,
        "timezone": "Asia/Kolkata"
    }

    response = Mock()

    response.json.return_value = {
        "results": [location]
    }

    with patch(
        "app.services.httpx.AsyncClient"
    ) as mock_client:

        session = (
            mock_client.return_value
            .__aenter__.return_value
        )

        session.get = AsyncMock(
            return_value=response
        )

        first = await services.geocode_city(
            "Coimbatore"
        )

        second = await services.geocode_city(
            "  coimbatore  "
        )

        assert first == second

        session.get.assert_awaited_once()


# 9. Air-quality cache reduces API calls
@pytest.mark.anyio
async def test_air_quality_cache():

    response = Mock()

    response.json.return_value = {
        "latitude": 11.0168,
        "longitude": 76.9558,
        "timezone": "Asia/Kolkata",
        "current": {
            "time": "2026-11-29T10:00",
            "us_aqi": 45
        },
        "hourly": {
            "time": [
                "2026-11-29T10:00"
            ],
            "us_aqi": [45]
        }
    }

    with patch(
        "app.services.httpx.AsyncClient"
    ) as mock_client:

        session = (
            mock_client.return_value
            .__aenter__.return_value
        )

        session.get = AsyncMock(
            return_value=response
        )

        first = await services.get_air_quality(
            11.0168, 76.9558
        )

        second = await services.get_air_quality(
            11.0168, 76.9558
        )

        assert first == second

        session.get.assert_awaited_once()


# 10. Forecast accuracy
@pytest.mark.anyio
async def test_future_forecast():

    response = Mock()

    response.json.return_value = {
        "current": {
            "time": "2026-11-29T10:00",
            "us_aqi": 45
        },
        "hourly": {
            "time": [
                "2026-11-29T08:00",
                "2026-11-29T09:00",
                "2026-11-29T10:00",
                "2026-11-29T11:00",
                "2026-11-29T12:00",
                "invalid-time"
            ],
            "us_aqi": [
                30, 35, 45, 50, 55, 60
            ]
        }
    }

    with patch(
        "app.services.httpx.AsyncClient"
    ) as mock_client:

        session = (
            mock_client.return_value
            .__aenter__.return_value
        )

        session.get = AsyncMock(
            return_value=response
        )

        result = await services.get_air_quality(
            11.0168, 76.9558
        )

        assert len(result["trend"]) == 3

        assert result["trend"][0]["time"] == (
            "2026-11-29T10:00"
        )

        assert result["trend"][-1]["value"] == 55

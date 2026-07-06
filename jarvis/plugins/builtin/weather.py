"""Example plugin: weather lookup via the open-meteo public API."""

from __future__ import annotations

from typing import Any

import httpx

from jarvis.plugins.base import Plugin, PluginCommand, PluginManifest

_GEOCODE = "https://geocoding-api.open-meteo.com/v1/search"
_FORECAST = "https://api.open-meteo.com/v1/forecast"


class WeatherPlugin(Plugin):
    manifest = PluginManifest(
        name="weather",
        description="Current weather for a city (open-meteo, no API key).",
        author="JARVIS",
    )

    async def setup(self, context: dict[str, Any]) -> None:
        self.add_command(PluginCommand("current", "Get current weather for a city.", self.current))

    async def current(self, city: str) -> str:
        async with httpx.AsyncClient(timeout=30.0) as client:
            geo = (await client.get(_GEOCODE, params={"name": city, "count": 1})).json()
            results = geo.get("results")
            if not results:
                return f"Could not find city: {city}"
            loc = results[0]
            forecast = (
                await client.get(
                    _FORECAST,
                    params={
                        "latitude": loc["latitude"],
                        "longitude": loc["longitude"],
                        "current_weather": True,
                    },
                )
            ).json()
        cw = forecast.get("current_weather", {})
        return (
            f"{loc['name']}, {loc.get('country', '')}: "
            f"{cw.get('temperature')}°C, wind {cw.get('windspeed')} km/h"
        )


PLUGIN = WeatherPlugin()

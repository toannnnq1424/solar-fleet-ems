"""Organization-admin map configuration, independent of energy vendors."""

import re
from typing import Literal

from fastapi import Depends, HTTPException
from pydantic import SecretStr

from .domain import Model, SafetyError

SECRET_ID = "system:google-maps-browser-key"


class MapSettings(Model):
    provider: Literal["google", "osm", "offline"] = "google"
    api_key: SecretStr | None = None


def install_map_settings(app, controller, user, admin):
    def read():
        config = controller.store.get("map_settings", "main") or {"provider": "google"}
        try:
            key = controller.vault.get(SECRET_ID).get("api_key", "")
        except SafetyError:
            key = ""
        return config, key

    @app.get("/api/admin/map-settings")
    async def settings(who=Depends(admin)):
        config, key = read()
        return {"provider": config["provider"], "configured": bool(key)}

    @app.post("/api/admin/map-settings")
    async def save(body: MapSettings, who=Depends(admin)):
        _, key = read()
        if body.api_key is not None:
            if body.provider != "google":
                raise HTTPException(422, "google_maps_key_requires_google_provider")
            key = body.api_key.get_secret_value().strip()
            if not re.fullmatch(r"[A-Za-z0-9_-]{20,200}", key):
                raise HTTPException(422, "invalid_google_maps_browser_key")
        if body.provider == "google" and not key:
            raise HTTPException(422, "google_maps_key_required")
        with controller.store.transaction():
            if body.api_key is not None:
                controller.vault.put(SECRET_ID, {"api_key": key})
            controller.store.put("map_settings", "main", {"id": "main", "provider": body.provider})
            controller.store.audit("security", {"event": "map_settings_updated", "operator": who.id,
                                                "provider": body.provider, "key_replaced": body.api_key is not None})
        return {"provider": body.provider, "configured": bool(key)}

    @app.get("/api/maps/config")
    async def browser_config(who=Depends(user)):
        config, key = read()
        # Embed API keys are browser-visible by design, NOT server secrets.
        # Admin must restrict the key to HTTP referrers and Maps Embed API.
        return {"provider": config["provider"], "configured": bool(key),
                "browser_key": key if config["provider"] == "google" else None}

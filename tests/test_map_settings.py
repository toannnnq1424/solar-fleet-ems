"""Only organization admins configure browser map keys; no real key or network."""

from test_workspaces import login

KEY = "SIMULATOR_google_browser_key_123456789"


def test_map_settings_admin_encrypted_and_browser_key_contract(local):
    client, ctl = local
    headers = login(local)
    assert client.get("/api/admin/map-settings", headers=headers).json() == {"provider": "google", "configured": False}
    response = client.post("/api/admin/map-settings", json={"provider": "google", "api_key": KEY}, headers=headers)
    assert response.status_code == 200
    assert KEY not in response.text
    assert KEY not in str(ctl.store.get("map_settings", "main"))
    assert KEY not in str(ctl.store.audit_rows("security"))
    ciphertext = ctl.store.db.execute("SELECT ciphertext FROM secrets WHERE id=?", ("system:google-maps-browser-key",)).fetchone()[0]
    assert KEY.encode() not in ciphertext
    config = client.get("/api/maps/config", headers=headers)
    assert config.json()["browser_key"] == KEY
    assert config.headers["cache-control"] == "no-store"
    assert "tile.openstreetmap.org" not in config.headers["content-security-policy"]
    assert "frame-src https://www.google.com/maps/embed/" in config.headers["content-security-policy"]
    assert "script-src 'self'" in config.headers["content-security-policy"]
    response = client.post("/api/admin/map-settings", json={"provider": "offline"}, headers=headers)
    assert response.status_code == 200
    assert client.get("/api/maps/config", headers=headers).json()["browser_key"] is None
    client.post("/api/admin/map-settings", json={"provider": "google"}, headers=headers)
    assert client.get("/api/maps/config", headers=headers).json()["browser_key"] == KEY


def test_map_settings_requires_global_admin_and_authenticated_map_read(local):
    client, _ = local
    assert client.get("/api/maps/config").status_code == 401
    for role in ("viewer", "operator", "scoped-admin"):
        headers = login(local, role)
        assert client.get("/api/admin/map-settings", headers=headers).status_code == 403
        assert client.post("/api/admin/map-settings", json={"api_key": KEY}, headers=headers).status_code == 403
        assert client.get("/api/maps/config", headers=headers).status_code == 200


def test_map_settings_rejects_invalid_key_without_echo_or_mutation(local):
    client, _ = local
    headers = login(local)
    for body in ({"provider": "google"}, {"api_key": "<script>invalid-secret</script>"}, {"api_key": ""}, {"provider": "osm", "api_key": KEY}):
        response = client.post("/api/admin/map-settings", json=body, headers=headers)
        assert response.status_code == 422
        assert "invalid-secret" not in response.text
        assert KEY not in response.text
    assert client.get("/api/admin/map-settings", headers=headers).json()["configured"] is False


def test_map_settings_requires_csrf(local):
    client, _ = local
    login(local)
    response = client.post("/api/admin/map-settings", json={"api_key": KEY}, headers={"Origin": "http://127.0.0.1:8765"})
    assert response.status_code == 403


def test_osm_without_key_and_preserves_encrypted_google_key(local):
    client, ctl = local
    headers = login(local)
    response = client.post("/api/admin/map-settings", json={"provider": "osm"}, headers=headers)
    assert response.status_code == 200
    assert response.json() == {"provider": "osm", "configured": False}
    assert client.get("/api/maps/config", headers=headers).json() == {"provider": "osm", "configured": False, "browser_key": None}
    assert client.post("/api/admin/map-settings", json={"provider":"google", "api_key":KEY}, headers=headers).status_code == 200
    encrypted = ctl.store.db.execute("SELECT ciphertext FROM secrets WHERE id=?", ("system:google-maps-browser-key",)).fetchone()[0]
    assert client.post("/api/admin/map-settings", json={"provider":"osm"}, headers=headers).status_code == 200
    config = client.get("/api/maps/config", headers=headers)
    assert config.json() == {"provider":"osm", "configured":True, "browser_key":None}
    assert KEY not in config.text
    assert "https://www.openstreetmap.org/export/embed.html" in config.headers["content-security-policy"]
    assert "connect-src 'self'" in config.headers["content-security-policy"]
    assert encrypted == ctl.store.db.execute("SELECT ciphertext FROM secrets WHERE id=?", ("system:google-maps-browser-key",)).fetchone()[0]
    assert client.post("/api/admin/map-settings", json={"provider":"google"}, headers=headers).status_code == 200
    assert client.get("/api/maps/config", headers=headers).json()["browser_key"] == KEY
